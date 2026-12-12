#!/usr/bin/env python3
"""给 12 块板补顶层丝印「板名 · 层数 · 版本」。

调用 skill 的 eda.js run，脚本是 tools/add_board_silk.js（幂等）。
用法：python tools/add_silk_all.py [A B ...]    # 省略则跑全部 12 块
"""
from __future__ import annotations
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EDA = Path("D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts/eda.js")
CASES = ["A", "B", "D", "E", "K", "L", "M", "N", "P", "Q", "R", "T"]


FORCE = os.environ.get("SILK_FORCE", "")


def main() -> int:
    targets = sys.argv[1:] or CASES
    for c in targets:
        p = ROOT / "cases" / c / "design.json"
        d = json.loads(p.read_text(encoding="utf-8"))
        b = d.get("board") or {}
        if not b.get("width"):
            print(c, "no board size")
            continue
        text = f"{d.get('name', c)} · {b.get('layers', 2)}L · v1.0"
        args = json.dumps({"text": text, "w": b["width"], "h": b["height"], **({"force": FORCE} if FORCE else {})}, ensure_ascii=False)
        r = subprocess.run(
            ["node", str(EDA), "run", "--dir", str(ROOT / "cases" / c / "out"),
             "--file", str(ROOT / "tools" / "add_board_silk.js"), "--pcb", "--args", args],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180,
        )
        out = (r.stdout or "").strip().splitlines()
        tail = out[-1] if out else (r.stderr or "")[:120]
        print(f"{c}: {tail}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
