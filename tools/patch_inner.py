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
    start = g.to_cell(a[0], a[1])
    goal = g.to_cell(b[0], b[1])
    path = R.astar(g, start, goal, net, WIDTH)
    if not path:
        js.append(f'out.failed.push({json.dumps(net + " " + str(a) + "->" + str(b))});')
        return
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
        half = 22.0
        for layer in (0, 1):
            g.block_rect(p["x"] - half - CLEAR, p["y"] - half - CLEAR,
                         p["x"] + half + CLEAR, p["y"] + half + CLEAR, layer, p["net"])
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
