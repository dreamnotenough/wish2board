#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""多边形铺铜（POUR 形状整块多边形）批处理。

对每个案例：
  1. 读 design.json 的 board.width/height（mil）；
  2. 用 tools/pour_poly.js 生成 CONFIG 并在工程里 run（先删旧 GND FILL，再建多边形 FILL）；
  3. 跑本地 DRC（--clearance 4）记录错误/告警/评分。

用法：python tools/repour_poly.py [--cases A,B] [--grid 5]
"""
import argparse
import json
import os
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILL = pathlib.Path(r"D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts")
CLI = os.environ.get("LCEDA_PRO_CLI", r"D:/lceda-pro/lceda-pro.exe")


def run_cmd(cmd, timeout=1800):
    env = dict(os.environ, LCEDA_PRO_CLI=CLI)
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore", timeout=timeout, env=env)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default="")
    ap.add_argument("--grid", type=float, default=5.0)
    ap.add_argument("--clearance", type=float, default=12.0)
    ap.add_argument("--skip-existing", action="store_true")
    args = ap.parse_args()

    cases = [c.strip() for c in args.cases.split(",") if c.strip()] if args.cases else \
        [p.name for p in sorted((ROOT / "cases").iterdir()) if (p / "design.json").exists()]
    body = (ROOT / "tools" / "pour_poly.js").read_text(encoding="utf-8")
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="poly_"))
    results = {}

    for c in cases:
        cdir = ROOT / "cases" / c
        out = cdir / "out"
        dj = json.loads((cdir / "design.json").read_text(encoding="utf-8"))
        bw = dj["board"]["width"]
        bh = dj["board"]["height"]
        cfg = {"w": bw, "h": bh, "inset": 10, "grid": args.grid, "clear": args.clearance,
               "layers": [1, 2], "net": "GND", "thermal": True, "simplify": 3.5,
               "dryRun": False, "cleanExisting": True}
        js = tmp / f"{c}.js"
        js.write_text("const CONFIG = " + json.dumps(cfg) + ";\n" + body, encoding="utf-8")
        rc, txt = run_cmd(["node", str(SKILL / "eda.js"), "run", "--dir", str(out), "--file", str(js), "--pcb"])
        rep = None
        try:
            v = json.loads(txt)
            rep = v.get("value") or v
        except Exception:
            rep = {"raw": txt[-400:]}
        # 本地 DRC
        _, dtxt = run_cmd(["node", str(SKILL / "drc.js"), "--dir", str(out), "--clearance", "4", "--json"], timeout=600)
        drc = {}
        try:
            d = json.loads(dtxt)
            drc = {"errors": d.get("errors"), "warnings": d.get("warnings"), "score": d.get("score"),
                   "codes": [x.get("code") for x in (d.get("findings") or [])]}
        except Exception:
            pass
        results[c] = {"pour": rep, "drc": drc}
        print(f"== {c}: polys={rep.get('polys')} removed={rep.get('removedFills')} "
              f"err={drc.get('errors')} warn={drc.get('warnings')} score={drc.get('score')}", flush=True)

    (ROOT / "cases" / "repour-poly-results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print("written cases/repour-poly-results.json")


if __name__ == "__main__":
    main()
