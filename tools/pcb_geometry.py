#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把 design.json 的贴装数据算成绝对焊盘坐标，用于布局/布线引擎。

用法：
    python tools/pcb_geometry.py cases/A/design.json            # 打印汇总
    python tools/pcb_geometry.py cases/A/design.json --pads     # 打印每个焊盘
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def rot(dx: float, dy: float, deg: float) -> tuple[float, float]:
    d = int(round(deg)) % 360
    if d == 0:
        return dx, dy
    if d == 90:
        return -dy, dx
    if d == 180:
        return -dx, -dy
    if d == 270:
        return dy, -dx
    raise SystemExit(f"只支持 90 度倍数旋转，收到 {deg}")


def pads_of(design: dict) -> list[dict]:
    place = design["pcb"]["place"]
    out = []
    for part in design["parts"]:
        ref = part["id"]
        if ref not in place:
            continue
        px, py, prot = place[ref]
        pins = part.get("pins", {})
        for num, dx, dy, w, h in part["footprint"]["pads"]:
            ox, oy = rot(dx, dy, prot)
            out.append({
                "ref": ref,
                "num": num,
                "net": pins.get(num),
                "x": round(px + ox, 3),
                "y": round(py + oy, 3),
                "w": w,
                "h": h,
                "rot": (prot + 0) % 180,
                "part_rot": prot,
            })
    return out


def nets_of(pads: list[dict]) -> dict[str, list[dict]]:
    nets: dict[str, list[dict]] = {}
    for p in pads:
        if not p["net"]:
            continue
        nets.setdefault(p["net"], []).append(p)
    return nets


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("design")
    ap.add_argument("--pads", action="store_true")
    args = ap.parse_args()
    d = json.loads(Path(args.design).read_text(encoding="utf-8"))
    pads = pads_of(d)
    nets = nets_of(pads)
    print(json.dumps({
        "board": d["board"],
        "parts": len(d["pcb"]["place"]),
        "pads": len(pads),
        "nets": {k: len(v) for k, v in sorted(nets.items(), key=lambda kv: -len(kv[1]))},
    }, ensure_ascii=False, indent=2))
    if args.pads:
        for p in pads:
            print(f"{p['ref']:>4}.{p['num']:<6} {p['net'] or '-':<10} {p['x']:>8.3f} {p['y']:>8.3f} {p['w']}x{p['h']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
