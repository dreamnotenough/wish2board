#!/usr/bin/env python3
"""把一个功能块内的器件重排成紧凑阵型：每脚短线，末端落电源符号或网络标签。

用法：
  python tools/sch_compact.py --design cases/L/design.json --block 1 [--pitch-x 240] [--pitch-y 140] [--apply]

规则：
- 引脚局部偏移 = pins.js 绝对坐标 − design.sch.place 原点（器件未动时即真值）；
- 重排后按偏移重算 tip，每脚向外 --stub mil 画短线；
- GND → 向下电源符号；VBUS/VBAT/… → 向上电源符号；信号 → 网络标签；
- 空网络与 NC 脚不画线；
- 短线自由端若落在其它引脚 tip 上，逐步下移该器件避让（构建器按"两点接触"判错）。
"""
from __future__ import annotations
import argparse, json, subprocess, sys
from pathlib import Path

POWER = {"GND", "VBUS", "VBAT"}
DIRV = {"left": (-1, 0), "right": (1, 0), "up": (0, 1), "down": (0, -1)}
PINS_JS = Path("D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts/pins.js")


def pins_of(out_dir: Path) -> dict:
    r = subprocess.run(["node", str(PINS_JS), "--dir", str(out_dir), "--json"],
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        sys.exit(f"pins.js failed: {r.stderr[:400]}")
    out = {}
    for p in json.loads(r.stdout):
        out.setdefault(p["ref"], []).append(p)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--design", required=True)
    ap.add_argument("--block", type=int, required=True)
    ap.add_argument("--pitch-x", type=float, default=240)
    ap.add_argument("--pitch-y", type=float, default=140)
    ap.add_argument("--stub", type=float, default=35)
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--stagger", type=float, default=12)
    ap.add_argument("--origin", help="X,Y 强制该块左上角（不给则沿用原左上角）")
    ap.add_argument("--all", action="store_true", help="整页重排：清空走线与符号，所有块按 2x2 网格重放")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()

    dp = Path(a.design)
    des = json.loads(dp.read_text(encoding="utf-8"))
    pins = pins_of(dp.parent / "out")
    place = {k: [float(v[0]), float(v[1]), float(v[2]) if len(v) > 2 else 0]
             for k, v in des["sch"]["place"].items()}
    old = {r: (place[r][0], place[r][1]) for r in place}
    local = {}
    for r, ps in pins.items():
        if r not in place:
            continue
        ox, oy, rot = place[r]
        if rot:
            sys.exit(f"{r} has rotation {rot}; 只处理 0° 器件")
        local[r] = [(p["pin"], p["net"], round(p["x"] - ox), round(p["y"] - oy), p["dir"]) for p in ps]

    blk = des["blocks"][a.block]
    refs = blk["parts"]
    if a.all:
        des["sch"]["wires"] = []
        des["sch"]["flags"] = []
    xs = sorted({place[r][0] for r in refs})
    x0, y0 = min(xs), min(place[r][1] for r in refs)
    if a.origin:
        x0, y0 = [float(v) for v in a.origin.split(",")]
    order = sorted(refs, key=lambda r: (place[r][1], place[r][0]))
    for i, r in enumerate(order):
        place[r] = [x0 + 34 + (i % a.cols) * a.pitch_x, y0 + 52 + (i // a.cols) * a.pitch_y, 0]

    def tips_now():
        t = {}
        for r, ps in local.items():
            ox, oy, _ = place[r]
            for pin, net, dx, dy, d in ps:
                t[(round(ox + dx, 2), round(oy + dy, 2))] = r
        return t

    def clash_of(r, t):
        ox, oy, _ = place[r]
        for pin, net, dx, dy, d in local[r]:
            if not net or net.startswith("NC"):
                continue
            vx, vy = DIRV[d]
            e = (round(ox + dx + vx * a.stub, 2), round(oy + dy + vy * a.stub, 2))
            if t.get(e, r) != r:
                return e
        return None

    for _ in range(60):
        t = tips_now()
        bad = [r for r in refs if clash_of(r, t)]
        if not bad:
            break
        for r in bad:
            place[r][1] += 20
    else:
        sys.exit("still clashing after 60 shifts")

    def touches_old(w):
        return any((round(px), round(py)) in old_tips for px, py in w["points"])

    old_tips = set()
    for r in refs:
        ox, oy = old[r]
        for pin, net, dx, dy, d in local[r]:
            old_tips.add((round(ox + dx), round(oy + dy)))

    # 3) 走线处理：端点落在旧 tip 上的线，若另一端是别的引脚 → 把这一端挪到新 tip；
    #    若另一端只是标签点 → 删掉，新位置补短线+标签/电源符号。
    all_tip_owner = {}
    for r, ps in local.items():
        ox, oy, _ = place[r]
        for pin, net, dx, dy, d in ps:
            all_tip_owner[(round(ox + dx, 2), round(oy + dy, 2))] = r
    moved = {r: old[r] for r in refs}

    def newtip(r, dx, dy):
        return [round(place[r][0] + dx, 3), round(place[r][1] + dy, 3)]

    pintip = {}
    for r in refs:
        for pin, net, dx, dy, d in local[r]:
            pintip[(round(old[r][0] + dx, 2), round(old[r][1] + dy, 2))] = (r, dx, dy, net, d)

    newtips = set()
    for r in refs:
        for pin, net, dx, dy, d in local[r]:
            newtips.add((round(place[r][0] + dx, 2), round(place[r][1] + dy, 2)))
    kept, retargeted, dropped = 0, 0, 0
    wires = []
    for w in des["sch"]["wires"]:
        pts = w["points"]
        hit = None
        for idx in (0, len(pts) - 1):
            key = (round(pts[idx][0], 2), round(pts[idx][1], 2))
            if key in pintip or key in newtips:
                hit = (idx, pintip.get(key)); break
        if not hit:
            wires.append(w); kept += 1; continue
        if hit[1] is None:
            dropped += 1; continue
        idx, (r, dx, dy, net, d) = hit
        other = (round(pts[1 - idx][0], 2), round(pts[1 - idx][1], 2))
        dropped += 1                                    # 一律弃线，后面按脚补短线
    des["sch"]["wires"] = wires

    # 4) 没有走线的引脚补短线 + 标签/电源符号
    flags = des["sch"].setdefault("flags", [])
    # 本块旧位置的电源符号先清掉（重排后原位不再有器件）
    bx1 = min(old[r][0] for r in refs) - 220; bx2 = max(old[r][0] for r in refs) + 220
    by1 = min(old[r][1] for r in refs) - 220; by2 = max(old[r][1] for r in refs) + 220
    def in_old(f):
        x, y = f.get("at", [0, 0])
        return bx1 <= x <= bx2 and by1 <= y <= by2
    flags[:] = [f for f in flags if not in_old(f)]
    covered = set()
    for w in des["sch"]["wires"]:
        for px, py in (w["points"][0], w["points"][-1]):
            covered.add((round(px, 2), round(py, 2)))
    added = 0
    for r in refs:
        side_idx = {}
        for pin, net, dx, dy, d in local[r]:
            if not net or net.startswith("NC"):
                continue
            tx, ty = newtip(r, dx, dy)
            if (round(tx, 2), round(ty, 2)) in covered:
                continue
            vx, vy = DIRV[d]
            side_idx[d] = side_idx.get(d, -1) + 1
            ln = a.stub + side_idx[d] * a.stagger
            ex, ey = tx + vx * ln, ty + vy * ln
            des["sch"]["wires"].append({"net": net, "points": [[tx, ty], [ex, ey]],
                                        "label": net not in POWER})
            if net in POWER:
                flags.append({"net": net, "at": [ex, ey],
                              "kind": "down" if net == "GND" else "up"})
            added += 1
    made = added

    # 两端都是真实引脚、且都在本块范围内的线，不再重复画网络名
    for w in des["sch"]["wires"]:
        p0, p1 = w["points"][0], w["points"][-1]
        k0 = (round(p0[0], 2), round(p0[1], 2)); k1 = (round(p1[0], 2), round(p1[1], 2))
        if k0 in all_tip_owner and k1 in all_tip_owner:
            w["label"] = False

    des["sch"]["place"] = place
    print(f"block {a.block} [{blk.get('title')}]: {len(refs)} parts, kept {kept}, retargeted {retargeted}, "
          f"dropped {dropped}, added {made} stubs")
    if a.apply:
        dp.write_text(json.dumps(des, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"wrote {dp}")


if __name__ == "__main__":
    main()
