#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""整页平移 + 按「器件 bbox + 标签余量」重设每个 block 的虚线框。

解决两件事：
1. autoFrames 只按器件 bbox 画框，16 脚连接器向外的扇出/标签会跑到框外；
2. 左端器件贴边时，扇出标签会压到图纸边框外。

做法：先算需要的最小左边距 `NEED_LEFT`（默认 210 mil：150 框边距 + 60 余量），
若 `min(parts.x) - NEED_LEFT < MARGIN_MIN`（默认 60），整页（place/wires/flags/frames）
右移差值；再按 block 重算 frames = bbox ± (150,150,60,95)。

用法：python tools/sch_fit_page.py --design cases/K/design.json [--apply]
"""
from __future__ import annotations
import argparse, json
from pathlib import Path

NEED_LEFT, MARGIN_MIN = 210, 60
PAD_L, PAD_R, PAD_B, PAD_T = 150, 150, 60, 95


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--design", required=True)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    dp = Path(args.design)
    des = json.loads(dp.read_text(encoding="utf-8"))
    sch = des["sch"]
    place = sch["place"]
    xs = [v[0] for v in place.values()]
    dx = max(0, MARGIN_MIN - (min(xs) - NEED_LEFT))
    dy = 0
    if dx or dy:
        for r, v in place.items():
            v[0] += dx
            v[1] += dy
        for w in sch.get("wires", []):
            w["points"] = [[p[0] + dx, p[1] + dy] for p in w["points"]]
        for f in sch.get("flags", []) or []:
            f["at"] = [f["at"][0] + dx, f["at"][1] + dy]
        if sch.get("frames"):
            sch["frames"] = {k: [int(v[0] + dx), int(v[1] + dy), int(v[2] + dx), int(v[3] + dy)]
                             for k, v in sch["frames"].items()}
    def calc_frames(pl):
        fr = {}
        for bi, blk in enumerate(des["blocks"], start=1):
            refs = [r for r in blk["parts"] if r in pl]
            if not refs:
                continue
            xs2 = [pl[r][0] for r in refs]
            ys2 = [pl[r][1] for r in refs]
            fr[str(bi)] = [int(min(xs2) - PAD_L), int(min(ys2) - PAD_B),
                           int(max(xs2) + PAD_R), int(max(ys2) + PAD_T)]
        return fr

    frames = {}
    for bi, blk in enumerate(des["blocks"], start=1):
        refs = [r for r in blk["parts"] if r in place]
        if not refs:
            continue
        xs2 = [place[r][0] for r in refs]
        ys2 = [place[r][1] for r in refs]
        frames[str(bi)] = [int(min(xs2) - PAD_L), int(min(ys2) - PAD_B),
                           int(max(xs2) + PAD_R), int(max(ys2) + PAD_T)]
    # 去重：两框若同时有 x、y 重叠，沿“重叠更小”的轴从中缝切开
    def overlap(f1, f2):
        ox = min(f1[2], f2[2]) - max(f1[0], f2[0])
        oy = min(f1[3], f2[3]) - max(f1[1], f2[1])
        return ox, oy

    for _ in range(8):
        changed = False
        ks = list(frames)
        for i in range(len(ks)):
            for j in range(i + 1, len(ks)):
                k1, k2 = ks[i], ks[j]
                f1, f2 = frames[k1], frames[k2]
                ox, oy = overlap(f1, f2)
                if ox <= 0 or oy <= 0:
                    continue
                if ox <= oy:   # 横向重叠更小 → 在 x 上切
                    cut = (max(f1[0], f2[0]) + min(f1[2], f2[2])) // 2
                    left, right = (k1, k2) if f1[0] <= f2[0] else (k2, k1)
                    frames[left][2] = cut - 8
                    frames[right][0] = cut + 8
                else:          # 纵向重叠更小 → 在 y 上切
                    cut = (max(f1[1], f2[1]) + min(f1[3], f2[3])) // 2
                    low, high = (k1, k2) if f1[1] <= f2[1] else (k2, k1)
                    frames[low][3] = cut - 8
                    frames[high][1] = cut + 8
                changed = True
        if not changed:
            break

    # 标题栏禁带：sheet 高度 = maxY+160，标题栏占底部 ~160；若某框的 x2 已进入右 34%
    # 且 y1 落进底部 210，就把整页上移到 y1 >= 260（dy 只改坐标，不动电气）
    needW = max([v[0] for v in place.values()] + [f[2] for f in frames.values()]) + 60
    risk = [f for f in frames.values() if f[2] > 0.66 * needW and f[1] < 210]
    dy = 0
    if risk:
        dy = 260 - min(f[1] for f in risk)
        if dy > 0:
            for r, v in place.items():
                v[1] += dy
            for w in sch.get("wires", []):
                w["points"] = [[p[0], p[1] + dy] for p in w["points"]]
            for f in sch.get("flags", []) or []:
                f["at"] = [f["at"][0], f["at"][1] + dy]
            frames = {k: [v[0], v[1] + dy, v[2], v[3] + dy] for k, v in frames.items()}
    print(json.dumps({"dx": dx, "dy": dy, "frames": frames}, ensure_ascii=False))
    if args.apply:
        sch["frames"] = frames
        sch["autoFrames"] = False
        dp.write_text(json.dumps(des, ensure_ascii=False, indent=1), encoding="utf-8")
        print("written", dp, "dx=", dx)


if __name__ == "__main__":
    main()
