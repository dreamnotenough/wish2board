#!/usr/bin/env python3
"""把内层平面上的走线改到外层：删内层段，用双层 A* 补一条外层路径。

输入：客户端 dump（pads / lines / vias，含图元 id 与层）
输出：patch.js（交给 eda.js run --save 执行）
策略：内层段按端点串成链（共享端点即同一条链），每条链用外层 A* 重连两端；
     同网既有铜箔视为可连接，不算障碍。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pcb_route as R  # noqa: E402

CLEAR = 6.0
WIDTH = 10.0


def _route(g, js: list[str], net: str, a, b) -> None:
    """在两层网格上找路；端点用焊盘精确坐标，压缩后丢掉碎段。"""
    start = g.to_cell(a[0], a[1])
    goal = g.to_cell(b[0], b[1])
    path = R.astar(g, start, goal, net, WIDTH)
    if not path:
        js.append(f'out.failed.push({json.dumps(net + " " + str(a) + "->" + str(b))});')
        return

    pts = [(round(g.cx(i), 2), round(g.cy(j), 2), int(lay)) for i, j, lay in path]
    pts[0] = (float(a[0]), float(a[1]), pts[0][2])
    pts[-1] = (float(b[0]), float(b[1]), pts[-1][2])

    # 去重：同层且几乎同点
    dedup = [pts[0]]
    for q in pts[1:]:
        prev = dedup[-1]
        if q[2] == prev[2] and abs(q[0] - prev[0]) < 2 and abs(q[1] - prev[1]) < 2:
            continue
        dedup.append(q)

    # 合并共线点
    merged = [dedup[0]]
    for q in dedup[1:]:
        if len(merged) >= 2:
            r2, r1 = merged[-2], merged[-1]
            if r2[2] == r1[2] == q[2]:
                cross = (r1[0] - r2[0]) * (q[1] - r1[1]) - (r1[1] - r2[1]) * (q[0] - r1[0])
                if abs(cross) < 0.5:
                    merged[-1] = q
                    continue
        merged.append(q)

    # 丢掉 < 5 mil 的碎段（DRC 会把它们当独立铜，且易踩板边判定）
    keep = [merged[0]]
    for q in merged[1:]:
        prev = keep[-1]
        if q[2] == prev[2] and abs(q[0] - prev[0]) + abs(q[1] - prev[1]) < 5:
            continue
        keep.append(q)

    for k in range(len(keep) - 1):
        p1, p2 = keep[k], keep[k + 1]
        if p1[2] != p2[2]:
            vx, vy = round(p1[0], 2), round(p1[1], 2)
            js.append(f'await eda.pcb_PrimitiveVia.create({json.dumps(net)}, {vx}, {vy}, {R.VIA_DRILL}, {R.VIA_DIA}); out.vias++;')
            continue
        lay = p1[2] + 1
        js.append(f'await eda.pcb_PrimitiveLine.create({json.dumps(net)}, {lay}, {p1[0]}, {p1[1]}, {p2[0]}, {p2[1]}, {WIDTH}); out.lines++;')
        g.block_seg((p1[0], p1[1]), (p2[0], p2[1]), WIDTH, p1[2], net)
    # 跨层点补过孔（连续两个 jump 只补一次）
    for k in range(1, len(keep) - 1):
        if keep[k][2] != keep[k - 1][2] and keep[k][2] != keep[k + 1][2]:
            vx, vy = round(keep[k][0], 2), round(keep[k][1], 2)
            js.append(f'await eda.pcb_PrimitiveVia.create({json.dumps(net)}, {vx}, {vy}, {R.VIA_DRILL}, {R.VIA_DIA}); out.vias++;')


def main() -> int:
    dump_path = Path(sys.argv[1] if len(sys.argv) > 1 else "dump.json")
    out_js = Path(sys.argv[2] if len(sys.argv) > 2 else "patch.js")
    raw = dump_path.read_text(encoding="utf-8")
    v = json.loads(raw[raw.find("{"):])["value"]
    pads, lines, vias = v["pads"], v["lines"], v["vias"]
    board = v.get("board") or {"width": 2150, "height": 1250}

    inner = [l for l in lines if int(l["layer"]) >= 15]
    outer = [l for l in lines if int(l["layer"]) < 15]
    if not inner:
        print("no inner lines; nothing to patch")
        return 0

    # 端点串链：共享坐标为同一条链
    key = lambda p: (round(p[0] / 5) * 5, round(p[1] / 5) * 5)
    ends: dict[tuple, list[dict]] = {}
    for l in inner:
        for p in ((l["x1"], l["y1"]), (l["x2"], l["y2"])):
            ends.setdefault(key(p), []).append(l)
    chains, seen = [], set()
    for l in inner:
        if l["id"] in seen:
            continue
        chain_pts, frontier = [], [l]
        net = l["net"]
        while frontier:
            cur = frontier.pop()
            if cur["id"] in seen:
                continue
            seen.add(cur["id"])
            for p in ((cur["x1"], cur["y1"]), (cur["x2"], cur["y2"])):
                if key(p) not in chain_pts:
                    chain_pts.append(key(p))
            for p in ((cur["x1"], cur["y1"]), (cur["x2"], cur["y2"])):
                for nxt in ends.get(key(p), []):
                    if nxt["id"] not in seen and nxt["net"] == net:
                        frontier.append(nxt)
        chains.append({"net": net, "pts": chain_pts})

    g = R.Grid(float(board["width"]), float(board["height"]))
    # 板边禁区（否则 A* 会贴边跑线，DRC 报 track crosses the board outline）
    W, H = float(board["width"]), float(board["height"])
    for layer in (0, 1):
        g.block_rect(-1e4, -1e4, R.EDGE, H + 1e4, layer, "__edge__")
        g.block_rect(W - R.EDGE, -1e4, W + 1e4, H + 1e4, layer, "__edge__")
        g.block_rect(-1e4, -1e4, W + 1e4, R.EDGE, layer, "__edge__")
        g.block_rect(-1e4, H - R.EDGE, W + 1e4, H + 1e4, layer, "__edge__")
    # 焊盘全层阻挡（异网）
    for p in pads:
        if not p["net"]:
            continue
        try:
            x0, y0, x1, y1 = R.pad_rect(p)
        except Exception:
            x0, y0, x1, y1 = p["x"] - 22, p["y"] - 22, p["x"] + 22, p["y"] + 22
        for layer in (0, 1):
            g.block_rect(x0 - CLEAR, y0 - CLEAR, x1 + CLEAR, y1 + CLEAR, layer, p["net"])
    # 外层既有走线：异网阻挡，同网可连
    for l in outer:
        lay = int(l["layer"]) - 1
        if lay not in (0, 1):
            continue
        g.block_seg((l["x1"], l["y1"]), (l["x2"], l["y2"]), float(l["w"]), lay, l["net"])
    for vv in vias:
        for layer in (0, 1):
            vd = float(vv.get("d") or 24)
            g.block_rect(vv["x"] - vd / 2 - CLEAR, vv["y"] - vd / 2 - CLEAR,
                         vv["x"] + vd / 2 + CLEAR, vv["y"] + vd / 2 + CLEAR, layer, vv["net"])

    js = ["// 自动生成：tools/patch_inner.py —— 删内层段 + 外层补线",
          "const out = {deleted: 0, lines: 0, vias: 0, failed: []};"]
    for l in inner:
        js.append(f'await eda.pcb_PrimitiveLine.delete({json.dumps(l["id"])}); out.deleted++;')

    for ch in chains:
        net, pts = ch["net"], ch["pts"]
        pseudo = [{"num": str(i), "net": net, "x": p[0], "y": p[1]} for i, p in enumerate(pts)]
        pairs = R.mst_edges(pseudo)
        for ia, ib in pairs:
            a, b = pts[ia], pts[ib]
            _route(g, js, net, a, b)
        continue
    for ch in []:
        net, pts = ch["net"], ch["pts"]
        a, b = pts[0], pts[-1]
        start = g.to_cell(a[0], a[1])
        goal = g.to_cell(b[0], b[1])
        path = R.astar(g, start, goal, net, WIDTH)
        if not path:
            js.append(f'out.failed.push({json.dumps(net + " " + str(a) + "->" + str(b))});')
            continue
        path[0] = (start[0], start[1], path[0][2])
        for seg in R.compress(path, g):
            lay = int(seg[0][2]) + 1
            q = [[round(p[0], 2), round(p[1], 2)] for p in seg]
            for k in range(len(q) - 1):
                x1, y1 = q[k]
                x2, y2 = q[k + 1]
                js.append(f'await eda.pcb_PrimitiveLine.create({json.dumps(net)}, {lay}, {x1}, {y1}, {x2}, {y2}, {WIDTH}); out.lines++;')
                g.block_seg((x1, y1), (x2, y2), WIDTH, lay - 1, net)
        for k in range(1, len(path) - 1):
            if path[k][2] != path[k - 1][2]:
                vx, vy = round(g.cx(path[k][0]), 2), round(g.cy(path[k][1]), 2)
                js.append(f'await eda.pcb_PrimitiveVia.create({json.dumps(net)}, {vx}, {vy}, {R.VIA_DRILL}, {R.VIA_DIA}); out.vias++;')
    js.append("await eda.pcb_Document.save();")
    js.append("return out;")
    out_js.write_text("\n".join(js), encoding="utf-8")
    print(json.dumps({"inner": len(inner), "chains": [{"net": c["net"], "a": c["pts"][0], "b": c["pts"][-1]} for c in chains]},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
