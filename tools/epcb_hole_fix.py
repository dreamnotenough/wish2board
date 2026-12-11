#!/usr/bin/env python3
"""孔到孔间距分析/修复（**只用于分析，别直接 --apply**）。

⚠️ 2026-12-12 实测：L/M 的 VBAT 成对过孔（孔心相距 10 mil、孔边重叠 2 mil）是**桥接两个
VBAT 平面岛**的，删一个、合并成一个、放大成一个、平移 30 mil —— 四种改法都会把 VBAT 拆成
3 组（本地 DRC 的 D004）。真正的修法在布线期：同一网络的层切换过孔不要落在 24 mil 内。

默认只做分析；`--apply` 请只在确认该对过孔不是跨岛桥接时使用。


客户端 DRC 的 `Hole to Hole` 判定是孔边到孔边 ≥ 11.8 mil（1oz 铜、2 层规则集）。
`pour_fill.js` 的候选点过滤只能挡住**新**孔；历史遗留的缝合孔要在这里清。
本脚本按几何自己算，不依赖客户端返回的元素 id：

1. 收集所有「孔」：PAD 的 `hole`（`["SLOT", w, h]` 或圆孔）与 VIA 的 `holeDiameter`；
2. 对每个 VIA，找与其它孔边距 < --gap 的对象；
3. 只删「缝合孔」（`holeDiameter <= 12` 且 `viaDiameter <= 32`），保留信号过孔与焊盘；
4. 删完打印剩余孔到孔最小间距，交给 `drc.js` 复核连通性。

用法：python tools/epcb_hole_fix.py cases/E/out/pcb/PCB1.epcb2 [--gap 12.2] [--apply]
"""
from __future__ import annotations
import argparse, json, math, re
from pathlib import Path

VIA_RE = re.compile(r'^\{"type":"VIA","ticket":\d+,"id":"([^"]+)"\}\|\|(\{.*\})\|?\s*$')
PAD_RE = re.compile(r'^\{"type":"PAD","ticket":\d+,"id":"([^"]+)"\}\|\|(\{.*\})\|?\s*$')


def pad_hole_dims(b: dict) -> float:
    h = b.get("hole")
    if isinstance(h, list):
        if h and h[0] == "SLOT":
            return max(float(h[1] or 0), float(h[2] or 0))
        return float(h[1] or 0) if len(h) > 1 else 0.0
    if isinstance(h, dict):
        return float(h.get("d") or h.get("w") or 0)
    return 0.0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("epcb")
    ap.add_argument("--gap", type=float, default=12.2)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--delete", action="store_true", help="直接删（默认平移，删会断平面）")
    args = ap.parse_args()
    p = Path(args.epcb)
    lines = p.read_text(encoding="utf-8", errors="replace").splitlines(True)
    holes = []  # (kind, id, x, y, r)
    vias = []
    for line in lines:
        m = PAD_RE.match(line)
        if m:
            b = json.loads(m.group(2))
            d = pad_hole_dims(b)
            if d > 0:
                holes.append(("pad", m.group(1), float(b.get("centerX") or 0),
                              float(b.get("centerY") or 0), d / 2))
            continue
        m = VIA_RE.match(line)
        if m:
            b = json.loads(m.group(2))
            d = float(b.get("holeDiameter") or 0)
            x, y = float(b.get("centerX") or 0), float(b.get("centerY") or 0)
            r = d / 2
            holes.append(("via", m.group(1), x, y, r))
            vias.append({"id": m.group(1), "x": x, "y": y, "r": r, "d": d,
                         "dia": float(b.get("viaDiameter") or 0), "net": b.get("netName") or ""})
    # 最近孔到孔间距
    worst = (1e9, None)
    for i, h in enumerate(holes):
        for h2 in holes[i + 1:]:
            g = math.hypot(h[2] - h2[2], h[3] - h2[3]) - h[4] - h2[4]
            if g < worst[0]:
                worst = (g, (h[0] + ":" + h[1], h2[0] + ":" + h2[1]))
    print(f"{p.name}: {len(holes)} holes, min edge gap {worst[0]:.2f} mil ({worst[1]})")

    bad = set()
    for v in vias:
        if v["d"] > 12.5 or v["dia"] > 33:
            continue  # 只处理 12/32 这类缝合孔；更粗的是信号过孔，删了会断线
        for h in holes:
            if h[1] == v["id"]:
                continue
            g = math.hypot(v["x"] - h[2], v["y"] - h[3]) - v["r"] - h[4]
            if g < args.gap:
                # 冗余判断：附近（260 mil 内）还有别的 GND 缝合孔才敢删，否则会断平面
                mates = [o for o in vias if o["id"] != v["id"] and o["net"] == v["net"]
                         and math.hypot(o["x"] - v["x"], o["y"] - v["y"]) < 260]
                if mates:
                    bad.add(v["id"])
                break
    print(f"  stitch vias to fix: {len(bad)}")
    if not (args.apply and bad):
        return
    # 重叠孔不能删（断平面）也不能平移（撞线）：把每一对同网重叠孔「并成一个」——
    # 删两条 VIA 记录，在中点补一个同参数过孔。孔不再重叠，平面的连接点也还在。
    byid = {v["id"]: v for v in vias}
    consumed = set()
    groups = []
    for vid in list(bad):
        if vid in consumed:
            continue
        base = byid[vid]
        group = [base]
        for h in holes:
            if h[0] != "via" or h[1] == vid or h[1] in consumed:
                continue
            o = byid.get(h[1])
            if not o or o["net"] != base["net"]:
                continue
            g = math.hypot(base["x"] - o["x"], base["y"] - o["y"]) - base["r"] - o["r"]
            if g < args.gap:
                group.append(o)
                consumed.add(o["id"])
        if len(group) > 1:
            groups.append(group)
            consumed.add(vid)
    if not groups:
        print("  nothing to merge")
        return
    drop = {v["id"] for grp in groups for v in grp}
    kept = [l for l in lines if not (VIA_RE.match(l) and VIA_RE.match(l).group(1) in drop)]
    # 用第一条记录做模板，改坐标后补在末尾
    tmpl = None
    for line in lines:
        m = VIA_RE.match(line)
        if m and m.group(1) in drop:
            tmpl = (line, json.loads(m.group(2)))
            break
    if tmpl:
        line0, b0 = tmpl
        prefix = line0.split("||")[0]
        for grp in groups:
            mx = sum(v["x"] for v in grp) / len(grp)
            my = sum(v["y"] for v in grp) / len(grp)
            nb = dict(b0)
            nb["centerX"], nb["centerY"] = round(mx, 2), round(my, 2)
            kept.append(prefix + "||" + json.dumps(nb, separators=(",", ":")) + "|\n")
    p.write_text("".join(kept), encoding="utf-8")
    print(f"  applied, merged {len(groups)} groups ({len(drop)} vias -> {len(groups)})")


if __name__ == "__main__":
    main()
