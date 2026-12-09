# -*- coding: utf-8 -*-
"""v9：引脚间直接连线（每网络一条水平干线 + 竖直引线），只给跨簇电源/地留一个标签。
交叉允许（构建器只报「触碰」），因此同网络用唯一 channel y 即可避免共线。
"""
import json, sys, pathlib

# 两行布局：上排 y=1600，下排 y=800；通道带在 1000–1500（行间）与 300–700（行下）
ROWS = {
    1600: ["U2", "U3", "Q1", "J2"],
    800: ["J1", "R1", "R3", "C1", "C2", "R5", "R6", "C5", "C4", "R7", "R8", "D3"],
}
COL0, COL_STEP = 300, 420


def build(design, geo):
    parts = {p["ref"]: p for p in geo["parts"]}
    place, exits = {}, {}
    for y, refs in ROWS.items():
        for i, ref in enumerate(refs):
            if ref not in parts:
                continue
            place[ref] = [COL0 + i * COL_STEP, y, 0]
    for ref in parts:
        if ref in place:
            continue
        place[ref] = [COL0 + len(place) * 200, 2200, 0]

    for ref, (x, y, _a) in place.items():
        byside = {"L": [], "R": [], "T": [], "B": []}
        for q in parts[ref]["pins"]:
            net = q.get("net")
            if not net or net in ("NC", "DNC"):
                continue
            ax, ay = q["at"]
            side = ("R" if ax > 0 else "L") if abs(ax) >= abs(ay) else ("T" if ay > 0 else "B")
            byside[side].append({"net": net, "at": (x + ax, y + ay)})
        for side, qs in byside.items():
            qs.sort(key=lambda q: (q["at"][1], q["at"][0]))
            for i, q in enumerate(qs):
                px, py = q["at"]
                d = 30 + 20 * i
                if side in ("L", "R"):
                    sd = -1 if side == "L" else 1
                    q["exit"] = (px + sd * d, py)
                else:
                    sd = -1 if side == "B" else 1
                    q["exit"] = (px, py + sd * d)
                exits.setdefault(q["net"], []).append(q)

    wires, flags = [], []
    # 每条网络一条干线：channel y 从 1500 往下每网络间隔 40
    nets = [n for n in exits if n not in ("NC",)]
    # 电源类放最下面的带，信号放行间带
    power = [n for n in nets if n in ("GND", "VBUS", "VBAT", "3V3")]
    signal = [n for n in nets if n not in power]

    def seg(a, b, net):
        ax, ay = int(a[0]), int(a[1]); bx, by = int(b[0]), int(b[1])
        if (ax, ay) == (bx, by):
            return
        wires.append({"net": net, "points": [[ax, ay], [bx, by]]})

    def route(net_list, y_start, step):
        y = y_start
        for net in net_list:
            qs = exits[net]
            for q in qs:
                px, py = q["at"]; ex, ey = q["exit"]
                seg((px, py), (ex, ey), net)
                seg((ex, ey), (ex, y), net)
            xs = [q["exit"][0] for q in qs]
            seg((min(xs), y), (max(xs), y), net)
            flags.append({"net": net, "at": [max(xs), y], "kind": "up"})
            y -= step

    route(signal, 1450, 40)
    route(power, 650, 40)
    design["sch"] = {"place": place, "wires": wires, "flags": flags}
    return design


if __name__ == "__main__":
    d = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    g = json.loads(pathlib.Path(sys.argv[2]).read_text(encoding="utf-8"))
    g = g.get("value") or g
    out = build(d, g)
    pathlib.Path(sys.argv[3]).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print({"parts": len(out["sch"]["place"]), "wires": len(out["sch"]["wires"]), "flags": len(out["sch"]["flags"])})
