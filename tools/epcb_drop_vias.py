#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按坐标删掉 .epcb2 里的过孔（铺铜缝合孔的净空兜底）。

有些缝合孔在客户端算「够远」、DRC 却仍报 0.0 mil（焊盘 net 为空、异形焊盘、
或落在禁布边角），一刀切的做法是：跑一遍 DRC，把报错里点到名的过孔坐标抠出来，
直接删掉这些孔 —— 少几个缝合孔对铺铜连续性没有实质影响。

用法:
  python tools/epcb_drop_vias.py --epcb cases/Q/out/pcb/PCB1.epcb2 \
      --drc-json cases/Q/out/drc.json [--apply]
  也支持 --coords "303,420;310,455"
"""
import argparse
import io
import json
import os
import re
import shutil
import sys

VIA_RE = re.compile(r'^\{"type":"VIA","ticket":\d+,"id":"[^"]*"\}\|\|(\{.*\})\|?\s*$')


def coords_from_drc(path):
    text = io.open(path, encoding="utf-8", errors="replace").read()
    pts = set()
    for m in re.finditer(r'from via \(\w*\) at \[([-\d.]+),([-\d.]+)\]', text):
        pts.add((round(float(m.group(1)), 1), round(float(m.group(2)), 1)))
    for m in re.finditer(r'via at \[([-\d.]+),([-\d.]+)\][^\n]*', text):
        if "is " in m.group(0):
            pts.add((round(float(m.group(1)), 1), round(float(m.group(2)), 1)))
    return pts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--epcb", required=True)
    ap.add_argument("--drc-json")
    ap.add_argument("--coords", default="")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()

    pts = coords_from_drc(a.drc_json) if a.drc_json else set()
    for tok in a.coords.split(";"):
        if tok.strip():
            x, y = tok.split(",")
            pts.add((round(float(x), 1), round(float(y), 1)))

    lines = io.open(a.epcb, encoding="utf-8", errors="replace").read().splitlines(True)
    keep, hit = [], []
    for ln in lines:
        m = VIA_RE.match(ln.rstrip("\r\n"))
        if m:
            try:
                b = json.loads(m.group(1))
            except Exception:
                keep.append(ln)
                continue
            key = (round(float(b.get("centerX", 0)), 1), round(float(b.get("centerY", 0)), 1))
            if key in pts and b.get("netName") == "GND":
                hit.append(key)
                continue
        keep.append(ln)

    print(json.dumps({"targets": sorted(pts), "removed": hit, "lines": [len(lines), len(keep)]},
                     ensure_ascii=False))
    if a.apply and hit:
        bak = a.epcb + ".bak-dropvia"
        if not os.path.exists(bak):
            shutil.copy2(a.epcb, bak)
        io.open(a.epcb, "w", encoding="utf-8", newline="").write("".join(keep))
        print("已写盘")
    return 0


if __name__ == "__main__":
    sys.exit(main())
