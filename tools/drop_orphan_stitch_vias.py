#!/usr/bin/env python3
"""删掉「纯平面缝合」用的孤儿过孔：GND 网上、且 3 mil 内没有任何走线端点。

为什么需要：早先铺铜用过 120 / 100 / 260 mil 三种缝合间距，旧孔不会随铺铜被清掉，
一块小板能积到 261 个孔（比用户那块 100×100 mm 的板还密 6 倍）。重铺前先清孤儿孔，
再由 pour_fill.js 按当前间距统一重打，孔位才均匀、数量才可控。

走线端点/焊盘中心上的过孔一律保留（那是换层用的，删了会断线）。

用法：
  python tools/drop_orphan_stitch_vias.py cases/*/out [--apply] [--net GND] [--tol 3]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def parse_epcb(path: Path) -> list[tuple[str, str, dict]]:
    rows = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if "||" not in line:
            continue
        head, body = line.split("||", 1)
        body = body.rstrip("|")
        try:
            h = json.loads(head)
            b = json.loads(body)
        except Exception:
            continue
        rows.append((h.get("type", ""), line, b))
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--net", default="GND")
    ap.add_argument("--tol", type=float, default=3.0)
    a = ap.parse_args()

    for d in a.dirs:
        epcb = Path(d) / "pcb" / "PCB1.epcb2"
        if not epcb.exists():
            print(f"{d}: no pcb/PCB1.epcb2")
            continue
        rows = parse_epcb(epcb)
        anchors: list[tuple[float, float]] = []
        for t, _line, b in rows:
            if t == "LINE":
                anchors.append((b["startX"], b["startY"]))
                anchors.append((b["endX"], b["endY"]))
            elif t == "PAD":
                anchors.append((b["centerX"], b["centerY"]))
        vias = [(line, b) for t, line, b in rows if t == "VIA"]
        keep, drop = [], []
        for line, b in vias:
            if b.get("netName") != a.net:
                keep.append(line)
                continue
            cx, cy = b["centerX"], b["centerY"]
            near = any(abs(cx - ax) <= a.tol and abs(cy - ay) <= a.tol for ax, ay in anchors)
            (keep if near else drop).append(line)
        if not a.apply:
            print(f"{d}: vias={len(vias)} keep={len(keep)} drop={len(drop)} (dry-run)")
            continue
        out = []
        drop_set = set(drop)
        dropped = 0
        for line in epcb.read_text(encoding="utf-8", errors="replace").splitlines():
            if line in drop_set:
                dropped += 1
                continue
            out.append(line)
        epcb.write_text("\n".join(out) + "\n", encoding="utf-8")
        print(f"{d}: vias={len(vias)} -> {len(vias) - dropped} (dropped {dropped})")


if __name__ == "__main__":
    main()
