#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按净空自适应加宽电源网络走线（离线改 .epcb2，不占用 EDA 客户端）。

为什么离线改：这批板的布线是「客户端脚本写出来的铜」，design.json 里没有 pcb.tracks，
`build.js --force` 会把它丢掉；所以线宽必须落在 .epcb2 上（和 tools/pour_fill.js 同一套路）。

净空模型（与本地/客户端 DRC 一致）：
    gap  = 本线铜边到「其它网络铜」的最近距离（按当前双方宽度）
    allow = 2*(gap - clear) + width      # 加宽后仍留 clear 间距
收敛方式：多轮「不动点」迭代——每轮按当前宽度算 allow，再向 min(target, allow) 靠拢；
因为两根相邻线都可能加宽、互相挤压，单轮贪心会过冲（实测会剩 3.8–3.9 mil 的 D001）。

用法：
  python tools/widen_traces.py --epcb cases/A/out/pcb/PCB1.epcb2 \\
      --pads-json <客户端 tools/dump_pads.js 的落盘> --target 20 --clear 5
  默认 dry-run 只报告；--apply 才写盘（先备份 <epcb>.bak-widen）。
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
from pathlib import Path

DEFAULT_POWER = "GND,VBUS,VBAT,OUT,VCC,VIN,3V3,5V,VBAT_SW,VOUT"


def _cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _seg_intersect(p1, p2, q1, q2):
    d1 = _cross(q1, q2, p1)
    d2 = _cross(q1, q2, p2)
    d3 = _cross(p1, p2, q1)
    d4 = _cross(p1, p2, q2)
    return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0))


def pt_seg_dist(p, a, b):
    ax, ay = a
    bx, by = b
    px, py = p
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    if L2 == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def seg_seg_dist(p1, p2, q1, q2):
    if _seg_intersect(p1, p2, q1, q2):
        return 0.0
    return min(pt_seg_dist(p1, q1, q2), pt_seg_dist(p2, q1, q2),
               pt_seg_dist(q1, p1, p2), pt_seg_dist(q2, p1, p2))


def seg_rect_dist(p1, p2, rect):
    x0, y0, x1, y1 = rect
    if x0 <= p1[0] <= x1 and y0 <= p1[1] <= y1:
        return 0.0
    if x0 <= p2[0] <= x1 and y0 <= p2[1] <= y1:
        return 0.0
    edges = [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]
    return min(seg_seg_dist(p1, p2, a, b) for a, b in edges)


def load_pads(path: Path):
    raw = path.read_text(encoding="utf-8")
    d = json.loads(raw[raw.find("{"):])
    v = d["value"] if "value" in d else d
    out = []
    for p in v["pads"]:
        w, h = float(p["pad"][1]), float(p["pad"][2])
        rot = float(p["pad"][3]) if len(p["pad"]) > 3 else 0.0
        if int(round(rot)) % 180 == 90:
            w, h = h, w
        out.append({"net": p.get("net") or "",
                    "rect": (p["x"] - w / 2, p["y"] - h / 2, p["x"] + w / 2, p["y"] + h / 2)})
    return out


def load_epcb(path: Path):
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    tracks, vias = [], []
    for idx, raw in enumerate(lines):
        m = re.match(r'\{"type":"LINE","ticket":\d+,"id":"([^"]+)"\}\|\|(\{.*\})\|\s*$', raw)
        if m:
            b = json.loads(m.group(2))
            tracks.append({"idx": idx, "id": m.group(1), "body": b, "net": b.get("netName", ""),
                           "layer": b.get("layerId"), "w": float(b["width"]),
                           "p1": (b["startX"], b["startY"]), "p2": (b["endX"], b["endY"])})
            continue
        m = re.match(r'\{"type":"VIA","ticket":\d+,"id":"[^"]*"\}\|\|(\{.*\})\|\s*$', raw)
        if m:
            b = json.loads(m.group(1))
            vias.append({"net": b.get("netName", ""), "x": b["centerX"], "y": b["centerY"], "d": b["viaDiameter"]})
    return lines, tracks, vias


