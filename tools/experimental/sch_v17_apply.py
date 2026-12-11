# -*- coding: utf-8 -*-
"""应用 v17「标签流」原理图到指定案例：两遍法取引脚坐标，同侧同网并干线，0 电源符号。

用法: python tools/experimental/sch_v17_apply.py <case> [<case> ...]
结果: 直接改写 cases/<case>/design.json 的 sch 段，并把备份写到 $TEMP/sch-v17/<case>.bak.json
"""
import json, os, re, subprocess, sys, pathlib, shutil
import time

ROOT = pathlib.Path(r"F:/嘉立创比赛/wish2board")
TMP = pathlib.Path(os.environ.get("TEMP", r"C:/Users/ASUS/AppData/Local/Temp")) / "sch-v17"
SKILL = r"D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3"
CLI = r"D:/lceda-pro/lceda-pro.exe"
ENV = {**os.environ, "LCEDA_PRO_CLI": CLI}
STUB = 30
STAIR = 20
COL_GAP = 220  # 同侧相邻标签分两列：偶数列 STUB、奇数列 STUB+COL_GAP，防压字
STAIR_BY_REF = {"U2": 30, "J1": 40}  # 个别器件左侧留白更大，阶梯可放长
MAX_STEP_BY_REF = {"J1": 520}  # J1 右侧扇出必须停在 U2 左边缘之前（D/K 板 U2 在 480）


