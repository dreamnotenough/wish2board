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




POWER_NETS = set()  # 暂不画电源母线：先保证零碰撞；母线留到 v7 用「按侧选边的总线」


def _seg(a, b, net, wires):
    """追加一条正交线段（去重），返回终点。"""
    x1, y1 = int(round(a[0])), int(round(a[1]))
    x2, y2 = int(round(b[0])), int(round(b[1]))
    if (x1, y1) == (x2, y2):
        return [x2, y2]
    wires.append({"net": net, "points": [[x1, y1], [x2, y2]]})
    return [x2, y2]


def layout_v6(design, geo):
    """v6：同网络直连 + 每列电源母线 + 对齐的信号标签。"""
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

    cols = {}
    for ref in order:
        cols.setdefault(col_of[ref], []).append(ref)
    BAND = 340
    place = {}
    pins = {}          # ref -> list of {net, side, at, x, y}
    for ref in order:
        p = parts[ref]
        ci = col_of[ref]
        refs_in_col = cols[ci]
        n = len(refs_in_col)
        y = 320 + (n - 1 - refs_in_col.index(ref)) * BAND
        x = COL_X[ci] if ci < len(COL_X) else 1000 + (ci - len(COL_X) + 1) * 220
        place[ref] = [x, y, 0]
        plist = []
        for q in p["pins"]:
            net = q.get("net")
            if not net or net in ("NC", "DNC"):
                continue
            ax, ay = q["at"]
            side = ("R" if ax > 0 else "L") if abs(ax) >= abs(ay) else ("T" if ay > 0 else "B")
            plist.append({"net": net, "side": side, "at": (x + ax, y + ay)})
        pins[ref] = plist

    wires = []
    # 1) 同网络直连：两脚、跨列、高度接近 → 中间通道 Z 字
    by_net = {}
    for ref, plist in pins.items():
        for q in plist:
            by_net.setdefault(q["net"], []).append((ref, q))
    used = set()
    for net, items in by_net.items():
        if net in POWER_NETS or len(items) != 2:
            continue
        (r1, a), (r2, b) = items
        c1, c2 = col_of.get(r1, 0), col_of.get(r2, 0)
        if abs(c1 - c2) != 1 or abs(a["at"][1] - b["at"][1]) > 500:
            continue
        ax, ay = a["at"]; bx, by = b["at"]
        midx = (COL_X[c1] + COL_X[c2]) // 2
        p1 = _seg((ax, ay), (midx, ay), net, wires)
        p2 = _seg(p1, (midx, by), net, wires)
        _seg(p2, (bx, by), net, wires)
        used.add((r1, net)); used.add((r2, net))

    # 2) 每列电源母线：竖直一条，横 stub 接进来，母线上端一个标签
    for ci in sorted(cols):
        colx = COL_X[ci] if ci < len(COL_X) else 1000 + (ci - len(COL_X) + 1) * 220
        for ki, net in enumerate(sorted(POWER_NETS)):
            pts = [(ref, q) for ref in cols[ci] for q in pins[ref] if q["net"] == net and (ref, net) not in used]
            if not pts:
                continue
            busx = colx - 300 - 70 * ki
            ys = [q["at"][1] for _, q in pts]
            top, bot = max(ys) + 40, min(ys) - 40
            for ref, q in pts:
                px, py = q["at"]
                sd = -1 if px > busx else 1
                elbow = [px + sd * 30, py]
                _seg((px, py), elbow, net, wires)
                _seg(elbow, (busx, py), net, wires)
            _seg((busx, bot), (busx, top), net, wires)
            wires.append({"net": net, "points": [[busx, top], [busx + 60, top]]})
            design.setdefault("_flags_extra", []).append({"net": net, "at": [busx + 60, top], "kind": "up"})

    # 3) 其余信号脚：就近短 stub + 标签（不做长横线，避免互相穿越）
    for ref in order:
        for q in pins[ref]:
            net, side = q["net"], q["side"]
            if net in POWER_NETS or (ref, net) in used:
                continue
            px, py = q["at"]
            if side in ("L", "R"):
                sd = 1 if side == "R" else -1
                end = [int(px + sd * 50), int(py)]
            else:
                sd = 1 if side == "T" else -1
                end = [int(px), int(py + sd * 50)]
            _seg((px, py), end, net, wires)
            design.setdefault("_flags_extra", []).append({"net": net, "at": end, "kind": "up"})

    flags = design.pop("_flags_extra", [])
    design["sch"] = {"place": place, "wires": wires, "flags": flags}
    return design



# v7：按功能簇手工坐标（相对簇原点），像人画的原理图
CLUSTERS = {
    "usb":   {"origin": (320, 1120),  "refs": ["J1"]},
    "chg":   {"origin": (1020, 1220),  "refs": ["U2"]},
    "chg_l": {"origin": (750, 1400),  "refs": ["R1", "R3"]},
    "chg_r": {"origin": (1290, 1400),  "refs": ["C1", "C2"]},
    "bat":   {"origin": (1590, 1350),  "refs": ["J2"]},
    "tim":   {"origin": (2050, 1400),  "refs": ["U3"]},
    "tim_l": {"origin": (1790, 1560),  "refs": ["C3", "C4"]},
    "tim_r": {"origin": (2320, 1560),  "refs": ["R5", "R6", "C5"]},
    "drv":   {"origin": (2670, 1400),  "refs": ["Q1", "R7"]},
    "drv_r": {"origin": (2910, 1600),  "refs": ["R8", "D3"]},
    "misc":  {"origin": (1020, 870),  "refs": ["R2"]},
}
SLOT = {"R1": (0, 0), "R3": (0, -140), "C1": (0, 0), "C2": (0, -140),
        "R5": (0, 0), "R6": (0, -140), "C5": (0, -280),
        "R7": (0, -160), "R8": (0, 0), "D3": (0, 140),
        "C3": (0, 0), "C4": (0, -140), "R2": (0, 0)}




