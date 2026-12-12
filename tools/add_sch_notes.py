#!/usr/bin/env python3
"""在原理图右下角写「PCB 布线红线」注释块（参照用户示例图的做法）。

坐标原点：图框左下角内侧约为 (0,0)，x 向右、y 向上（mil）。
注释块默认从 (40,250) 起向下排，每行 26 mil；标题 14 号、正文 10 号。
注意：每次 build 会重写 .esch2，重建后需要再跑一次本脚本。

用法：python tools/add_sch_notes.py K [L ...] [--x 40] [--y 250]
"""
from __future__ import annotations
import argparse, subprocess, sys
from pathlib import Path

ADD = Path("D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts/add-text.js")

TITLE = "PCB 布线红线"
RULES = [
    "1) 电源 24 mil、信号 10 mil、GND 走铺铜",
    "2) 过孔 24/12 mil，缝合孔间距 100 mil",
    "3) 焊盘四周留 6 mil 净空，热焊盘 4 辐条",
    "4) 丝印不压焊盘，器件位号全部可见",
]


def add(out: Path, sch: str, sheet: str, text: str, x: float, y: float, size: float) -> None:
    r = subprocess.run(["node", str(ADD), "--dir", str(out), "--sch", sch, "--sheet", sheet,
                        "--value", text, "--x", str(x), "--y", str(y), "--size", str(size)],
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        sys.exit((r.stderr or r.stdout)[:300])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", nargs="+")
    ap.add_argument("--x", type=float, default=40)
    ap.add_argument("--y", type=float, default=250)
    ap.add_argument("--sch", default="Schematic1")
    ap.add_argument("--sheet", default="P1")
    a = ap.parse_args()
    for c in a.cases:
        out = Path(__file__).resolve().parent.parent / "cases" / c / "out"
        add(out, a.sch, a.sheet, TITLE, a.x, a.y, 14)
        yy = a.y - 30
        for line in RULES:
            add(out, a.sch, a.sheet, line, a.x, yy, 10)
            yy -= 22
        print(f"{c}: notes written at ({a.x},{a.y})")


if __name__ == "__main__":
    main()