def build(design_path, out_dir):
    return subprocess.run(
        ["node", f"{SKILL}/scripts/build.js", "--design", str(design_path),
         "--dir", str(out_dir), "--report", str(out_dir.parent / "build.json"), "--force"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=ENV)


def harvest(case, design):
    TMP.mkdir(parents=True, exist_ok=True)
    p1 = json.loads(json.dumps(design))
    p1["sch"]["wires"] = []
    p1["sch"]["flags"] = []
    dp = TMP / f"{case}-pass1.json"
    dp.write_text(json.dumps(p1, ensure_ascii=False, indent=1), encoding="utf-8")
    text = ""
    for attempt in range(4):
        proc = build(dp, TMP / f"{case}-p1out")
        text = (proc.stdout or "") + (proc.stderr or "")
        if "DOCUMENT_NOT_READY" in text or "\u5e93\u5217\u8868\u5c1a\u672a\u521d\u59cb\u5316" in text:
            print(f"  harvest cold-start retry {attempt + 1}")
            time.sleep(12)
            continue
        break
    pins = []
    for m in re.finditer(r'pin (\w+)\.(\S+) \(net "([^"]+)"\) at (\d+),(\d+)', text):
        net = m.group(3)
        if not net or net.upper() in ("NC", "N/A"):
            continue
        pins.append({"ref": m.group(1), "pin": m.group(2), "net": net,
                     "x": int(m.group(4)), "y": int(m.group(5))})
    return pins


def fanout(place, pins, per_pin=True):
    for p in pins:
        cx, cy, _ = place[p["ref"]]
        dx, dy = p["x"] - cx, p["y"] - cy
        p["side"] = "R" if dx > 6 else "L" if dx < -6 else ("T" if dy > 6 else "B")
    groups = {}
    for p in pins:
        groups.setdefault((p["ref"], p["side"], p["net"]), []).append(p)
    wires = []
    if per_pin:
        # 同一器件同一侧的引脚按 y 排序后做「阶梯桩」：第 i 个脚桩长 STUB + i*STEP，
        # 让标签的起点在 x 上错开，避免 10 mil 间距下同侧标签互相压字。
        by_side = {}
        for p in pins:
            by_side.setdefault((p["ref"], p["side"]), []).append(p)
        for key, ps in by_side.items():
            ps.sort(key=lambda q: q["y"])
            for i, p in enumerate(ps):
                side = p["side"]
                # 两列交错：邻近引脚一近一远，标签错开一列，避免长串阶梯把标签挤到同一点
                col = i % 2
                step = STUB + col * COL_GAP + (i // 2) * STAIR_BY_REF.get(p["ref"], STAIR)
                step = min(step, MAX_STEP_BY_REF.get(p["ref"], 10 ** 6))
                if side in ("L", "R"):
                    ex = p["x"] - step if side == "L" else p["x"] + step
                    wires.append({"net": p["net"], "points": [[p["x"], p["y"]], [ex, p["y"]]], "label": True})
                else:
                    ey = p["y"] + step if side == "T" else p["y"] - step
                    wires.append({"net": p["net"], "points": [[p["x"], p["y"]], [p["x"], ey]], "label": True})
        return wires
    trunk_i = {}
    for (ref, side, net), ps in groups.items():
        k = trunk_i.get((ref, side), 0)
        trunk_i[(ref, side)] = k + 1
        ps.sort(key=lambda q: (q["y"], q["x"]))
        if len(ps) == 1:
            p = ps[0]
            if side in ("L", "R"):
                ex = p["x"] - STUB if side == "L" else p["x"] + STUB
                wires.append({"net": net, "points": [[p["x"], p["y"]], [ex, p["y"]]], "label": True})
            else:
                ey = p["y"] + STUB if side == "T" else p["y"] - STUB
                wires.append({"net": net, "points": [[p["x"], p["y"]], [p["x"], ey]], "label": True})
            continue
        if side in ("L", "R"):
            tx = ps[0]["x"] - (STUB * 2 + k * STUB) if side == "L" else ps[0]["x"] + (STUB * 2 + k * STUB)
            for p in ps:
                wires.append({"net": net, "points": [[p["x"], p["y"]], [tx, p["y"]]], "label": False})
            ys = [p["y"] for p in ps]
            wires.append({"net": net, "points": [[tx, min(ys)], [tx, max(ys)]], "label": True})
        else:
            ty = ps[0]["y"] + (STUB * 2 + k * STUB) if side == "T" else ps[0]["y"] - (STUB * 2 + k * STUB)
            for p in ps:
                wires.append({"net": net, "points": [[p["x"], p["y"]], [p["x"], ty]], "label": False})
            xs = [p["x"] for p in ps]
            wires.append({"net": net, "points": [[min(xs), ty], [max(xs), ty]], "label": True})
    return wires


def fanout_connector(ref, pins, place):
    """连接器专用：先按左右侧分组，再按网络把同侧引脚汇到竖直干线，干线错开 30 mil。
    左侧（信号/电源）与右侧（壳脚）分开处理，避免一侧线横穿整个符号。"""
    cx, cy, _ = place[ref]
    for p in pins:
        p["side"] = "L" if p["x"] < cx else "R"
    wires = []
    for side in ("L", "R"):
        side_pins = [p for p in pins if p["side"] == side]
        if not side_pins:
            continue
        groups = {}
        for p in side_pins:
            groups.setdefault(p["net"], []).append(p)
        for k, (net, ps) in enumerate(sorted(groups.items())):
            ps.sort(key=lambda q: q["y"])
            base = ps[0]["x"]
            _pitch = float(__import__("os").environ.get("CONN_NET_PITCH", "60"))
            off = (25 + k * _pitch) if side == "L" else (18 + k * _pitch)
            x_trunk = base - off if side == "L" else base + off
            if len(ps) > 1:
                for p in ps:
                    wires.append({"net": net, "points": [[p["x"], p["y"]], [x_trunk, p["y"]]]})
                wires.append({"net": net, "points": [[x_trunk, ps[0]["y"]], [x_trunk, ps[-1]["y"]]]})
                mid = ps[len(ps) // 2]["y"]
            else:
                mid = ps[0]["y"]
                wires.append({"net": net, "points": [[ps[0]["x"], mid], [x_trunk, mid]]})
            x_lab = max(25, x_trunk - 80) if side == "L" else x_trunk + 30
            wires.append({"net": net, "points": [[x_trunk, mid], [x_lab, mid]], "label": True})
    return wires



# 连接器扇出 v3：每个网络独占一条标签行，短支线 + 竖向错位 + 长横线，避免标签压字与线交叉
def fanout_connector_v3(ref, pins, place, row_pitch=40, pad=160):
    cx, cy, _ = place[ref]
    for p in pins:
        p["side"] = "L" if p["x"] < cx else "R"
    wires = []
    for side in ("L", "R"):
        ps = [p for p in pins if p["side"] == side]
        if not ps:
            continue
        groups = {}
        for p in ps:
            groups.setdefault(p["net"], []).append(p)
        items = sorted(groups.items(), key=lambda kv: min(q["y"] for q in kv[1]))
        n = len(items)
        base_x = min(p["x"] for p in ps) if side == "L" else max(p["x"] for p in ps)
        # 标签行围绕连接器中心、按引脚顺序等距展开
        y_mid = sum(p["y"] for p in ps) / len(ps)
        rows = [y_mid + (k - (n - 1) / 2) * row_pitch for k in range(n)]
        for k, (net, g) in enumerate(items):
            g.sort(key=lambda q: q["y"])
            x_vert = (base_x - 40 - k * 8) if side == "L" else (base_x + 40 + k * 8)
            y_row = rows[k]
            pts = []
            for p in g:  # 每个同网引脚先短支线到自己的竖线
                pts.append([[p["x"], p["y"]], [x_vert, p["y"]]])
            if len(g) > 1:
                pts.append([[x_vert, g[0]["y"]], [x_vert, g[-1]["y"]]])
            # 竖线从本网最后引脚所在 y 走到标签行
            y_from = g[-1]["y"] if side == "L" else g[0]["y"]
            pts.append([[x_vert, y_from], [x_vert, y_row]])
            x_lab = max(25, x_vert - pad) if side == "L" else x_vert + pad
            pts.append({"net": net, "points": [[x_vert, y_row], [x_lab, y_row]], "label": True})
            for q in pts:
                q2 = dict(q) if isinstance(q, dict) else {"net": net, "points": q}
                pp = q2.get("points") or []
                if len(pp) == 2 and list(pp[0]) == list(pp[1]):
                    continue  # 零长度段（竖线端点重合）直接丢
                wires.append(q2)
    return wires


def fanout_connector_v4(ref, pins, place, pitch=45, pad=60):
    """连接器四向扇出：按最近边分类 L/R/T/B；每网一条干线，标签沿干线端点向外一格。
    适用于旋转过的多脚连接器（16P 旋转 90° 后引脚分上下两排，横向拉干线不会横穿邻近器件）。"""
    cx, cy, _ = place[ref]
    xs = [p["x"] for p in pins]; ys = [p["y"] for p in pins]
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    for p in pins:
        cand = [(abs(p["x"] - minx), "L"), (abs(p["x"] - maxx), "R"),
                (abs(p["y"] - miny), "T"), (abs(p["y"] - maxy), "B")]
        p["side"] = min(cand)[1]
    wires = []
    for side in ("L", "R", "T", "B"):
        ps = [p for p in pins if p["side"] == side]
        if not ps:
            continue
        groups = {}
        for p in ps:
            groups.setdefault(p["net"], []).append(p)
        items = sorted(groups.items(), key=lambda kv: min(q["x"] + q["y"] for q in kv[1]))
        for k, (net, g) in enumerate(items):
            g.sort(key=lambda q: (q["x"], q["y"]))
            if side in ("L", "R"):
                base = minx if side == "L" else maxx
                xt = base - (30 + k * 22) if side == "L" else base + (30 + k * 22)
                for q in g:
                    wires.append({"net": net, "points": [[q["x"], q["y"]], [xt, q["y"]]]})
                ys2 = sorted(q["y"] for q in g)
                if len(g) > 1:
                    wires.append({"net": net, "points": [[xt, ys2[0]], [xt, ys2[-1]]]})
                mid = ys2[len(ys2) // 2]
                xl = max(25, xt - pad) if side == "L" else xt + pad
                wires.append({"net": net, "points": [[xt, mid], [xl, mid]], "label": True})
            else:
                base = miny if side == "T" else maxy
                yt = base - (30 + k * 22) if side == "T" else base + (30 + k * 22)
                for q in g:
                    wires.append({"net": net, "points": [[q["x"], q["y"]], [q["x"], yt]]})
                xs2 = sorted(q["x"] for q in g)
                if len(g) > 1:
                    wires.append({"net": net, "points": [[xs2[0], yt], [xs2[-1], yt]]})
                xm = xs2[len(xs2) // 2]
                yl = yt - 40 if side == "T" else yt + 40
                wires.append({"net": net, "points": [[xm, yt], [xm, yl]], "label": True})
    return wires


def spread_clusters(place, factor=1.8):
    """按 x 方向把器件切成 3 个功能团，团内相对坐标保留、团间空隙放大。"""
    ids = sorted(place, key=lambda k: place[k][0])
    if len(ids) < 6:
        return place
    gaps = []
    for a, b in zip(ids, ids[1:]):
        gaps.append((place[b][0] - place[a][0], a, b))
    gaps.sort(reverse=True)
    cuts = {g[1] for g in gaps[:2]}
    groups, cur = [], []
    for i in ids:
        cur.append(i)
        if i in cuts:
            groups.append(cur); cur = []
    if cur:
        groups.append(cur)
    out = {}
    x_cursor = 100
    for g in groups:
        xs = min(place[i][0] for i in g)
        gx = max(place[i][0] for i in g)
        for i in g:
            out[i] = [x_cursor + (place[i][0] - xs), place[i][1], place[i][2]]
        x_cursor += (gx - xs) + int(140 * factor)
    return out

def fanout_connector_merge(ref, pins, place, group_gap=None, lab_pitch=None, stub=None, lab_off=None, all_pins=None):
    """连接器画法：同网合并成 1 根竖干 + 1 个标签（16 脚 8 网 -> 8 标签）。

    四个间距都可用环境变量覆盖（K/N 的 16 脚 Type-C 太挤，标签会压到脚名上）：
      CONN_GAP / CONN_PITCH / CONN_STUB / CONN_LOFF
    """
    group_gap = int(os.environ.get("CONN_GAP", "44")) if group_gap is None else group_gap
    lab_pitch = int(os.environ.get("CONN_PITCH", "64")) if lab_pitch is None else lab_pitch
    stub = int(os.environ.get("CONN_STUB", "40")) if stub is None else stub
    lab_off = int(os.environ.get("CONN_LOFF", "40")) if lab_off is None else lab_off
    cx = place[ref][0]
    L = [p for p in pins if p["x"] < cx]
    R = [p for p in pins if p["x"] >= cx]
    wires = []
    for side, ps in (("L", L), ("R", R)):
        if not ps:
            continue
        groups = {}
        for p in ps:
            groups.setdefault(p["net"], []).append(p)
        order = sorted(groups.items(), key=lambda kv: sum(p["y"] for p in kv[1]) / len(kv[1]))
        ys = [p["y"] for p in ps]
        center = (min(ys) + max(ys)) / 2
        n = len(order)
        for k, (net, g) in enumerate(order):
            if side == "L":
                tx = min(p["x"] for p in ps) - stub - k * group_gap
                lab_x = tx - lab_off
            else:
                tx = max(p["x"] for p in ps) + stub + k * group_gap
                lab_x = tx + lab_off
            y_lab = center + (k - (n - 1) / 2.0) * lab_pitch
            x_lo, x_hi = min(tx, lab_x) - 6, max(tx, lab_x) + 6
            for _ in range(8):
                clash = any(
                    q["ref"] != ref and x_lo <= q["x"] <= x_hi and abs(q["y"] - y_lab) < 26
                    for q in (all_pins or [])
                )
                if not clash:
                    break
                y_lab += lab_pitch
            y0 = min(min(p["y"] for p in g), y_lab)
            y1 = max(max(p["y"] for p in g), y_lab)
            def _add(pts, lab=False):
                clean = [pts[0]]
                for q in pts[1:]:
                    if (q[0], q[1]) != (clean[-1][0], clean[-1][1]):
                        clean.append(q)
                if len(clean) >= 2:
                    wires.append({"net": net, "points": clean, "label": lab})
            if y1 > y0:
                _add([[tx, y0], [tx, y1]])
            for p in g:
                if p["x"] != tx:
                    _add([[p["x"], p["y"]], [tx, p["y"]]])
            _add([[tx, y_lab], [lab_x, y_lab]], True)
    return wires


def main(cases):
    for case in cases:
        dp = ROOT / f"cases/{case}/design.json"
        design = json.loads(dp.read_text(encoding="utf-8"))
        TMP.mkdir(parents=True, exist_ok=True)
        shutil.copy2(dp, TMP / f"{case}.bak.json")
        pins = harvest(case, design)
        if not pins:
            print(f"[{case}] pass1 没取到引脚，跳过")
            continue
        per_pin = os.environ.get("SCH_PER_PIN", "1") != "0"
        if os.environ.get("SCH_SPREAD"):
            design["sch"]["place"] = spread_clusters(design["sch"]["place"], float(os.environ["SCH_SPREAD"]))
            print(f"[{case}] 团块放大 x{os.environ['SCH_SPREAD']}")
            if os.environ.get("SCH_CONN_GAP"):
                gap = int(os.environ["SCH_CONN_GAP"])
                pl = design["sch"]["place"]
                for k, v in pl.items():
                    if k.startswith("J") and k != "J1":
                        pl[k] = [v[0] + gap, v[1], v[2]]
                    elif k != "J1":
                        pl[k] = [v[0] + gap, v[1], v[2]]
                if "J1" in pl:
                    pl["J1"] = [40, pl["J1"][1], pl["J1"][2]]
                print(f"[{case}] 连接器左置、其余整体右移 {gap}")
        j1_pins = [p for p in pins if p["ref"] == "J1"]
        _pl = design["sch"]["place"]
        _j1 = _pl.get("J1")
        rot_j1 = _j1[2] if isinstance(_j1, list) and len(_j1) > 2 else 0
        merge = os.environ.get("CONN_MERGE") == "1"
        conn = {"J1"} if (not merge and os.environ.get("CONN_V4") and rot_j1 and len(j1_pins) >= 12) else set()
        rest = [p for p in pins if p["ref"] not in conn and not (merge and p["ref"].startswith("J"))]
        wires = fanout(design["sch"]["place"], rest, per_pin=per_pin)
        for ref in conn:
            ps = [p for p in pins if p["ref"] == ref]
            if ps:
                wires += (fanout_connector_v4(ref, ps, design["sch"]["place"]) if os.environ.get("CONN_V4") else (fanout_connector_v3(ref, ps, design["sch"]["place"], row_pitch=int(os.environ.get("CONN_ROW", "80")), pad=int(os.environ.get("CONN_PAD", "140"))) if os.environ.get("CONN_V3") else fanout_connector(ref, ps, design["sch"]["place"])))
        if merge:
            for ref in sorted({p["ref"] for p in pins if p["ref"].startswith("J")}):
                ps = [p for p in pins if p["ref"] == ref]
                wires += fanout_connector_merge(ref, ps, design["sch"]["place"], all_pins=pins)
        design["sch"]["wires"] = wires
        design["sch"]["flags"] = []
        dp.write_text(json.dumps(design, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"[{case}] pins={len(pins)} wires={len(wires)} labels={sum(1 for w in wires if w.get('label'))} flags=0")


if __name__ == "__main__":
    main(sys.argv[1:] or ["A"])
