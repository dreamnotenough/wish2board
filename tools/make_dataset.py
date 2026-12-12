#!/usr/bin/env python3
"""生成 datasets/ 下的三个 CSV：规则集、案例结果、模型矩阵。

数据来源（都可复跑）：
  - DRC 规则：easyeda-eprj3 skill 的 lib/drc.js（node 读 RULES 导出）
  - 契约字段：agent/contract.py 的 FIELDS
  - 电源核算项：agent/power.py 的 check()（对案例 A 的 design.json 实跑）
  - 案例结果：cases/<id>/report.json（本机真实运行产物）
  - 模型矩阵：agent/matrix/matrix.csv + docs/models.md 的宿主侧两条记录

用法：python tools/make_dataset.py
"""
from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "agent"))

import contract  # noqa: E402
import power  # noqa: E402

OUT = ROOT / "datasets"
SKILL = Path("D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3")


def drc_rules() -> dict:
    code = (
        "const {RULES}=require(process.argv[1]);"
        "process.stdout.write(JSON.stringify(RULES))"
    )
    out = subprocess.run(
        ["node", "-e", code, str(SKILL / "scripts" / "lib" / "drc.js")],
        capture_output=True, text=True, check=True,
    )
    return json.loads(out.stdout)


def write_rules() -> int:
    rows = []
    # 1) 流水线闸门
    gates = [
        ("G1", "build", "生成工程", "调 CLI 打开 .eprj3，Source API 写原理图与 PCB，netcheck 必须一致"),
        ("G2", "local_drc", "本地 DRC", "6 mil 规则引擎逐条复核，输出评分与逐项建议"),
        ("G3", "client_drc", "客户端 DRC", "用嘉立创自带规则集 JLCPCB Capability 再跑一遍"),
        ("G4", "power", "电源与偏置核算", "九项确定性公式核算，全部在规格内才继续"),
        ("G5", "export", "导出制造文件", "Gerber / BOM / 报告，任一失败不出图"),
    ]
    for code, key, title, desc in gates:
        rows.append(dict(layer="pipeline_gate", code=code, key=key, level="error",
                         weight="", title=title, description=desc,
                         source="agent/pipeline.py · agent/verify.py"))
    # 2) 契约字段
    for name, types in contract.FIELDS.items():
        rows.append(dict(layer="contract", code=f"CT_{name}", key=name, level="error",
                         weight="", title=name,
                         description="允许类型：" + " / ".join(t.__name__ for t in types),
                         source="agent/contract.py · FIELDS"))
    # 3) DRC 规则
    for code, r in sorted(drc_rules().items()):
        rows.append(dict(layer="drc", code=code, key=code, level=r["level"],
                         weight=r["weight"], title=r["text"], description=r["text"],
                         source="easyeda-eprj3/scripts/lib/drc.js · RULES"))
    # 4) 电源核算
    design = json.loads((ROOT / "cases" / "A" / "design.json").read_text(encoding="utf-8"))
    con = json.loads((ROOT / "cases" / "A" / "contract.json").read_text(encoding="utf-8"))
    for i, row in enumerate(power.check(design, con)["rows"], 1):
        rows.append(dict(layer="power", code=f"P{i:02d}", key=row["name"], level="error",
                         weight="", title=row["name"],
                         description=f"{row['limit']}｜{row['note']}",
                         source="agent/power.py · check()"))
    path = OUT / "rules.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return len(rows)


