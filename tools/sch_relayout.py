#!/usr/bin/env python3
"""整页重排：清空走线与电源符号，按 2×2 网格重放所有功能块，每脚短线 + 标签/电源符号。

用法：python tools/sch_relayout.py --design cases/L/design.json [--apply]
"""
from __future__ import annotations
import argparse, json, os, subprocess, sys
from pathlib import Path

POWER = {"GND", "VBUS", "VBAT"}
DIRV = {"left": (-1, 0), "right": (1, 0), "up": (0, 1), "down": (0, -1)}
PINS_JS = Path("D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts/pins.js")
COLS, PITCH_X, PITCH_Y, STUB, STAGGER = 4, 210, 150, 40, 24


def pins_of(out: Path) -> dict:
    r = subprocess.run(["node", str(PINS_JS), "--dir", str(out), "--json"],
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        sys.exit(r.stderr[:400])
    out_map = {}
    for p in json.loads(r.stdout):
        out_map.setdefault(p["ref"], []).append(p)
    return out_map


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--design", required=True)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--origins", help="按 block 顺序给 x,y;x,y;…（不给则用内置 2×2 网格）")
    a = ap.parse_args()
    dp = Path(a.design)
    des = json.loads(dp.read_text(encoding="utf-8"))
    place = {k: [float(v[0]), float(v[1]), float(v[2]) if len(v) > 2 else 0]
             for k, v in des["sch"]["place"].items()}
    pins = pins_of(dp.parent / "out")
    part_pins = {x["id"]: x.get("pins", {}) for x in des["parts"] if x.get("id")}
    local = {}
    for r, ps in pins.items():
        if r not in place:
            continue
        ox, oy, rot = place[r]
        local[r] = [(p["pin"], part_pins.get(r, {}).get(p["pin"], p["net"]),
                     round(p["x"] - ox), round(p["y"] - oy), p["dir"]) for p in ps]
        if rot:
            sys.exit(f"{r} rotated {rot}; 只处理 0°")

    # 2×2 网格：01 左上、02 右上、03 左下、00 右下
    origins = {1: (150, 980), 2: (1120, 980), 3: (150, 400), 0: (1120, 400)}
    if a.origins:
        pairs = [[float(v) for v in s.split(",")] for s in a.origins.split(";") if s.strip()]
        origins = {i: (pairs[i][0], pairs[i][1]) for i in range(len(pairs))}
    order_all = {}
    for blk in des["blocks"]:
        refs = blk["parts"]
        order_all[refs[0]] = None
    # 初始摆放（可在冲突时整体加大行距重来）
    block_order = []
    for bi, blk in enumerate(des["blocks"]):
        refs = blk["parts"]
        ox0, oy0 = origins.get(bi, (150, 400 + bi * 300))
        order = sorted(refs, key=lambda r: (place[r][1], place[r][0]))
        block_order.append((bi, order, ox0, oy0))

    def place_all(pitch_y):
        # 密脚件（>=8 脚）占两列，避免扇出压到同排邻居
        for _bi, order, ox0, oy0 in block_order:
            col, row = 0, 0
            for r in order:
                wide = 2 if len(local.get(r, [])) >= 8 else 1
                if col + wide > COLS:
                    col, row = 0, row + 1
                place[r] = [ox0 + col * PITCH_X, oy0 + row * pitch_y, 0]
                col += wide

    def build():
        wires, flags, ends = [], [], {}
        tips = {}
        for _bi, order, _x, _y in block_order:
            for r in order:
                for pin, net, dx, dy, d in local[r]:
                    if not net or net.startswith("NC"):
                        continue
                    tips[(round(place[r][0] + dx, 2), round(place[r][1] + dy, 2))] = r
        bad = set()

        segs = []

        def _pt_seg(px, py, ax, ay, bx, by):
            vx, vy = bx - ax, by - ay
            wx, wy = px - ax, py - ay
            L2 = vx * vx + vy * vy
            t = 0.0 if L2 == 0 else max(0.0, min(1.0, (wx * vx + wy * vy) / L2))
            dx, dy = ax + t * vx - px, ay + t * vy - py
            return (dx * dx + dy * dy) ** 0.5

        def emit(r, net, pts, label):
            for a, b in zip(pts, pts[1:]):
                for sx1, sy1, sx2, sy2, snet, sref in segs:
                    if sref == r:
                        continue
                    if snet == net:
                        continue
                    if (_pt_seg(a[0], a[1], sx1, sy1, sx2, sy2) < 1.2 or
                            _pt_seg(b[0], b[1], sx1, sy1, sx2, sy2) < 1.2):
                        bad.add(r)
                        bad.add(sref)
            for a, b in zip(pts, pts[1:]):
                segs.append((a[0], a[1], b[0], b[1], net, r))
            wires.append({"net": net, "points": pts, "label": label, "_r": r})
            x2, y2 = pts[-1]
            if (round(x2, 2), round(y2, 2)) in ends and ends[(round(x2, 2), round(y2, 2))] != r:
                bad.add(r)
            ends[(round(x2, 2), round(y2, 2))] = r
            if net in POWER:
                flags.append({"net": net, "at": [x2, y2],
                              "kind": "down" if net == "GND" else "up"})

        for _bi, order, _x, _y in block_order:
            for r in order:
                sides = {}
                for pin, net, dx, dy, d in local[r]:
                    if net and not net.startswith("NC"):
                        sides.setdefault(d, []).append((pin, net, dx, dy, d))
                for d, gpins in sides.items():
                    gpins.sort(key=lambda g: g[3] if d in ("left", "right") else g[2])
                    n = len(gpins)
                    fan = n >= 4   # 4 脚以上整侧走扇出（电源脚也给旗标）
                    # 密脚（脚距 < 20 mil，如 16 脚 USB-C/排针）走"梳状"：三档长度交替，不做竖线段
                    span = abs(gpins[-1][3] - gpins[0][3]) if n > 1 else 0
                    pitch = span / (n - 1) if n > 1 else 0
                    comb = os.environ.get("SCH_COMB") == "1" and n >= 4 and pitch < 20
                    for i, (pin, net, dx, dy, d2) in enumerate(gpins):
                        tx, ty = round(place[r][0] + dx, 2), round(place[r][1] + dy, 2)
                        vx, vy = DIRV[d2]
                        if comb:
                            tier, grp = i % 3, i // 3
                            ln = 70 + tier * 50 + grp * 8
                            ex, ey = round(tx + vx * ln, 2), round(ty + vy * ln, 2)
                            emit(r, net, [[tx, ty], [ex, ey]], net not in POWER)
                        elif fan:
                            k, j = divmod(i, 4)          # 每 4 脚一组，逐组外推，避免长竖线互穿
                            gc = min(4, n - k * 4)
                            l1 = 60 + k * 40 + j * 4
                            spread = (j - (gc - 1) / 2) * 24
                            x1, y1 = round(tx + vx * l1, 2), round(ty + vy * l1, 2)
                            if d2 in ("left", "right"):
                                x2, y2 = x1, round(y1 + spread, 2)
                            else:
                                x2, y2 = round(x1 + spread, 2), y1
                            emit(r, net, [[tx, ty], [x1, y1], [x2, y2]], True)
                        else:
                            ln = STUB + i * STAGGER
                            ex, ey = round(tx + vx * ln, 2), round(ty + vy * ln, 2)
                            if tips.get((ex, ey), r) != r:
                                bad.add(r)
                            emit(r, net, [[tx, ty], [ex, ey]], net not in POWER)
        # 全量复核：端点落在别的网络线段上，或两条不同网络线段共线重叠
        def segwall(a, b):
            return (a[0], a[1], b[0], b[1])

        allsegs = []
        for w in wires:
            for a, b in zip(w["points"], w["points"][1:]):
                allsegs.append((a, b, w["net"], w["_r"]))
        dbg = []
        for i in range(len(allsegs)):
            a1, b1, n1, r1 = allsegs[i]
            for j in range(i + 1, len(allsegs)):
                a2, b2, n2, r2 = allsegs[j]
                if n1 == n2:
                    continue
                if (min(a1[0], b1[0]) - 2 <= max(a2[0], b2[0]) and
                        min(a2[0], b2[0]) - 2 <= max(a1[0], b1[0]) and
                        min(a1[1], b1[1]) - 2 <= max(a2[1], b2[1]) and
                        min(a2[1], b2[1]) - 2 <= max(a1[1], b1[1])):
                    if (_pt_seg(a1[0], a1[1], a2[0], a2[1], b2[0], b2[1]) < 1.5 or
                            _pt_seg(b1[0], b1[1], a2[0], a2[1], b2[0], b2[1]) < 1.5 or
                            _pt_seg(a2[0], a2[1], a1[0], a1[1], b1[0], b1[1]) < 1.5 or
                            _pt_seg(b2[0], b2[1], a1[0], a1[1], b1[0], b1[1]) < 1.5):
                        bad.add(r1)
                        bad.add(r2)
                        if len(dbg) < 6:
                            dbg.append((r1, n1, tuple(a1), tuple(b1), r2, n2, tuple(a2), tuple(b2)))
        if dbg and os.environ.get("SCHDBG"):
            for d in dbg:
                print("CLASH", d, flush=True)
        return wires, flags, bad

    ok = False
    for attempt in range(5):
        place_all(PITCH_Y + attempt * 40)
        for _ in range(60):
            wires, flags, bad = build()
            if not bad:
                ok = True
                break
            for r in bad:
                place[r][1] += 16
                place[r][0] += 10
        if ok:
            break
    if not ok:
        sys.exit(f"still clashing: {sorted(bad)[:5]}")
    for w in wires:
        w.pop("_r", None)
    des["sch"]["wires"] = wires
    des["sch"]["flags"] = flags
    des["sch"]["place"] = place
    des["sch"]["autoFrames"] = True
    des["sch"].pop("frames", None)
    print(f"{len(wires)} stubs, {len(flags)} flags, {len(des['blocks'])} blocks")
    if a.apply:
        dp.write_text(json.dumps(des, ensure_ascii=False, indent=1), encoding="utf-8")
        print("wrote", dp)


if __name__ == "__main__":
    main()
