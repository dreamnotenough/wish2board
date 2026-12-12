#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把分立器件（C/R/L/D/Q/U）的电源脚画成电源符号，连接器与细间距脚保留 NET 标签。

参考同赛道另一份 DeepSeek 出图（SCH_Schematic1_2026-12-12）：
- 电容/电阻/IC 的 VDD/GND 脚：短引出 + 电源符号（GND 向下三角、VDD 向上箭头）
- USB-C 这类 10mil 间距的连接器：仍用 NET 标签（符号会叠字）

用法：
  python tools/sch_power_symbols.py --design cases/K/design.json --out cases/K/out [--apply]
"""
from __future__ import annotations
import argparse, json, pathlib, subprocess

PINS_JS = r"D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts/pins.js"
POWER_PREFIX = ("VDD", "VCC", "3V3", "5V", "VBUS", "VBAT", "VIN", "VSYS")
POWER_EXACT = {"GND", "AGND", "PGND", "VBUS", "VBAT", "3V3", "5V", "VIN"}
STUB = 40
DIR = {"left": (-1, 0), "right": (1, 0), "top": (0, 1), "bottom": (0, -1)}


def is_power(net: str) -> bool:
    n = (net or "").upper()
    return n in POWER_EXACT or n.startswith(POWER_PREFIX)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--design", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--stub", type=int, default=STUB)
    a = ap.parse_args()

    raw = subprocess.run(["node", PINS_JS, "--dir", a.out, "--json"],
                         capture_output=True, text=True, encoding="utf-8")
    pins = json.loads(raw.stdout)
    cand = [p for p in pins
            if is_power(p.get("net")) and p.get("dir") in DIR
            and p.get("net") not in ("NC", "DNC")]

    p = pathlib.Path(a.design)
    d = json.loads(p.read_text(encoding="utf-8"))
    sch = d["sch"]
    powers = {x["net"] for x in cand}
    kept = [w for w in sch["wires"] if (w.get("net") or "").upper() not in {n.upper() for n in powers}]
    wires, flags = [], []
    for q in cand:
        dx, dy = DIR[q["dir"]]
        x, y = int(round(q["x"])), int(round(q["y"]))
        connector = q["ref"].upper().startswith("J")
        ln = a.stub * 2 if connector else a.stub
        ex, ey = x + dx * ln, y + dy * ln
        wires.append({"net": q["net"], "points": [[x, y], [ex, ey]], "label": bool(connector)})
        if not connector:
            flags.append({"net": q["net"], "at": [ex, ey],
                          "kind": "down" if q["net"].upper().startswith(("GND", "AGND", "PGND")) else "up"})
    sch["wires"] = kept + wires
    sch["flags"] = flags
    msg = {"flag_pins": len(cand), "kept_wires": len(kept), "new_stubs": len(wires),
           "nets": sorted({q["net"] for q in cand})}
    if a.apply:
        p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(msg, ensure_ascii=False))


if __name__ == "__main__":
    main()
