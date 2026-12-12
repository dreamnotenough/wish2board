#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""跑客户端规则集 DRC（JLCPCB Capability）并把结构化结果落到 cases/<c>/out/drc-client.json。

用法：python tools/client_drc.py A B ...   （不给就是 12 块）
"""
from __future__ import annotations
import json, os, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = Path("D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3")
CLI = "D:/lceda-pro/lceda-pro.exe"
SCRIPT = ROOT / "examples/01-blink555/drc_client.js"

def run_one(c: str) -> dict:
    env = dict(os.environ, LCEDA_PRO_CLI=CLI)
    r = subprocess.run(["node", str(SKILL / "scripts/eda.js"), "run", "--dir", str(ROOT / "cases" / c / "out"),
                        "--file", str(SCRIPT), "--pcb"], capture_output=True, text=True, env=env, timeout=300)
    txt = r.stdout + r.stderr
    i = txt.find("{"); j = txt.rfind("}")
    if i < 0 or j < 0:
        return {"ok": False, "error": txt[-400:]}
    d = json.loads(txt[i:j + 1])
    v = d.get("value") or {}
    errs = []
    def walk(x):
        if isinstance(x, dict):
            if x.get("errorObjType") and x.get("objs"):
                prm = ((x.get("explanation") or {}).get("param") or {})
                md = str(prm.get("minDistance") or "").replace("mil", "")
                sb = str(prm.get("shouldBe") or "").replace("mil", "").replace(">=", "")
                errs.append({"type": x["errorObjType"], "objs": x.get("objs") or [],
                             "minDist": float(md) if md else None,
                             "clearance": float(sb) if sb else None,
                             "suffix": [(x.get("obj1") or {}).get("suffix"), (x.get("obj2") or {}).get("suffix")],
                             "kinds": [(x.get("obj1") or {}).get("typeName"), (x.get("obj2") or {}).get("typeName")],
                             "layer": x.get("layer")})
            for vv in x.values(): walk(vv)
        elif isinstance(x, list):
            for it in x: walk(it)
    walk(v.get("sample"))
    return {"ok": True, "passed": v.get("passed"), "count": len(errs), "client_count": v.get("count"), "rule": v.get("cfgName"),
            "errors": errs, "at": __import__("datetime").datetime.now().isoformat(timespec="seconds")}

def main() -> None:
    cases = sys.argv[1:] or list("ABDEKLMNPQRT")
    for c in cases:
        res = run_one(c)
        out = ROOT / "cases" / c / "out" / "drc-client.json"
        out.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        print(c, "passed=", res.get("passed"), "count=", res.get("count"), "errors=", len(res.get("errors") or []))

if __name__ == "__main__":
    main()