def gap_of(t, widths, tracks, pads, vias):
    """本线铜边到其它网络铜的最近距离（按 widths 里的当前宽度）。"""
    gap = float("inf")
    w = widths[t["id"]]
    for o in tracks:
        if o["id"] == t["id"] or o["net"] == t["net"] or o["layer"] != t["layer"]:
            continue
        d = seg_seg_dist(t["p1"], t["p2"], o["p1"], o["p2"])
        gap = min(gap, d - (w + widths[o["id"]]) / 2)
    for p in pads:
        if p["net"] == t["net"]:
            continue
        gap = min(gap, seg_rect_dist(t["p1"], t["p2"], p["rect"]) - w / 2)
    for v in vias:
        if v["net"] == t["net"]:
            continue
        gap = min(gap, pt_seg_dist((v["x"], v["y"]), t["p1"], t["p2"]) - v["d"] / 2 - w / 2)
    return gap


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--epcb", required=True)
    ap.add_argument("--pads-json", required=True)
    ap.add_argument("--target", type=float, default=20.0)
    ap.add_argument("--clear", type=float, default=4.6)
    ap.add_argument("--power", default=DEFAULT_POWER)
    ap.add_argument("--signal-target", type=float, default=0.0,
                    help="非电源网络的加宽目标（mil）；0=不动信号线。用户板的信号线实测 0.3mm≈11.8mil")
    ap.add_argument("--min-gain", type=float, default=0.5)
    ap.add_argument("--passes", type=int, default=6)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--json", default=None)
    args = ap.parse_args()

    power = {s.strip() for s in args.power.split(",") if s.strip()}
    pads = load_pads(Path(args.pads_json))
    epcb = Path(args.epcb)
    lines, tracks, vias = load_epcb(epcb)
    # 电源网络按 --target；信号网络（--signal-target>0 时）按该目标
    cand = [t for t in tracks if t["net"] in power]
    if args.signal_target > 0:
        cand += [t for t in tracks if t["net"] not in power]
        cand.sort(key=lambda t: (t["net"] not in power, t["net"]))
    widths = {t["id"]: t["w"] for t in tracks}

    for _ in range(args.passes):
        moved = 0
        for t in cand:
            gap = gap_of(t, widths, tracks, pads, vias)
            tgt = args.target if t["net"] in power else args.signal_target
            allow = tgt if gap == float("inf") else min(tgt, 2 * (gap - args.clear) + widths[t["id"]])
            allow = max(t["w"], math.floor(allow * 100) / 100)  # 不窄于原宽
            if abs(allow - widths[t["id"]]) > 0.1:
                widths[t["id"]] = allow
                moved += 1
        if not moved:
            break

    changes = [{"id": t["id"], "idx": t["idx"], "net": t["net"], "layer": t["layer"],
                "old": t["w"], "new": widths[t["id"]]}
               for t in cand if widths[t["id"]] - t["w"] >= args.min_gain]
    per_net = {}
    for c in changes:
        s = per_net.setdefault(c["net"], {"n": 0, "min": 1e9, "max": 0})
        s["n"] += 1
        s["min"] = min(s["min"], c["new"])
        s["max"] = max(s["max"], c["new"])
    summary = {"epcb": str(epcb), "tracks": len(tracks), "powerTracks": len(cand),
               "changed": len(changes), "atTarget": sum(1 for c in changes if abs(c["new"] - args.target) < 0.01),
               "perNet": per_net}
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    if args.json:
        Path(args.json).write_text(json.dumps(changes, ensure_ascii=False, indent=1), encoding="utf-8")
    if not args.apply:
        print("dry-run: 未写盘（加 --apply 生效）")
        return 0

    backup = epcb.with_suffix(epcb.suffix + ".bak-widen")
    if not backup.exists():
        shutil.copy2(epcb, backup)
    for c in changes:
        raw = lines[c["idx"]]
        head, sep, body = raw.partition("||")
        lines[c["idx"]] = head + sep + re.sub(r'"width":[\d.]+', f'"width":{c["new"]}', body, count=1)
    epcb.write_text("".join(lines), encoding="utf-8")
    print(f"已写盘 {epcb}（备份 {backup.name}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
