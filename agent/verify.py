"""验收层：生成工程 → 本地 DRC → 客户端 DRC → 出制造文件 → 截图。

每一步都留原始输出（build.log / drc-local.json / drc-client.json / gerber / bom），
report.json 只汇总这些文件的结论，不自己编数字。
"""

from __future__ import annotations

import base64
import json
import os
import re
import subprocess
import time
from pathlib import Path

SKILL = Path(os.environ.get("EASYEDA_SKILL", r"D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3"))
CLI = os.environ.get("LCEDA_PRO_CLI", r"D:/lceda-pro/lceda-pro.exe")
TOOLS = Path(__file__).resolve().parent / "tools"


def _run(cmd: list[str], cwd: Path | None = None, timeout: int = 900) -> dict:
    env = dict(os.environ, LCEDA_PRO_CLI=CLI)
    t0 = time.time()
    p = subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True,
                       text=True, encoding="utf-8", errors="replace",
                       timeout=timeout, env=env)
    return {"code": p.returncode, "out": p.stdout or "", "err": p.stderr or "",
            "sec": round(time.time() - t0, 1)}


def _json_of(text: str) -> dict | None:
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end <= start:
        return None
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None


def _gates(text: str) -> dict:
    g = {}
    for key, pat in (("netcheck", r"netcheck:\s*(.+)"),
                     ("lint", r"lint\s+(\d+)/100"),
                     ("drc", r"drc\s+(\d+)/100"),
                     ("validate", r"validate:\s*(.+)")):
        m = re.findall(pat, text)
        if m:
            g[key] = m[-1].strip().rstrip(";")
    return g


def client_ready() -> tuple[bool, str]:
    """开跑前先探一次客户端。没装/没启动就别让它跑到一半才炸。"""
    if not Path(CLI).exists():
        return False, f"没找到客户端：{CLI}（可用环境变量 LCEDA_PRO_CLI 指到 lceda-pro.exe）"
    r = _run([CLI, "doctor"], timeout=90)
    j = _json_of(r["out"]) or {}
    v = j.get("value") or {}
    if v.get("connected") and v.get("versionMatch"):
        return True, f"connected，{v.get('bridgeVersion')}"
    return False, "客户端存在但 CLI 未连通（先在客户端里打开一次、并确认 CLI 已启用）"


def verify(design_path: Path, out_dir: Path, name: str = "wishboard") -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    report: dict = {"design": str(design_path), "project": str(out_dir), "steps": {}}

    ok, why = client_ready()
    report["client"] = {"ready": ok, "detail": why}
    if not ok:
        report["status"] = "no-client"
        report["message"] = (
            f"{why}。本仓库的生成链路要调用嘉立创 EDA 专业版内置 CLI（4.1.70+，本机实测 4.1.126），"
            "没有客户端时只有契约校验、拒单判定和自检能跑："
            "`python agent/selftest.py`、`python agent/pipeline.py --case cases/C --skip-llm`。")
        return report

    # 1) 生成工程
    build = _run(["node", str(SKILL / "scripts" / "build.js"),
                  "--design", str(design_path), "--dir", str(out_dir),
                  "--report", str(out_dir / "build.json"), "--force"])
    (out_dir / "build.log").write_text(build["out"] + "\n" + build["err"], encoding="utf-8")
    report["steps"]["build"] = {"code": build["code"], "sec": build["sec"],
                                "gates": _gates(build["out"] + build["err"]),
                                "log": str(out_dir / "build.log")}
    if build["code"] != 0:
        report["status"] = "build-failed"
        report["steps"]["build"]["tail"] = (build["out"] + build["err"]).strip().splitlines()[-6:]
        return report

    # 2) 本地 DRC（比客户端更严的自定口径）
    local = _run(["node", str(SKILL / "scripts" / "drc.js"), "--dir", str(out_dir),
                  "--json", "--clearance", "6"])
    (out_dir / "drc-local.json").write_text(local["out"] or local["err"], encoding="utf-8")
    lj = _json_of(local["out"]) or {}
    report["steps"]["drc_local"] = {
        "code": local["code"], "sec": local["sec"],
        "errors": lj.get("errors"), "warnings": lj.get("warnings"), "score": lj.get("score"),
        "findings": (lj.get("findings") or [])[:5],
    }

    # 3) 客户端 DRC（嘉立创自己的能力档）
    cli_drc = _run(["node", str(SKILL / "scripts" / "eda.js"), "run", "--dir", str(out_dir),
                    "--file", str(TOOLS / "drc.js"), "--pcb", "--timeout", "300000"])
    (out_dir / "drc-client.json").write_text(cli_drc["out"] or cli_drc["err"], encoding="utf-8")
    cj = _json_of(cli_drc["out"]) or {}
    cv = cj.get("value") or {}
    report["steps"]["drc_client"] = {"code": cli_drc["code"], "sec": cli_drc["sec"],
                                     "cfg": cv.get("cfgName"), "passed": cv.get("passed")}

    # 4) 制造文件
    exp = _run(["node", str(SKILL / "scripts" / "eda.js"), "run", "--dir", str(out_dir),
                "--file", str(TOOLS / "export.js"), "--pcb", "--timeout", "300000"])
    (out_dir / "export.json").write_text(exp["out"] or exp["err"], encoding="utf-8")
    ej = _json_of(exp["out"]) or {}
    ev = ej.get("value") or {}
    man = out_dir / "manufacture"
    man.mkdir(exist_ok=True)
    made = {}
    for key, fn in (("gerber", f"{name}_gerber.zip"), ("bom", f"{name}_bom.xlsx")):
        blob = (ev.get(key) or {}).get("b64")
        if blob:
            (man / fn).write_bytes(base64.b64decode(blob))
            made[fn] = (man / fn).stat().st_size
    report["steps"]["export"] = {"code": exp["code"], "sec": exp["sec"], "files": made}

    # 5) 截图（原理图逐页 + PCB 整板）
    shots = out_dir / "shots"
    shots.mkdir(exist_ok=True)
    for doc, sub in (("sch", "sch"), ("pcb", "pcb")):
        r = _run(["node", str(SKILL / "scripts" / "eda.js"), "screenshot",
                  "--dir", str(out_dir), "--out", str(shots / sub), "--doc", doc])
        report["steps"][f"shot_{doc}"] = {"code": r["code"], "sec": r["sec"]}

    report["status"] = "ok"
    return report
