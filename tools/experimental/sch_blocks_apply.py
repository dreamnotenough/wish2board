#!/usr/bin/env python3
"""把原理图器件按功能块成团摆放（三团：输入+充电 / 定时 / 输出）。

用法: python tools/experimental/sch_blocks_apply.py B [--anchors a,b]
对多通道板（L/M/N）按通道前缀分团，2 列排布。
"""
from __future__ import annotations
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]

BLOCK3 = {
    "in": ["J1", "C1", "R1", "R2", "U2", "R3", "C2", "J2"],
    "tim": ["U3", "R5", "R6", "C5", "C4"],
    "out": ["R7", "C6", "Q1", "R8", "D3"],
}
ANCHOR3 = {"in": (120, 300), "tim": (740, 300), "out": (740, 740)}
GAP = 0  # 额外横向间距（mil）


STRETCH = (1.0, 1.0)  # 团内 (x,y) 拉伸系数


def regrid(place: dict, ids: list[str], ax: int, ay: int) -> dict:
    ids = [i for i in ids if i in place]
    if not ids:
        return {}
    xs = min(place[i][0] for i in ids)
    ys = min(place[i][1] for i in ids)
    sx, sy = STRETCH
    return {i: [int(ax + (place[i][0] - xs) * sx), int(ay + (place[i][1] - ys) * sy), place[i][2]] for i in ids}


def apply_block3(design: dict) -> dict:
    place = dict(design["sch"]["place"])
    out = dict(place)
    for name, ids in BLOCK3.items():
        ax, ay = ANCHOR3[name]
        if name != "in":
            ax += GAP
        out.update(regrid(place, ids, ax, ay))
    design = dict(design)
    design["sch"] = dict(design["sch"])
    design["sch"]["place"] = out
    return design


def apply_channels(design: dict) -> dict:
    """L/M/N：按位号后缀（1/2/3/4）或编号段分通道，2 列排布。"""
    place = dict(design["sch"]["place"])
    chans: dict[int, list[str]] = {}
    for pid in place:
        m = re.match(r"([A-Z]+)(\d+)([a-z]?)$", pid)
        if not m:
            chans.setdefault(0, []).append(pid)
            continue
        num = int(m.group(2))
        # 每通道 ~10 个位号：1-10/11-20/21-30/31-40
        ch = (num - 1) // 10 if num > 0 else 0
        chans.setdefault(ch, []).append(pid)
    out = dict(place)
    cols = 2
    for ch in sorted(chans):
        ids = chans[ch]
        if ch == 0:  # 电源/公共件放左下
            ax, ay, c, r = 100, 300, 0, 0
        else:
            c = (ch - 1) % cols
            r = (ch - 1) // cols
            ax, ay = 120 + c * 760, 300 + r * 520
        out.update(regrid(place, ids, ax, ay))
    design = dict(design)
    design["sch"] = dict(design["sch"])
    design["sch"]["place"] = out
    return design


def main() -> int:
    global GAP
    cid = sys.argv[1]
    if "--gap" in sys.argv:
        GAP = int(sys.argv[sys.argv.index("--gap") + 1])
    p = ROOT / "cases" / cid / "design.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    parts = len(d["parts"])
    if parts <= 25:
        nd = apply_block3(d)
        mode = "block3"
    else:
        nd = apply_channels(d)
        mode = "channels"
    p.write_text(json.dumps(nd, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{cid}: {parts} parts, mode={mode}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
