#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把同一网络、端点相接的短接头合并成一条多段线，减少重复的网络名标签。

为什么：`scripts/build.js` 走客户端分支时，每条导线都会被画上一次网络名
（`sch_SourcePrimitiveWire.add()` 之后 `valueVisible:false` 的补救会失败并被 catch 吞掉，
见 docs/PROGRESS.md §3.9）。于是「同网络两根引脚 → 各自一根短接头」就并排出现两个
一模一样的标签（K/N 的 J1 上 `GND GND`、`VBUS VBUS`、`SBU2 SBU2`…）。
把两根接头合并成一条经过公共点的多段线后，导线只剩一条，标签也就只剩一个。

只合并「同 net + 端点完全重合」的导线；不移动器件、不改引脚落点，
所以 netcheck 结果应保持不变（合并前后是同一张图）。

用法：
  python tools/sch_merge_stubs.py --design cases/K/design.json [--apply] [--max-len 200]
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path


def merge_lines(a: list, b: list):
    """两条折线若共享一个端点，返回合并后的折线；否则 None。"""
    if a[0] == b[0]:
        return list(reversed(a)) + b[1:]
    if a[0] == b[-1]:
        return list(reversed(a)) + list(reversed(b))[1:]
    if a[-1] == b[0]:
        return a + b[1:]
    if a[-1] == b[-1]:
        return a + list(reversed(b))[1:]
    return None


def length(pts) -> float:
    return sum(((pts[i + 1][0] - pts[i][0]) ** 2 + (pts[i + 1][1] - pts[i][1]) ** 2) ** 0.5
               for i in range(len(pts) - 1))


def merge_pass(wires: list, max_len: float):
    best = None
    for i in range(len(wires)):
        for j in range(i + 1, len(wires)):
            a, b = wires[i], wires[j]
            if a["net"] != b["net"]:
                continue
            pts = merge_lines(a["points"], b["points"])
            if pts is None:
                continue
            # 合并后不许出现重复点（会画成来回折返）
            if len(set(map(tuple, pts))) != len(pts):
                continue
            if length(pts) > max_len:
                continue
            score = length(a["points"]) + length(b["points"])
            if best is None or score < best[0]:
                best = (score, i, j, pts)
    return best


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--design", required=True)
    ap.add_argument("--max-len", type=float, default=200.0, help="合并后导线最大长度（mil）")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    path = Path(args.design)
    d = json.loads(path.read_text(encoding="utf-8"))
    wires = d["sch"]["wires"]
    before = len(wires)
    merged = 0
    while True:
        w = copy.deepcopy(wires)
        best = None
        for i in range(len(w)):
            for j in range(i + 1, len(w)):
                if w[i]["net"] != w[j]["net"]:
                    continue
                pts = merge_lines(w[i]["points"], w[j]["points"])
                if pts is None or len(set(map(tuple, pts))) != len(pts):
                    continue
                if length(pts) > args.max_len:
                    continue
                sc = length(w[i]["points"]) + length(w[j]["points"])
                if best is None or sc < best[0]:
                    best = (sc, i, j, pts)
        if best is None:
            break
        _, i, j, pts = best
        keep = {"net": w[i]["net"], "points": pts,
                "label": bool(w[i].get("label", True) or w[j].get("label", True))}
        for k in sorted((i, j), reverse=True):
            del wires[k]
        wires.append(keep)
        merged += 1
    print(json.dumps({"design": str(path), "before": before, "after": len(wires),
                      "merged": merged}, ensure_ascii=False))
    if args.apply:
        d["sch"]["wires"] = wires
        path.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        print("已写盘")
    else:
        print("dry-run：未写盘（加 --apply 生效）")


if __name__ == "__main__":
    main()
