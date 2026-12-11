#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把「离别的网络太近」的走线收窄到刚好满足净空（布线器按格心算净空，落铜后
常差 0.2–1 mil；电源线加宽尤其容易踩到）。

逻辑与 widen_traces.py 共用几何：对每条线算铜边最小间距 gap，
  若 gap < clear + margin，则 w_new = max(min_w, w - 2*(clear+margin-gap))
多轮迭代到不再变化。只收窄、不加宽，且不低于 min_w。

用法:
  python tools/fit_traces.py --epcb cases/M/out/pcb/PCB1.epcb2 \
      --pads-json %TEMP%/pourfix/pads_M.json --clear 4 --min-w 6 [--apply]
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from widen_traces import gap_of, load_epcb, load_pads  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--epcb", required=True)
    ap.add_argument("--pads-json", required=True)
    ap.add_argument("--clear", type=float, default=4.0)
    ap.add_argument("--margin", type=float, default=0.25)
    ap.add_argument("--min-w", type=float, default=6.0)
    ap.add_argument("--passes", type=int, default=8)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()

    pads = load_pads(Path(a.pads_json))
    epcb = Path(a.epcb)
    lines, tracks, vias = load_epcb(epcb)
    widths = {t["id"]: t["w"] for t in tracks}
    want = a.clear + a.margin

    for _ in range(a.passes):
        moved = 0
        for t in tracks:
            gap = gap_of(t, widths, tracks, pads, vias)
            if gap == float("inf") or gap >= want:
                continue
            w = widths[t["id"]]
            nw = max(a.min_w, math.floor((w - 2 * (want - gap)) * 100) / 100)
            if nw < w - 0.05:
                widths[t["id"]] = nw
                moved += 1
        if not moved:
            break

    changes = [{"id": t["id"], "idx": t["idx"], "net": t["net"], "layer": t["layer"],
                "old": t["w"], "new": widths[t["id"]]}
               for t in tracks if widths[t["id"]] < t["w"] - 0.05]
    per = {}
    for c in changes:
        s = per.setdefault(c["net"], {"n": 0, "min": 1e9})
        s["n"] += 1
        s["min"] = min(s["min"], c["new"])
    print(json.dumps({"epcb": str(epcb), "tracks": len(tracks), "narrowed": len(changes),
                      "perNet": per}, ensure_ascii=False))
    if not a.apply:
        return 0
    if not changes:
        return 0
    bak = epcb.with_suffix(epcb.suffix + ".bak-fit")
    if not bak.exists():
        shutil.copy2(epcb, bak)
    for c in changes:
        raw = lines[c["idx"]]
        head, sep, body = raw.partition("||")
        lines[c["idx"]] = head + sep + re.sub(r'"width":[\d.]+', f'"width":{c["new"]}', body, count=1)
    epcb.write_text("".join(lines), encoding="utf-8")
    print("已写盘", epcb)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
