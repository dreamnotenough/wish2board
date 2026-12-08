#!/usr/bin/env python3
"""多模型评审团：同一块板、同一套事实，几个模型各写一份评审，再确定性合并。

为什么要它：单模型评审会「顺着你说」。这里把同一份**离线事实**（闸门结果、DRC 原始输出、
电源核算、叠层/铺铜/丝印审计）发给多个厂商的模型，要求它们只按事实说话、每条意见带证据；
合并时**证据对不上的一律标「无据」并降权**，分歧单列。判定权仍在规则和 DRC，不在模型。

用法：
  python agent/panel.py --case cases/A --models "Qwen3.8-Flash (0.52x),GLM-5.3-Flash (0.32x)"
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import llm  # noqa: E402

QUESTIONS = [
    "这块板能否直接下单打样？只按事实判断，能/不能/不确定。",
    "最弱的一环是什么？写具体位号或网络名。",
    "风险点：最多 3 条，每条给证据（引用事实里的键或数值）与建议。",
    "如果要再改一版，只改一处，改哪里？",
]

SYS = (
    "你是资深硬件评审员。只能依据用户给出的「事实包」回答，禁止引入外部知识或猜测。"
    "每条风险必须带 evidence 字段，内容必须是事实包里出现过的键名或数值（例如 \"drc.errors\"、\"52 pins\"、\"0.72 mW\"）。"
    "拿不准就写 null，不要编。只输出 JSON，不要解释。"
)

SCHEMA_HINT = """输出 JSON：
{
  "ready_to_order": true|false|null,
  "weakest": "位号或网络名，或 null",
  "risks": [{"item": "一句话", "severity": "high|medium|low", "evidence": "事实里的键或数值", "suggestion": "一句话"}],
  "one_change": "一句话或 null"
}"""


def facts_of(case: pathlib.Path) -> dict:
    cand = [case / "report.json", case / "out" / "report.json"]
    path = next((c for c in cand if c.exists()), None)
    if path is None:
        raise SystemExit(f"没找到 report.json：{case}")
    rep = json.loads(path.read_text(encoding="utf-8"))
    st = rep.get("steps") or {}
    build = st.get("build") or {}
    local = st.get("drc_local") or {}
    client = st.get("drc_client") or {}
    exp = st.get("export") or {}
    power = rep.get("power") or {}
    design = rep.get("design") or {}
    return {
        "case": case.name,
        "status": rep.get("status"),
        "model": rep.get("model"),
        "contract": {k: (rep.get("contract") or {}).get(k) for k in
                     ("blocks", "rails", "io", "max_size_mm", "budget_cny", "layers")},
        "build": {"netcheck": (build.get("gates") or {}).get("netcheck"),
                  "lint": (build.get("gates") or {}).get("lint"),
                  "validate": (build.get("gates") or {}).get("validate"),
                  "sec": build.get("sec")},
        "drc_local": {"errors": local.get("errors"), "warnings": local.get("warnings"),
                      "score": local.get("score"), "sec": local.get("sec")},
        "drc_client": {"passed": client.get("passed"), "cfg": client.get("cfg")},
        "power": {"summary": power.get("summary"),
                  "rows": [{k: row.get(k) for k in ("item", "value", "limit", "ok")}
                           for row in (power.get("rows") or [])][:9]},
        "manufacture": exp.get("files") or {},
        "design": {k: design.get(k) for k in ("parts", "nets", "tracks", "vias", "fills")} if isinstance(design, dict) else {},
    }


def _parse_json(txt: str) -> dict:
    m = re.search(r"\{.*\}", txt or "", re.S)
    if not m:
        return {}
    try:
        return json.loads(m.group(0))
    except Exception:
        return {}


def ask_one(model: str, facts: dict, timeout: int = 180) -> dict:
    payload = json.dumps(facts, ensure_ascii=False, indent=1)[:12000]
    user = (f"事实包：\n{payload}\n\n问题：\n" + "\n".join(f"- {q}" for q in QUESTIONS)
            + f"\n\n{SCHEMA_HINT}")
    msgs = [{"role": "system", "content": SYS}, {"role": "user", "content": user}]
    out = {"model": model, "ok": False, "review": {}, "raw": ""}
    for attempt in (1, 2):
        try:
            r = llm.chat(model, msgs, temperature=0.0, timeout=timeout, max_tokens=1800)
        except Exception as e:
            out["error"] = f"{type(e).__name__}: {str(e)[:180]}"
            return out
        out.update(latency_s=r["latency_s"], tokens=(r.get("usage") or {}).get("total_tokens"))
        data = _parse_json(r["text"])
        out["raw"] = (r["text"] or "")[:600]
        if data:
            out["review"], out["ok"] = data, True
            out.pop("error", None)
            return out
        if attempt == 1:
            msgs = [{"role": "system", "content": SYS},
                    {"role": "user", "content": user + "\n\n上一次没有给出 JSON。这次只输出 JSON 对象，禁止任何解释文字。"}]
            continue
        out["error"] = "没有输出可解析的 JSON（模型只回了推理或空）"
    return out


def _resolve(facts: dict, path: str):
    cur = facts
    for seg in re.split(r"[.\[\]]+", path):
        if not seg:
            continue
        if isinstance(cur, list):
            if not seg.isdigit() or int(seg) >= len(cur):
                return None
            cur = cur[int(seg)]
            continue
        if not isinstance(cur, dict) or seg not in cur:
            return None
        cur = cur[seg]
    return cur


def _evidence_hit(evidence: str, facts: dict, flat: str) -> bool:
    """证据必须真的能在事实包里找到：点号路径可解析、或原文命中、或数值全部命中。"""
    if not evidence:
        return False
    ev = str(evidence).strip().strip("`")
    if _resolve(facts, ev) is not None:
        return True
    if ev.lower() in flat.lower():
        return True
    nums = re.findall(r"\d+(?:\.\d+)?", ev)
    if nums and all(n in flat for n in nums):
        return True
    tokens = [t for t in re.split(r"[^0-9A-Za-z_\u4e00-\u9fff]+", ev) if len(t) >= 3]
    if tokens:
        hit = sum(1 for t in tokens if t.lower() in flat.lower())
        return hit >= max(1, int(len(tokens) * 0.7))
    return False


def merge(results: list[dict], facts: dict) -> dict:
    flat = json.dumps(facts, ensure_ascii=False)
    risks, seen = [], set()
    votes_order = {"true": 0, "false": 0, "null": 0}
    weakest = {}
    for r in results:
        if not r.get("ok"):
            continue
        rev = r["review"] or {}
        v = str(rev.get("ready_to_order")).lower()
        votes_order["true" if v == "true" else "false" if v == "false" else "null"] += 1
        w = (rev.get("weakest") or "").strip()
        if w:
            weakest[w] = weakest.get(w, 0) + 1
        for risk in (rev.get("risks") or [])[:3]:
            key = re.sub(r"\s+", "", str(risk.get("item", "")))[:24]
            if not key:
                continue
            if key in seen:
                for x in risks:
                    if re.sub(r"\s+", "", str(x["item"]))[:24] == key and r["model"] not in x["sources"]:
                        x["sources"].append(r["model"])
                continue
            seen.add(key)
            ev = risk.get("evidence") or ""
            vals = []
            for part in re.split(r"[、,，;；]\s*", str(ev)):
                v = _resolve(facts, part.strip().strip("`"))
                if v is not None:
                    vals.append(v)
            val = vals[0] if vals else None
            hit = _evidence_hit(ev, facts, flat)
            empty_claim = any(k in str(risk.get("item", "")) for k in ("为空", "为空值", "缺失", "没有", "未提供", "未填"))
            contradicted = hit and val is not None and val not in ([], {}, "", None) and empty_claim
            risks.append({
                "item": risk.get("item"), "severity": risk.get("severity") or "medium",
                "evidence": ev, "evidence_value": val, "suggestion": risk.get("suggestion"),
                "sources": [r["model"]],
                "supported": hit and not contradicted,
                "contradicted": contradicted,
            })
    supported = [x for x in risks if x["supported"]]
    contradicted = [x for x in risks if x.get("contradicted")]
    unsupported = [x for x in risks if not x["supported"] and not x.get("contradicted")]
    order = max(votes_order, key=lambda k: votes_order[k]) if any(votes_order.values()) else "null"
    conflict = len({k for k, n in votes_order.items() if n > 0}) > 1
    return {
        "models_ok": sum(1 for r in results if r.get("ok")),
        "models_total": len(results),
        "order_verdict": order,
        "order_conflict": conflict,
        "order_votes": votes_order,
        "weakest": sorted(weakest.items(), key=lambda kv: -kv[1])[:3],
        "risks": supported + unsupported + contradicted,
        "supported": len(supported),
        "unsupported": len(unsupported),
        "contradicted": len(contradicted),
    }


def render_md(case: str, results: list[dict], merged: dict) -> str:
    lines = [f"# 多模型评审 · {case}", "",
             f"参与 {merged['models_total']} 个模型，成功 {merged['models_ok']} 个；"
             f"有据风险 {merged['supported']} 条，无据（已降权）{merged['unsupported']} 条，"
             f"与事实矛盾（已剔除）{merged.get('contradicted', 0)} 条。", "",
             "| 模型 | 结论 | 最弱环节 | 耗时 | tokens |", "|---|---|---|---|---|"]
    for r in results:
        if not r.get("ok"):
            lines.append(f"| {r['model']} | — | 调用失败：{r.get('error', '')[:40]} | — | — |")
            continue
        rev = r["review"]
        lat = r.get("latency_s")
        lines.append(f"| {r['model']} | {rev.get('ready_to_order')} | {rev.get('weakest')} | "
                     f"{'—' if lat is None else str(lat) + 's'} | {r.get('tokens') or '—'} |")
    v = merged["order_votes"]
    lines += ["", f"**能否下单**：多数判 `{merged['order_verdict']}`（能 {v['true']} / 不能 {v['false']} / 不确定 {v['null']}）"
              + ("，**存在分歧**" if merged["order_conflict"] else ""), ""]
    if merged["weakest"]:
        lines += ["**最弱环节（票数）**：" + "、".join(f"{k}×{n}" for k, n in merged["weakest"]), ""]
    lines += ["| 风险 | 级别 | 证据 | 事实取值 | 核对 | 建议 | 来源 |", "|---|---|---|---|---|---|---|"]
    for x in merged["risks"]:
        if x["supported"]:
            mark = "有据"
        elif x.get("contradicted"):
            mark = "与事实矛盾"
        else:
            mark = "无据"
        val = x.get("evidence_value")
        val = "—" if val is None else (json.dumps(val, ensure_ascii=False)[:40] if not isinstance(val, (int, float, str)) else str(val)[:40])
        lines.append(f"| {x['item']} | {x['severity']} | `{x['evidence']}` | {val} | {mark} | {x['suggestion']} | {', '.join(x['sources'])} |")
    lines += ["", "> 合并规则：证据字符串必须能在事实包里命中（键名或数值），命中不了标「无据」并降权；判定权仍归 DRC 与规则层。", ""]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--models", required=True, help="逗号分隔，带版本号，如 \"Qwen3.8-Flash (0.52x)\"")
    ap.add_argument("--out", default="")
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--external", action="append", default=[],
                    help="外部评审结果文件，格式 path=模型名；用于把宿主 Agent（Trae/Codex）写的评审并入同一张表")
    args = ap.parse_args()

    case = pathlib.Path(args.case)
    facts = facts_of(case)
    models = [m.strip() for m in args.models.split(",") if m.strip()]
    results = []
    with cf.ThreadPoolExecutor(max_workers=min(4, max(1, len(models)))) as ex:
        results = list(ex.map(lambda m: ask_one(m, facts, args.timeout), models)) if models else []
    for spec in args.external:
        path_s, _, label = spec.partition("=")
        fp = pathlib.Path(path_s)
        if not fp.exists():
            results.append({"model": label or fp.name, "ok": False, "error": "文件不存在", "review": {}})
            continue
        try:
            data = json.loads(fp.read_text(encoding="utf-8"))
            results.append({"model": label or fp.stem, "ok": bool(data), "review": data,
                            "latency_s": None, "tokens": None, "source": str(fp)})
        except Exception as e:
            results.append({"model": label or fp.stem, "ok": False, "error": f"JSON 解析失败：{e}", "review": {}})
    merged = merge(results, facts)
    out = pathlib.Path(args.out) if args.out else case / "panel.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"case": case.name, "facts": facts, "results": results, "merged": merged},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    out.with_suffix(".md").write_text(render_md(case.name, results, merged), encoding="utf-8")
    print(json.dumps({"out": str(out), "ok": merged["models_ok"], "supported": merged["supported"],
                      "unsupported": merged["unsupported"], "verdict": merged["order_verdict"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