def _pt_key(pt):
    return (int(round(pt[0])), int(round(pt[1])))


def _on_seg(pt, a, b, eps=1):
    (x, y), (x1, y1), (x2, y2) = pt, a, b
    if min(x1, x2) - eps <= x <= max(x1, x2) + eps and min(y1, y2) - eps <= y <= max(y1, y2) + eps:
        cross = (x - x1) * (y2 - y1) - (y - y1) * (x2 - x1)
        if abs(cross) <= eps * max(abs(x2 - x1) + abs(y2 - y1), 1):
            return True
    return False


def _clash(wires, a, b):
    for w in wires:
        pts = w["points"]
        for i in range(len(pts) - 1):
            if _on_seg(a, pts[i], pts[i + 1]) or _on_seg(b, pts[i], pts[i + 1]):
                return True
    return False

def layout_v7(design, geo):
    parts = {p["ref"]: p for p in geo["parts"]}
    place = {}
    for name, c in CLUSTERS.items():
        ox, oy = c["origin"]
        refs = [r for r in c["refs"] if r in parts]
        for idx, ref in enumerate(refs):
            dx, dy = SLOT.get(ref, (0, -140 * idx))
            place[ref] = [ox + (dx if idx else 0), oy + (dy if idx else 0), 0]
    extra = {"C6": "tim_r", "C3": "tim_l"}
    for ref, cl in extra.items():
        if ref in parts and ref not in place:
            ox, oy = CLUSTERS[cl]["origin"]
            idx = len([1 for r in CLUSTERS[cl]["refs"] if r in place])
            place[ref] = [ox, oy - 140 * (idx + 1), 0]
    rest = [r for r in parts if r not in place]
    for i, ref in enumerate(rest):
        place[ref] = [400 + i * 260, 560, 0]

    pins = {}
    for ref, (x, y, _ang) in place.items():
        plist = []
        for q in parts[ref]["pins"]:
            net = q.get("net")
            if not net or net in ("NC", "DNC"):
                continue
            ax, ay = q["at"]
            side = ("R" if ax > 0 else "L") if abs(ax) >= abs(ay) else ("T" if ay > 0 else "B")
            plist.append({"net": net, "side": side, "at": (x + ax, y + ay)})
        pins[ref] = plist

    by_net = {}
    for ref, plist in pins.items():
        for q in plist:
            by_net.setdefault(q["net"], []).append((ref, q))

    wires, flags = [], []
    used = set()
    for net, items in (by_net.items() if False else []):
        if len(items) == 2:
            (r1, a), (r2, b) = items
            ax, ay = a["at"]; bx, by = b["at"]
            if abs(ay - by) <= 260 and abs(ax - bx) <= 420:
                if ax != bx:
                    ok = False
                    for d in (0, 30, -30, 60, -60, -90, 90):
                        midx = int((ax + bx) / 2) + d
                        if not _clash(wires, (ax, ay), (midx, ay)) and not _clash(wires, (midx, ay), (midx, by)) and not _clash(wires, (midx, by), (bx, by)):
                            _seg((ax, ay), (midx, ay), net, wires)
                            _seg((midx, ay), (midx, by), net, wires)
                            _seg((midx, by), (bx, by), net, wires)
                            ok = True
                            break
                    if not ok:
                        continue
                else:
                    _seg((ax, ay), (bx, by), net, wires)
                used.add((r1, net)); used.add((r2, net))
    # 同侧多脚：三折扇出（横 30 → 纵 20k → 横 20），末端唯一，避免共线
    lane = 0
    for ref, plist in pins.items():
        by_side = {}
        for q in plist:
            if (ref, q["net"]) in used:
                continue
            by_side.setdefault(q["side"], []).append(q)
        for side, qs in by_side.items():
            qs.sort(key=lambda q: (q["at"][1], q["at"][0]))
            for k, q in enumerate(qs):
                net = q["net"]; px, py = q["at"]; lane += 1
                if side in ("L", "R"):
                    sd = 1 if side == "R" else -1
                    p1 = [int(px + sd * 30), int(py)]
                    p2 = [int(px + sd * 30), int(py + (20 + 20 * k) * (1 if k % 2 == 0 else -1))]
                    p3 = [int(p2[0] + sd * 40), int(p2[1])]
                else:
                    sd = 1 if side == "T" else -1
                    p1 = [int(px), int(py + sd * 30)]
                    p2 = [int(px + (20 + 20 * k) * (1 if k % 2 == 0 else -1)), int(p1[1])]
                    p3 = [int(p2[0]), int(p2[1] + sd * 40)]
                _seg((px, py), p1, net, wires)
                _seg(p1, p2, net, wires)
                _seg(p2, p3, net, wires)
                flags.append({"net": net, "at": p3, "kind": "up"})
    design["sch"] = {"place": place, "wires": wires, "flags": flags}
    return design

if __name__ == "__main__":
    d = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    g = json.loads(pathlib.Path(sys.argv[2]).read_text(encoding="utf-8"))
    g = g.get("value") or g
    out = layout_v7(d, g)
    pathlib.Path(sys.argv[3]).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print({"parts": len(out["sch"]["place"]), "wires": len(out["sch"]["wires"]), "flags": len(out["sch"]["flags"])})
