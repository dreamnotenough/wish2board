#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""离线剥掉 .epcb2 里的铺铜(FILL)和过孔(VIA)记录，供"重新铺铜/重新打缝合孔"前清场。

客户端脚本 tools/clear_fills.js / clear_stitch_vias.js 要占客户端串行队列；
本工具直接改文件，毫秒级，用于批量流程里先离线清场、再让客户端一次性铺铜。

用法:
  python tools/epcb_strip.py <a.epcb2> [--fills] [--vias] [--all-vias] [--apply]
    --fills      删所有 FILL（铺铜填充）
    --vias       只删 GND 网络过孔（缝合孔，铺铜脚本会自动重铺）
    --all-vias   删所有网络的过孔（含布线换层孔，谨慎！）
  默认 dry-run，只打印将删除的条数；--apply 才写盘，写前备份 .bak-strip
"""
import argparse
import io
import json
import os
import re
import shutil
import sys

LINE_RE = re.compile(r'^\{"type":"([A-Z_]+)","ticket":\d+,"id":"[^"]*"\}\|\|(\{.*\})\|?\s*$')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("epcb")
    ap.add_argument("--fills", action="store_true")
    ap.add_argument("--vias", action="store_true")
    ap.add_argument("--all-vias", action="store_true")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    if not (a.fills or a.vias or a.all_vias):
        ap.error("至少给一个 --fills / --vias / --all-vias")

    src = a.epcb
    lines = io.open(src, encoding="utf-8", errors="replace").read().splitlines(True)
    keep, del_fill, del_via, del_via_nets = [], 0, 0, {}
    for ln in lines:
        m = LINE_RE.match(ln.rstrip("\r\n"))
        if not m:
            keep.append(ln)
            continue
        typ, body = m.group(1), m.group(2)
        if typ == "FILL" and a.fills:
            del_fill += 1
            continue
        if typ == "VIA" and (a.vias or a.all_vias):
            try:
                net = json.loads(body).get("netName", "")
            except Exception:
                net = ""
            if a.all_vias or net == "GND":
                del_via += 1
                del_via_nets[net] = del_via_nets.get(net, 0) + 1
                continue
        keep.append(ln)

    print(json.dumps({"file": os.path.basename(src), "removed_fills": del_fill,
                      "removed_vias": del_via, "via_nets": del_via_nets,
                      "lines_before": len(lines), "lines_after": len(keep)}, ensure_ascii=False))
    if not a.apply:
        print("dry-run（加 --apply 写盘）")
        return 0
    bak = src + ".bak-strip"
    if not os.path.exists(bak):
        shutil.copy2(src, bak)
    io.open(src, "w", encoding="utf-8", newline="").write("".join(keep))
    print(f"已写盘: {src}（备份 {os.path.basename(bak)}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
