#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 autoFrames 换成显式 frames，并给左右留出“扇出标签”的余量。

auto 框只取器件 bbox，16 脚连接器的左侧扇出/标签会跑到框外。本工具按
「器件 bbox + 左右 150 / 上下 60/90 mil」重算每个 block 的虚线框，
写进 design.json 的 sch.frames（键为 block 序号 1..n，0 是 block 列表第一个）。

用法：python tools/fit_frames_labels.py --design cases/K/design.json [--apply]
"""
from __future__ import annotations
import argparse, json
from pathlib import Path

PAD_L, PAD_R, PAD_B, PAD_T = 150, 150, 60, 95


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--design", required=True)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--left", type=int, default=PAD_L)
    ap.add_argument("--right", type=int, default=PAD_R)
    a = ap.parse_args()
    dp = Path(a.design)
    des = json.loads(dp.read_text(encoding="utf-8"))
    place = des["sch"]["place"]
    frames = {}
    for bi, blk in enumerate(des["blocks"], start=1):
        xs = [place[r][0] for r in blk["parts"] if r in place]
        ys = [place[r][1] for r in blk["parts"] if r in place]
        if not xs:
            continue
        x1, x2 = min(xs) - a.left, max(xs) + a.right
        y1, y2 = min(ys) - PAD_B, max(ys) + PAD_T
        frames[str(bi)] = [int(x1), int(y1), int(x2), int(y2)]
    print(json.dumps(frames, ensure_ascii=False))
    if a.apply:
        des["sch"]["frames"] = frames
        des["sch"]["autoFrames"] = False
        dp.write_text(json.dumps(des, ensure_ascii=False, indent=1), encoding="utf-8")
        print("written", dp)


if __name__ == "__main__":
    main()