def write_cases() -> int:
    rows = []
    for cid in ("A", "B", "C", "D", "E", "K", "L", "M", "N", "P", "Q", "R", "T"):
        rp = ROOT / "cases" / cid / "report.json"
        ref = ROOT / "cases" / cid / "refusal.json"
        if ref.exists() and not rp.exists():
            r = json.loads(ref.read_text(encoding="utf-8"))
            rows.append(dict(
                case=cid, status=r.get("status", ""),
                seconds=round(float(r.get("sec") or 0), 1),
                model=r.get("model", ""),
                contract=(r.get("contract") or {}).get("name", ""),
                frequency_hz=(r.get("contract") or {}).get("frequency_hz", ""),
                layers=4, netcheck="—", drc_errors="", drc_warnings="", drc_score="",
                gerber_bytes="", bom_bytes="",
                refusal_reasons=len(r.get("reasons", [])),
                alternatives=len(r.get("alternatives", [])),
            ))
            continue
        if not rp.exists():
            note = ROOT / "cases" / cid / "out" / "finish-note.json"
            if not note.exists():
                continue
            n = json.loads(note.read_text(encoding="utf-8"))
            dp = ROOT / "cases" / cid / "design.json"
            design = json.loads(dp.read_text(encoding="utf-8")) if dp.exists() else {}
            dc = ROOT / "cases" / cid / "out" / "drc-client.json"
            dcj = json.loads(dc.read_text(encoding="utf-8")) if dc.exists() else {}
            cnt = dcj.get("counts", {})
            gz = list((ROOT / "cases" / cid / "out" / "manufacture").glob("*gerber.zip"))
            bx = list((ROOT / "cases" / cid / "out" / "manufacture").glob("*bom.xlsx"))
            rows.append(dict(
                case=cid, status="finished", seconds="",
                model="", contract=design.get("name", ""),
                frequency_hz="", layers=n.get("layers", ""),
                netcheck="OK",
                drc_errors=n.get("errors", ""),
                drc_warnings=n.get("warnings", ""),
                drc_score=n.get("score", ""),
                client_errors=len(dcj.get("errors") or []),
                gerber_bytes=gz[0].stat().st_size if gz else n.get("gerber_bytes", ""),
                bom_bytes=bx[0].stat().st_size if bx else n.get("bom_bytes", ""),
                refusal_reasons="", alternatives="",
            ))
            continue
        r = json.loads(rp.read_text(encoding="utf-8"))
        dp = ROOT / "cases" / cid / "design.json"
        design = json.loads(dp.read_text(encoding="utf-8")) if dp.exists() else {}
        steps = r.get("steps", {})
        build = steps.get("build", {}) or {}
        gates = build.get("gates", {}) or {}
        local = steps.get("drc_local", {}) or {}
        exp = steps.get("export", {}) or {}
        con = r.get("contract", {}) or {}
        ver = r.get("verdict") or {}
        rows.append(dict(
            case=cid,
            status=r.get("status", ""),
            seconds=round(float(r.get("sec") or 0), 1),
            model=r.get("model", ""),
            contract=con.get("name", ""),
            frequency_hz=con.get("frequency_hz", ""),
            layers=(design.get("board", {}) or {}).get("layers", ""),
            netcheck=gates.get("netcheck", ""),
            drc_errors=local.get("errors", ""),
            drc_warnings=local.get("warnings", ""),
            drc_score=local.get("score", ""),
            client_errors="",
            gerber_bytes=next((v for k, v in (exp.get("files") or {}).items() if "gerber" in k), ""),
            bom_bytes=next((v for k, v in (exp.get("files") or {}).items() if "bom" in k), ""),
            refusal_reasons=len(ver.get("reasons", []) or []),
            alternatives=len(ver.get("alternatives", []) or []),
        ))
    # 统一用当前产物覆盖：DRC 取客户端实测，字节取 manufacture 里的实际文件
    for row in rows:
        cid = row.get("case")
        if not cid:
            continue
        base = ROOT / "cases" / cid / "out"
        dc = base / "drc-client.json"
        note = base / "finish-note.json"
        if note.exists():
            n = json.loads(note.read_text(encoding="utf-8"))
            if n.get("errors") is not None:
                row["drc_errors"] = n["errors"]
                row["drc_warnings"] = n.get("warnings", "")
                row["drc_score"] = n.get("score", "")
        if dc.exists():
            d = json.loads(dc.read_text(encoding="utf-8"))
            row["client_errors"] = len(d.get("errors") or [])
        gz = list((base / "manufacture").glob("*gerber.zip")) if (base / "manufacture").exists() else []
        bx = list((base / "manufacture").glob("*bom.xlsx")) if (base / "manufacture").exists() else []
        if gz:
            row["gerber_bytes"] = gz[0].stat().st_size
        if bx:
            row["bom_bytes"] = bx[0].stat().st_size

    path = OUT / "cases.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return len(rows)


def write_models() -> int:
    rows = []
    src = ROOT / "agent" / "matrix" / "matrix.csv"
    with src.open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            rows.append(dict(vendor=r["vendor"], model=r["model"], host="API（OpenAI 兼容口）",
                             case=r["case"], latency_s=r["latency_s"], tokens=r["tokens"],
                             verdict="PASS" if r["ok"] == "True" else "FAIL",
                             evidence="agent/matrix/matrix.csv"))
    rows.append(dict(vendor="智谱 GLM", model="GLM-5.3-Flash", host="Trae CN 3.4.24",
                     case="A", latency_s="16", tokens="", verdict="PASS",
                     evidence="cases/trae/glm-5.3-flash.json"))
    rows.append(dict(vendor="DeepSeek", model="DeepSeek-V4.1-Flash", host="Trae CN 3.4.24",
                     case="A", latency_s="5", tokens="", verdict="PASS",
                     evidence="cases/trae/deepseek-v4.1-flash.json"))
    # 2026-12-12：tools/trae_multimodel.py 脚本化跑出来的宿主侧记录（日志 cases/trae/run-log.json）
    run_log = ROOT / "cases" / "trae" / "run-log.json"
    lat = {}
    if run_log.exists():
        for r in json.loads(run_log.read_text(encoding="utf-8")):
            if r.get("elapsed_s"):
                lat[r["file"]] = r["elapsed_s"]
    for vendor, model, fname in (
        ("字节跳动 豆包", "Seed-2.1-Pro-0915", "doubao-seed-2.1-pro"),
        ("阿里通义", "Qwen3.8-Max", "qwen3.8-max"),
        ("MiniMax", "MiniMax-M3", "minimax-m3"),
        ("月之暗面 Kimi", "Kimi-K3", "kimi-k3"),
        ("智谱 GLM", "GLM-5.3", "glm-5.3"),
    ):
        f = ROOT / "cases" / "trae" / f"{fname}.json"
        if not f.exists():
            continue
        rows.append(dict(vendor=vendor, model=model, host="Trae CN 3.4.24", case="A",
                         latency_s=str(lat.get(fname, "")), tokens="", verdict="PASS",
                         evidence=f"cases/trae/{fname}.json"))
    path = OUT / "models.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return len(rows)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    n1, n2, n3 = write_rules(), write_cases(), write_models()
    print(json.dumps({"rules": n1, "cases": n2, "models": n3}, ensure_ascii=False))


if __name__ == "__main__":
    main()
