# -*- coding: utf-8 -*-
"""按功能分列重排原理图：每个引脚拉一条正交折线到扇出的网络标签。
输入：design.json + build.js --geometry 的 JSON
输出：新的 design.json（只改 sch 段）
"""
import json, sys, math, pathlib

BLOCKS = [  # 列序：功能分组（按参考板习惯：电源入口在左，电池在右）
    ("usb-c-sink", ["J1"]),
    ("li-charger", ["U2", "R1", "R2", "R3", "C1", "C2"]),
    ("timer-555", ["U3", "R5", "R6", "C4", "C5", "C3"]),
    ("led-driver", ["Q1", "R7", "R8", "D3"]),
    ("battery", ["J2"]),
]

FAN = 40      # 同侧相邻标签的纵向间距
CH = 90       # 折线竖直通道距器件中心的水平距离
REACH = 170   # 标签距器件中心的水平距离
COL_X = [120, 640, 1160, 1680, 2160]


def build_geometry_fallback(design):
    """没有 --geometry 时，用已有 place + 已知符号近似；仅作兜底。"""
    return None


def layout(design, geo):
    parts = {p["ref"]: p for p in geo["parts"]}
    order = [ref for _, refs in BLOCKS for ref in refs if ref in parts]
    rest = [r for r in parts if r not in order]
    order += rest

    col_of = {}
    for ci, (_, refs) in enumerate(BLOCKS):
        for r in refs:
            if r in parts:
                col_of[r] = ci
    for r in rest:
        col_of.setdefault(r, len(BLOCKS) - 1)

    place, wires, flags = {}, [], []
    cols = {}
    for ref in order:
        cols.setdefault(col_of[ref], []).append(ref)
    BAND = 420
    def row_y(ci, i):
        n = len(cols[ci])
        return 300 + (n - 1 - i) * BAND
    col_idx = {}

    for ref in order:
        p = parts[ref]
        ci = col_of[ref]
        y = row_y(ci, cols[ci].index(ref))
        x = COL_X[ci] if ci < len(COL_X) else 1000 + (ci - len(COL_X) + 1) * 200
        place[ref] = [x, y, 0]
        col_idx[ref] = cols[ci].index(ref)
        bh = p["bbox"]["y2"] - p["bbox"]["y1"]

    # 每个引脚：pin -> 向外的通道 -> 标签（一律朝符号外侧走）
    for ref in order:
        p = parts[ref]
        x, y, ang = place[ref]
        byside = {"L": [], "R": [], "T": [], "B": []}
        for q in p["pins"]:
            if not q.get("net") or q["net"] in ("NC", "DNC"):
                continue
            ax, ay = q["at"]
            if abs(ax) >= abs(ay):
                byside["R" if ax > 0 else "L"].append(q)
            else:
                byside["T" if ay > 0 else "B"].append(q)
        for side, pins in byside.items():
            pins = sorted(pins, key=lambda q: (q["at"][1], q["at"][0]))
            n = len(pins)
            for i, q in enumerate(pins):
                ax, ay = q["at"]
                px, py = x + ax, y + ay
                off = (i - (n - 1) / 2) * FAN
                if side in ("L", "R"):
                    sd = -1 if side == "L" else 1
                    chx = px + sd * (30 + 10 * i)
                    tx = px + sd * (170 + 8 * i)
                    ty = int(round(py + off))
                    pts = [[px, py], [chx, py], [chx, ty], [tx, ty]]
                else:
                    sd = 1 if side == "T" else -1
                    chy = py + sd * (30 + 10 * i)
                    ty2 = py + sd * (170 + 8 * i)
                    tx2 = int(round(px + off))
                    pts = [[px, py], [px, chy], [tx2, chy], [tx2, ty2]]
                ded = []
                for q2 in pts:
                    q2 = [int(round(q2[0])), int(round(q2[1]))]
                    if not ded or q2 != ded[-1]:
                        ded.append(q2)
                if len(ded) < 2:
                    continue
                wires.append({"net": q["net"], "points": ded})
                flags.append({"net": q["net"], "at": ded[-1], "kind": "down"})
    design["sch"] = {"place": place, "wires": wires, "flags": flags}
    return design


if __name__ == "__main__":
    d = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    g = json.loads(pathlib.Path(sys.argv[2]).read_text(encoding="utf-8"))
    g = g.get("value") or g
    out = layout(d, g)
    pathlib.Path(sys.argv[3]).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print({"parts": len(out["sch"]["place"]), "wires": len(out["sch"]["wires"]), "flags": len(out["sch"]["flags"])})
