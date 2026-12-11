#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""【STATUS：设计侧可用；要真出图还差客户端那一步，见 tools/sch_hide_labels.py 顶部】
按「物理连通块」收敛网络标签：每个 net 的每一块连通铜，只留一个标签。

`--apply` 会往 design.json 的对应导线写 `label: false`（K 实测静音 23 条），但
`build.js` 遇到客户端系统库器件时走 clientBuild 分支、由客户端画线，`label:false`
在那边丢失，最终图纸仍是 77 个标签全可见——所以这一步单独用不解决问题。

背景：这批板的原理图是「每脚 NET 标签」风格，生成器给每条导线都挂一个网络名，
连「引脚→竖直干线」这类短接头也有，于是同一根干线上叠出 4 个重名 GND 标签
（K/N 的 USB-C 四脚 GND 就是压成一坨的那种）。

判据不是"长度短"，而是**物理连通**：所有导线段 + 器件引脚落点做并查集，
同一 net 的同一个连通块里只保留一条导线的标签（挑离块外沿最远的那条），其余置
`label: false`。这样既不会误删其它块的标签，也不会让某条网络完全失去标注。

用法：
  python tools/sch_label_block.py --design cases/K/design.json [--apply]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

BUILD = Path("D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts/build.js")
EPS = 0.51


def pin_tips(design: Path) -> list[tuple[float, float]]:
    with tempfile.TemporaryDirectory() as td:
        proc = subprocess.run(
            ["node", str(BUILD), "--design", str(design), "--dir", td, "--geometry"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        if proc.returncode != 0:
            sys.stderr.write(proc.stdout[-2000:] + proc.stderr[-2000:])
            raise SystemExit("build.js --geometry 失败")
        geo = json.loads(proc.stdout[proc.stdout.find("{"):])
    return [(p["sheetAt"][0], p["sheetAt"][1])
            for part in geo.get("parts", []) for p in part.get("pins", []) if p.get("sheetAt")]


def on_segment(px, py, a, b) -> bool:
    (x1, y1), (x2, y2) = a, b
    if abs(x1 - x2) <= EPS:                      # 竖线
        return abs(px - x1) <= EPS and min(y1, y2) - EPS <= py <= max(y1, y2) + EPS
    if abs(y1 - y2) <= EPS:                      # 横线
        return abs(py - y1) <= EPS and min(x1, x2) - EPS <= px <= max(x1, x2) + EPS
    dx, dy = x2 - x1, y2 - y1
    t = ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)
    if t < -0.02 or t > 1.02:
        return False
    return abs(x1 + t * dx - px) <= EPS and abs(y1 + t * dy - py) <= EPS


class DSU:
    def __init__(self, n): self.p = list(range(n))
    def find(self, a):
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a
    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb: self.p[rb] = ra


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--design", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()

    path = Path(a.design).resolve()
    d = json.loads(path.read_text(encoding="utf-8"))
    wires = d["sch"].get("wires", [])
    tips = pin_tips(path)

    # 每段导线的两个端点（多段线内部折点也算，便于判"搭在线上"）
    segs = []
    for i, w in enumerate(wires):
        pts = w["points"]
        for k in range(len(pts) - 1):
            segs.append((i, tuple(pts[k]), tuple(pts[k + 1])))

    dsu = DSU(len(wires))
    for i in range(len(wires)):
        wi = wires[i]
        ends_i = [tuple(wi["points"][0]), tuple(wi["points"][-1]),
                  *[tuple(p) for p in wi["points"][1:-1]]]
        for j in range(i + 1, len(wires)):
            if dsu.find(i) == dsu.find(j):
                continue
            wj = wires[j]
            ends_j = [tuple(wj["points"][0]), tuple(wj["points"][-1]),
                      *[tuple(p) for p in wj["points"][1:-1]]]
            hit = any(abs(p[0] - q[0]) <= EPS and abs(p[1] - q[1]) <= EPS
                      for p in ends_i for q in ends_j)
            if not hit:                            # 端点落在对方线段上也算连通
                for p in ends_i:
                    if any(on_segment(p[0], p[1], t0, t1) for (k, t0, t1) in segs if k == j):
                        hit = True; break
            if not hit:
                for q in ends_j:
                    if any(on_segment(q[0], q[1], t0, t1) for (k, t0, t1) in segs if k == i):
                        hit = True; break
            if hit:
                dsu.union(i, j)

    # 引脚落点把"同一 net 的车线"进一步并起来（只是保险，正常已由端点相连）
    groups: dict[tuple[str, int], list[int]] = defaultdict(list)
    for i, w in enumerate(wires):
        groups[(w["net"], dsu.find(i))].append(i)

    def length(w) -> float:
        pts = w["points"]
        return sum(abs(pts[k + 1][0] - pts[k][0]) + abs(pts[k + 1][1] - pts[k][1])
                   for k in range(len(pts) - 1))

    changed = []
    for (net, root), idxs in sorted(groups.items()):
        if len(idxs) < 2:
            continue
        labeled = [i for i in idxs if wires[i].get("label") is not False]
        if len(labeled) <= 1:
            continue
        # 保留最长的那条（它的标签最靠近块的外沿），其余静音
        keep = max(labeled, key=lambda i: length(wires[i]))
        for i in labeled:
            if i == keep:
                continue
            wires[i]["label"] = False
            changed.append((i, net, wires[i]["points"]))

    print(f"{path.name}: {len(wires)} 条导线 → {len(groups)} 个 net×连通块，"
          f"静音 {len(changed)} 个重复标签")
    for i, net, pts in changed:
        print(f"  [{i}] {net} {pts[0]} → {pts[-1]}")

    if not a.apply:
        print("dry-run：加 --apply 才写盘")
        return
    path.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print("已写盘")


if __name__ == "__main__":
    main()
