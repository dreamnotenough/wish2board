#!/usr/bin/env python3
"""本地模型兼容矩阵（Ollama）：同一句愿望、同一份 schema、同一套校验。

用途：证明「换模型不换判定」不依赖任何云端额度——本机 8B 级模型只要能吐出合法契约，
就与云端大模型同表统计；吐不出就如实记失败原因。

用法：
    python agent/matrix_local.py --models qwen3.5:9b,glm4:9b,deepseek-r1:8b
    python agent/matrix_local.py --all --out datasets/local-models.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import parse as P  # noqa: E402
from contract import validate  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OLLAMA = "http://127.0.0.1:11434/api/chat"

WISH = ("做一块锂电池供电、Type-C 充电的 555 呼吸灯板，板子别太大，成本控制在 15 元以内")

SKIP = ("nomic-embed", "matlab-assistant", "llava", "minicpm-v")


def models() -> list[str]:
    req = urllib.request.Request("http://127.0.0.1:11434/api/tags")
    with urllib.request.urlopen(req, timeout=10) as r:
        tags = json.load(r)
    out = []
    for m in tags.get("models", []):
        n = m["name"]
        if any(s in n for s in SKIP):
            continue
        out.append(n)
    return out


def chat(model: str, messages: list[dict]) -> dict:
    body = json.dumps({"model": model, "messages": messages, "stream": False,
                       "format": "json", "options": {"temperature": 0.2}}).encode()
    req = urllib.request.Request(OLLAMA, data=body,
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=600) as r:
        data = json.load(r)
    dt = time.time() - t0
    return {"text": (data.get("message") or {}).get("content", ""),
            "latency_s": round(dt, 2),
            "prompt_tokens": data.get("prompt_eval_count"),
            "completion_tokens": data.get("eval_count")}


def run_one(model: str, wish: str, retries: int = 1) -> dict:
    msgs = [{"role": "system", "content": P.SYSTEM}]
    for u, a in P.EXAMPLES:
        msgs += [{"role": "user", "content": u}, {"role": "assistant", "content": a}]
    msgs.append({"role": "user", "content": wish})
    first = None
    last_err = ""
    for attempt in range(retries + 1):
        try:
            r = chat(model, msgs)
        except Exception as e:  # 服务没起来/模型加载失败
            return {"model": model, "ok": False, "attempts": attempt + 1,
                    "first_latency_s": first, "tokens": None,
                    "error": f"调用失败：{e}"}
        if first is None:
            first = r["latency_s"]
        doc = None
        try:
            doc = json.loads(r["text"])
        except Exception as e:
            last_err = f"不是合法 JSON：{e}"
            msgs += [{"role": "assistant", "content": r["text"]},
                     {"role": "user", "content": "上面这个不是合法 JSON，请只输出一个 JSON 对象。"}]
            continue
        errs = validate(doc)
        if not errs:
            return {"model": model, "ok": True, "attempts": attempt + 1,
                    "first_latency_s": first, "tokens": r["completion_tokens"],
                    "blocks": len(doc.get("blocks") or []),
                    "frequency_hz": doc.get("frequency_hz"),
                    "budget_cny": doc.get("budget_cny"), "error": ""}
        last_err = "；".join(errs)[:200]
        msgs += [{"role": "assistant", "content": r["text"]},
                 {"role": "user", "content": "校验没过：" + "；".join(errs) + "。请修正后只输出一个 JSON 对象。"}]
    return {"model": model, "ok": False, "attempts": retries + 1,
            "first_latency_s": first, "tokens": None, "error": last_err}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", help="逗号分隔；不给则用 --all")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--wish", default=WISH)
    ap.add_argument("--out", default="datasets/local-models.csv")
    a = ap.parse_args()
    names = models() if a.all or not a.models else [s.strip() for s in a.models.split(",") if s.strip()]
    print("models:", ", ".join(names), flush=True)
    rows = []
    for n in names:
        print("running", n, flush=True)
        rows.append(run_one(n, a.wish))
        print("  ->", rows[-1]["ok"], rows[-1].get("first_latency_s"), rows[-1].get("error", "")[:80], flush=True)
    out = ROOT / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["model", "ok", "attempts", "first_latency_s",
                                          "tokens", "blocks", "frequency_hz", "budget_cny", "error"])
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in w.fieldnames})
    ok = sum(1 for r in rows if r["ok"])
    print(f"passed {ok}/{len(rows)} -> {out}")


if __name__ == "__main__":
    main()
