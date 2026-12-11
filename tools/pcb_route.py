#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""从客户端导出的焊盘坐标算两层布线，生成可在客户端执行的 route.js。

输入：`C:/Users/ASUS/AppData/Local/Temp/pads_dump.json`（eda.pcb_PrimitivePad.getAll() 的落盘）
输出：
  - route.js    交给 `node scripts/eda.js run --dir <project> --file route.js --pcb --save`
  - tracks.json 同一条布线的声明式形式（可并回 design.json 的 pcb.tracks/vias）

算法：栅格 20 mil + 双层 A*，跨层用 via（成本 26），先布电源再布信号；
每个网络按最小生成树的边逐个连，已布铜线进入障碍表，保证不相交。
"""
from __future__ import annotations

import heapq
import json
import math
import os
import sys
from pathlib import Path

GRID = float(os.environ.get("ROUTE_GRID", 10.0))   # mil
CLEAR = float(os.environ.get("ROUTE_CLEAR", 6.0))  # 线到线/焊盘的最小间距（mil）
EDGE = float(os.environ.get("ROUTE_EDGE", 40.0))   # 板边留白（E 板有焊盘贴到边，用 ROUTE_EDGE=14）
NO_VIA = os.environ.get("ROUTE_NO_VIA", "") == "1"
VIA_COST = 26.0
TURN_COST = 1.2
WIDTH_SIG = float(os.environ.get("ROUTE_W_SIG", 8.0))
WIDTH_PWR = float(os.environ.get("ROUTE_W_PWR", 16.0))
VIA_DRILL = float(os.environ.get("ROUTE_VIA_DRILL", 24.0))
VIA_DIA = float(os.environ.get("ROUTE_VIA_DIA", 44.0))

PWR = {"GND", "VBUS", "VBAT", "3V3", "VBAT_SW"}


def load(path: Path) -> tuple[dict, list[dict]]:
    raw = path.read_text(encoding="utf-8")
    d = json.loads(raw[raw.find("{"):])
    v = d["value"] if "value" in d else d
    return v, v["pads"]


def pad_layers(p: dict) -> list[int]:
    """焊盘允许连线的层索引：通孔(有 hole)两层都行，SMD 只有自己那一层。"""
    if p.get("hole"):
        return [0, 1]
    lay = int(p.get("layer") or 1)
    return [0] if lay == 1 else [1]


def pad_rect(p: dict) -> tuple[float, float, float, float]:
    w, h = float(p["pad"][1]), float(p["pad"][2])
    if int(round(p.get("rot") or 0)) % 180 == 90:
        w, h = h, w
    return p["x"] - w / 2, p["y"] - h / 2, p["x"] + w / 2, p["y"] + h / 2


class Grid:
    def __init__(self, w: float, h: float):
        self.w, self.h = w, h
        self.nx = int((w - 2 * EDGE) // GRID) + 1
        self.ny = int((h - 2 * EDGE) // GRID) + 1
        self.blocked = [bytearray(self.nx * self.ny) for _ in range(2)]
        self.net_at = [dict() for _ in range(2)]

    def cx(self, i: int) -> float:
        return EDGE + i * GRID

    def cy(self, j: int) -> float:
        return EDGE + j * GRID

    def to_cell(self, x: float, y: float) -> tuple[int, int]:
        return (int(round((x - EDGE) / GRID)), int(round((y - EDGE) / GRID)))

    def inside(self, i: int, j: int) -> bool:
        return 0 <= i < self.nx and 0 <= j < self.ny

    def block_rect(self, x0, y0, x1, y1, layer: int, net: str | None = None):
        i0, j0 = self.to_cell(x0, y0)
        i1, j1 = self.to_cell(x1, y1)
        for i in range(max(0, i0), min(self.nx - 1, i1) + 1):
            for j in range(max(0, j0), min(self.ny - 1, j1) + 1):
                self.blocked[layer][i * self.ny + j] = 1
                if net:
                    self.net_at[layer][(i, j)] = net

    def block_seg(self, a, b, width: float, layer: int, net: str):
        x0, y0 = a
        x1, y1 = b
        half = width / 2 + CLEAR
        if abs(y0 - y1) < 0.5:  # horizontal
            self.block_rect(min(x0, x1) - half, y0 - half, max(x0, x1) + half, y0 + half, layer, net)
        elif abs(x0 - x1) < 0.5:
            self.block_rect(x0 - half, min(y0, y1) - half, x0 + half, max(y0, y1) + half, layer, net)
        else:  # 斜线（少量），按外接矩形保守处理
            self.block_rect(min(x0, x1) - half, min(y0, y1) - half, max(x0, x1) + half, max(y0, y1) + half, layer, net)


def astar(g: Grid, start: tuple[int, int], goal: tuple[int, int], net: str,
          width: float, goal_layer: int | None = None,
          start_layer: int = 0) -> list[tuple[float, float, int]] | None:
    """返回 [(x, y, layer), ...]（含端点栅格坐标）。"""
    sx, sy = start
    gx, gy = goal
    if not (g.inside(sx, sy) and g.inside(gx, gy)):
        return None
    start_node = (sx, sy, start_layer, -1)
    openq = [(0.0, 0.0, start_node)]
    best = {start_node: 0.0}
    came: dict = {}
    while openq:
        _, cost, node = heapq.heappop(openq)
        i, j, layer, d = node
        if (i, j) == (gx, gy) and (goal_layer is None or layer == goal_layer):
            path = [(i, j, layer)]
            cur = node
            while cur in came:
                cur = came[cur]
                path.append((cur[0], cur[1], cur[2]))
            return path[::-1]
        if best.get(node, 1e18) < cost - 1e-9:
            continue
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ni, nj = i + di, j + dj
            if not g.inside(ni, nj):
                continue
            if not cell_free(g, ni, nj, layer, net, width):
                continue
            step = 1.0
            turn = TURN_COST if (d not in (-1, 0, 1, 2, 3)) else 0.0
            ncost = cost + step
            nnode = (ni, nj, layer, dir_idx(di, dj))
            if ncost < best.get(nnode, 1e18):
                best[nnode] = ncost
                came[nnode] = node
                heapq.heappush(openq, (ncost + manhattan(ni, nj, gx, gy), ncost, nnode))
        # 换层（ROUTE_NO_VIA=1 时禁止换层：A/B/D 三块板就是这么单层布通的，成品 0 error）
        if NO_VIA:
            continue
        nl = 1 - layer
        # 起/终点格上不许换层：SMD 焊盘只在顶层，若出脚第一格就扎到下层，
        # 顶层那一小截会退化成零长而被丢掉，焊盘就变成孤岛（L 的 J1.A1B12 实测）
        if (i, j) == (sx, sy) or (i, j) == (gx, gy):
            continue
        cellv = i * g.ny + j
        # 换层的过孔是 44 mil 的实铜盘：不能只看目标层那一格，两个层、整个盘面都要干净
        # （之前只判一格，GND 先布完，VBAT 的过孔就压在 GND 走线上，DRC 报 0.0 mil）
        if not via_ok(g, i, j, net):
            continue
        if not (g.blocked[nl][cellv] and g.net_at[nl].get((i, j)) != net):
            ncost = cost + VIA_COST
            nnode = (i, j, nl, 4)
            if ncost < best.get(nnode, 1e18):
                best[nnode] = ncost
                came[nnode] = node
                heapq.heappush(openq, (ncost + manhattan(i, j, gx, gy), ncost, nnode))
    return None


def cell_free(g: 'Grid', i: int, j: int, layer: int, net: str, width: float) -> bool:
    """中心格 + 半个线宽范围内的格子都必须干净。

    只判中心格会让 20 mil 的电源线中心贴到焊盘净空框上，铜边实际压进焊盘
    （L/M 实测 VBAT 只剩 2.9 mil，DRC 报 D001）。半径按 width/2 折算成格数。
    """
    r = int(math.ceil((width / 2) / GRID))
    for di in range(-r, r + 1):
        for dj in range(-r, r + 1):
            ni, nj = i + di, j + dj
            if not g.inside(ni, nj):
                return False
            if g.blocked[layer][ni * g.ny + nj] and g.net_at[layer].get((ni, nj)) != net:
                return False
    return True


def via_ok(g: 'Grid', i: int, j: int, net: str) -> bool:
    r = int(math.ceil((VIA_DIA / 2 + CLEAR) / GRID))
    for layer in (0, 1):
        for di in range(-r, r + 1):
            for dj in range(-r, r + 1):
                if di * di + dj * dj > r * r:
                    continue
                ni, nj = i + di, j + dj
                if not g.inside(ni, nj):
                    return False
                if g.blocked[layer][ni * g.ny + nj] and g.net_at[layer].get((ni, nj)) != net:
                    return False
    return True


def dir_idx(di: int, dj: int) -> int:
    return {(1, 0): 0, (-1, 0): 1, (0, 1): 2, (0, -1): 3}[(di, dj)]


def manhattan(i: int, j: int, gi: int, gj: int) -> float:
    return abs(i - gi) + abs(j - gj)


def compress(path: list[tuple[int, int, int]], g: Grid) -> list[list]:
    """把栅格路径压成 (x, y, layer) 折点，跨层处断开成两段。"""
    out: list[list] = []
    seg: list = []
    last_layer = None
    for node in path:
        i, j, layer = node[0], node[1], node[2]
        pt = [g.cx(i), g.cy(j), layer]
        if layer != last_layer:
            if len(seg) >= 2:
                out.append(seg)
            seg = [pt]
            last_layer = layer
        else:
            if seg and pt[0] == seg[-1][0] and pt[1] == seg[-1][1]:
                continue
            seg.append(pt)
    if len(seg) >= 2:
        out.append(seg)
    # 去掉共线中间点
    cleaned = []
    for seg in out:
        pts = [seg[0]]
        for k in range(1, len(seg) - 1):
            a, b, c = pts[-1], seg[k], seg[k + 1]
            if abs(a[0] - b[0]) < 1e-6 and abs(b[0] - c[0]) < 1e-6:
                continue
            if abs(a[1] - b[1]) < 1e-6 and abs(b[1] - c[1]) < 1e-6:
                continue
            pts.append(b)
        pts.append(seg[-1])
        cleaned.append(pts)
    return cleaned


def mst_edges(pads: list[dict]) -> list[tuple[int, int]]:
    n = len(pads)
    if n < 2:
        return []
    in_tree = [0]
    rest = list(range(1, n))
    edges = []
    while rest:
        best = None
        for a in in_tree:
            for b in rest:
                d = abs(pads[a]["x"] - pads[b]["x"]) + abs(pads[a]["y"] - pads[b]["y"])
                if best is None or d < best[0]:
                    best = (d, a, b)
        _, a, b = best
        edges.append((a, b))
        in_tree.append(b)
        rest.remove(b)
    return edges


def route(pads: list[dict], board: dict, existing_vias: list[dict] | None = None) -> tuple[list[dict], list[dict], list[str]]:
    g = Grid(float(board["width"]), float(board["height"]))
    by_net: dict[str, list[dict]] = {}
    for p in pads:
        if not p["net"]:          # 空网络焊盘（U2 EPAD 之类）不参与布线
            continue
        by_net.setdefault(p["net"], []).append(p)
    # 板上已有的缝合过孔是实铜：当成障碍挡掉，否则新走线会从孔上穿过
    for v in existing_vias or []:
        if not v.get("net"):
            continue
        for layer in (0, 1):
            g.block_rect(v["x"] - v["width"] / 2 - CLEAR, v["y"] - v["width"] / 2 - CLEAR,
                         v["x"] + v["width"] / 2 + CLEAR, v["y"] + v["width"] / 2 + CLEAR, layer, v["net"])
    # 焊盘占位：通孔焊盘两层都挡；SMD 焊盘只挡自己那一层（layerId 1=顶 2=底）。
    # 以前一律按两层挡，布线会在底层去连顶层的 SMD 焊盘 —— DRC 的 D004 就是这么来的。
    for p in pads:
        x0, y0, x1, y1 = pad_rect(p)
        # 空网络焊盘（USB-C 的 B12/A12 之类没有网络的脚）也是实铜：照样挡，
        # 只是不把它当布线目标。以前跳过它们，VBUS 直接从焊盘上压过去（D001 0.0 mil）。
        for layer in pad_layers(p):
            g.block_rect(x0 - CLEAR, y0 - CLEAR, x1 + CLEAR, y1 + CLEAR, layer, p["net"] or None)

    # GND 是铺铜网络、焊盘最多，先布会把整板切成碎片；ROUTE_GND_LAST=1 改成最后布
    # 布序：默认「电源 → 信号（→ GND 最后）」；ROUTE_GND_LAST=1 把 GND 放到最后；
    # ROUTE_PWR_LAST=1 进一步让信号先占窄通道、电源后走（L/M 这种 SMD 单面密集板需要）
    gnd_last = os.environ.get("ROUTE_GND_LAST", "") == "1"
    pwr_last = os.environ.get("ROUTE_PWR_LAST", "") == "1"
    def rank(n):
        if n == "GND":
            return 3 if (gnd_last or pwr_last) else (0 if n in PWR else 1)
        if pwr_last:
            return 1 if n in PWR else 0
        return 0 if n in PWR else 1
    order = sorted(by_net, key=lambda n: (rank(n), -len(by_net[n])))
    tracks: list[dict] = []
    vias: list[dict] = []
    fail: list[str] = []
    for net in order:
        group = by_net[net]
        if len(group) < 2:
            continue
        width = WIDTH_PWR if net in PWR else WIDTH_SIG
        for a, b in mst_edges(group):
            pa, pb = group[a], group[b]
            sa = g.to_cell(pa["x"], pa["y"])
            sb = g.to_cell(pb["x"], pb["y"])
            sl = pad_layers(pa)[0]
            gl = pad_layers(pb)[0] if len(pad_layers(pb)) == 1 else None
            path = astar(g, sa, sb, net, width, goal_layer=gl, start_layer=sl)
            if not path:
                fail.append(f"{net}: {pa['num']}({pa['x']:.0f},{pa['y']:.0f}) -> {pb['num']}({pb['x']:.0f},{pb['y']:.0f})")
                continue
            # 端点补到焊盘中心
            path[0] = (sa[0], sa[1], path[0][2])
            segs = compress(path, g)
            for seg in segs:
                layer_id = int(seg[0][2]) + 1
                pts = [[round(p[0], 2), round(p[1], 2)] for p in seg]
                tracks.append({"net": net, "layer": layer_id, "width": width, "points": pts})
                for k in range(len(pts) - 1):
                    g.block_seg(pts[k], pts[k + 1], width, layer_id - 1, net)
            # 跨层的折点放 via
            for k in range(1, len(path) - 1):
                if path[k][2] != path[k - 1][2]:
                    vx, vy = round(g.cx(path[k][0]), 2), round(g.cy(path[k][1]), 2)
                    vias.append({"net": net, "at": [vx, vy], "diameter": VIA_DIA, "drill": VIA_DRILL})
                    for layer in (0, 1):
                        g.block_rect(vx - VIA_DIA / 2 - CLEAR, vy - VIA_DIA / 2 - CLEAR,
                                     vx + VIA_DIA / 2 + CLEAR, vy + VIA_DIA / 2 + CLEAR, layer, net)
    return tracks, vias, fail


def main() -> int:
    dump = Path(sys.argv[1] if len(sys.argv) > 1 else r"C:/Users/ASUS/AppData/Local/Temp/pads_dump.json")
    outdir = Path(sys.argv[2] if len(sys.argv) > 2 else ".")
    v, pads = load(dump)
    board = {"width": 2150, "height": 1250}
    # pads dump 里带板框时用它（L/M 这种 5500 mil 长板以前会被硬编码尺寸切掉）
    bd = v.get("board") or {}
    if bd.get("x2") and bd.get("y2"):
        board = {"width": float(bd["x2"]), "height": float(bd["y2"])}
    outdir.mkdir(parents=True, exist_ok=True)
    tracks, vias, fail = route(pads, board, v.get("viaList"))
    (outdir / "tracks.json").write_text(json.dumps({"tracks": tracks, "vias": vias}, ensure_ascii=False, indent=1),
                                        encoding="utf-8")
    js = ["// 自动生成：tools/pcb_route.py", "const created = {lines: 0, vias: 0};"]
    for t in tracks:
        pts = t["points"]
        layer = t["layer"]
        w = t["width"]
        for k in range(len(pts) - 1):
            x1, y1 = pts[k]
            x2, y2 = pts[k + 1]
            js.append(f"await eda.pcb_PrimitiveLine.create({json.dumps(t['net'])}, {layer}, {x1}, {y1}, {x2}, {y2}, {w}); created.lines++;")
    for vv in vias:
        x, y = vv["at"]
        js.append(f"await eda.pcb_PrimitiveVia.create({json.dumps(vv['net'])}, {x}, {y}, {vv['drill']}, {vv['diameter']}); created.vias++;")
    js.append("await eda.pcb_Document.save();")
    js.append("return created;")
    (outdir / "route.js").write_text("\n".join(js), encoding="utf-8")
    print(json.dumps({"tracks": len(tracks), "vias": len(vias), "failed": fail}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
