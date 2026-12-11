#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""微移一个过孔（连同接在它上面的线段端点），用来消掉「孔到焊盘差 0.x mil」这种
布线器量化残差。只动 <2 mil 级的小位移，不会破坏走线形状。

用法:
  python tools/nudge_via.py --epcb cases/E/out/pcb/PCB1.epcb2 \
      --at 402,562 --delta -2,2 [--apply]
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

SEP = "||"


def body_of(raw: str):
    i = raw.find(SEP)
    return (raw[:i], raw[i:]) if i >= 0 else (raw, "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--epcb", required=True)
    ap.add_argument("--at", required=True, help="x,y")
    ap.add_argument("--delta", required=True, help="dx,dy")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    ox, oy = (float(t) for t in a.at.split(","))
    dx, dy = (float(t) for t in a.delta.split(","))

    lines = Path(a.epcb).read_text(encoding="utf-8", errors="replace").splitlines(True)
    moved_via = 0
    moved_seg = 0
    for i, raw in enumerate(lines):
        head, rest = body_of(raw)
        b = rest.lstrip(SEP)
        try:
            j = json.loads(b.rstrip("\r\n").rstrip("|"))
        except Exception:
            continue
        if not isinstance(j, dict):
            continue
        if "centerX" in j and abs(j["centerX"] - ox) < 0.6 and abs(j["centerY"] - oy) < 0.6:
            j["centerX"] = round(j["centerX"] + dx, 4)
            j["centerY"] = round(j["centerY"] + dy, 4)
            moved_via += 1
        elif "startX" in j:
            hit = False
            if abs(j["startX"] - ox) < 0.6 and abs(j["startY"] - oy) < 0.6:
                j["startX"] = round(j["startX"] + dx, 4)
                j["startY"] = round(j["startY"] + dy, 4)
                hit = True
            if abs(j["endX"] - ox) < 0.6 and abs(j["endY"] - oy) < 0.6:
                j["endX"] = round(j["endX"] + dx, 4)
                j["endY"] = round(j["endY"] + dy, 4)
                hit = True
            moved_seg += 1 if hit else 0
        else:
            continue
        lines[i] = head + SEP + json.dumps(j, ensure_ascii=False, separators=(",", ":")) + "|\n"

    print(json.dumps({"via": moved_via, "segments": moved_seg, "at": [ox, oy], "delta": [dx, dy]}))
    if a.apply and (moved_via or moved_seg):
        bak = Path(a.epcb + ".bak-nudge")
        if not bak.exists():
            shutil.copy2(a.epcb, bak)
        Path(a.epcb).write_text("".join(lines), encoding="utf-8")
        print("已写盘")
    return 0


if __name__ == "__main__":
    sys.exit(main())
