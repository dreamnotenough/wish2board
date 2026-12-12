#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把电源类网络的「网络名标签」换成电源符号（VDD/VBUS 向上箭头、GND 向下三角）。

参考的是同赛道另一份 DeepSeek 出图（SCH_Schematic1_2026-12-12）的画法：
每个电源脚都落一个 flag，信号脚仍用 NET 标签，块内不再出现成排蓝色网络名。

用法：
  python tools/sch_power_flags.py --design cases/K/design.json [--apply]
"""
from __future__ import annotations
import argparse, json, pathlib

POWER_PREFIX = ("VDD", "VCC", "3V3", "5V", "VBUS", "VBAT", "VIN", "VSYS")
POWER_EXACT = {"GND", "AGND", "PGND", "VBUS", "VBAT", "3V3", "5V"}


def is_power(net: str) -> bool:
    n = (net or "").upper()
    return n in POWER_EXACT or n.startswith(POWER_PREFIX)


def free_end(points):
    """端点：布局器把整条走线写成 pin → … → 标签端，最后一点是自由端。"""
    return list(points[-1])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--design", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    p = pathlib.Path(a.design)
    d = json.loads(p.read_text(encoding="utf-8"))
    sch = d["sch"]
    flags = sch.setdefault("flags", [])
    have = {(f["net"], tuple(f["at"])) for f in flags}
    converted = kept = 0
    for w in sch["wires"]:
        net = w.get("net") or ""
        if not is_power(net) or w.get("label") is False:
            kept += 1
            continue
        at = free_end(w["points"])
        if (net, tuple(at)) in have:
            w["label"] = False
            continue
        flags.append({"net": net, "at": at, "kind": "down" if net.upper().startswith(("GND", "AGND", "PGND")) else "up"})
        have.add((net, tuple(at)))
        w["label"] = False
        converted += 1
    msg = {"converted": converted, "kept_labels": kept, "flags_total": len(flags)}
    if a.apply:
        p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(msg, ensure_ascii=False))


if __name__ == "__main__":
    main()
