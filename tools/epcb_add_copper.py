#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把工具链算出的走线/过孔直接写进 .epcb2（离线，不占用 EDA 客户端）。

为什么不在客户端跑 route.js：客户端一次只能跑一个文档，批量改 12 块板时排队极慢；
而 LINE/VIA 记录是纯数据，离线追加后 `eda.pcb_Document.open` 一样能读。
（本仓库的铜本来就是「客户端脚本写进去的」，两边格式一致。）

输入：tools/pcb_route.py 生成的 tracks.json / widen 之类工具的中间产物
      {"tracks":[{"net","layer","width","points":[[x,y],...]}, ...],
       "vias":[{"net","at":[x,y],"drill":..,"diameter":..}], ...}

用法：
  python tools/epcb_add_copper.py --epcb cases/E/out/pcb/PCB1.epcb2 \
        --tracks build/E/tracks.json [--apply]
默认 dry-run 只报条数；--apply 前先备份 <epcb>.bak-copper。
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import shutil
from pathlib import Path

REC = re.compile(r'\{"type":"([A-Z_]+)","ticket":(\d+)')


def max_ticket(text: str) -> int:
    nums = [int(m.group(2)) for m in REC.finditer(text)]
    return max(nums) if nums else 0


def new_id(seed: str) -> str:
    return hashlib.sha1(seed.encode("utf-8")).hexdigest()[:16]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--epcb", required=True)
    ap.add_argument("--tracks", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()

    epcb = Path(a.epcb)
    raw = io.open(epcb, encoding="utf-8", errors="replace", newline="").read()
    data = json.loads(Path(a.tracks).read_text(encoding="utf-8"))
    tracks = data.get("tracks", [])
    vias = data.get("vias", [])

    # 已有网络名（LINE 里的 netName），新增走线必须落在已有网络上
    known = set(re.findall(r'\{"type":"LINE".*?\|\|\{"partitionId":"","groupId":\d+,"netName":"([^"]*)"', raw))
    known |= set(re.findall(r'\{"type":"PAD_NET".*?"padNet":"([^"]*)"', raw))
    unknown = {t["net"] for t in tracks} | {v["net"] for v in vias}
    unknown -= known
    if unknown:
        raise SystemExit(f"tracks 引用了板上不存在的网络: {sorted(unknown)}")

    nl = "\r\n" if "\r\n" in raw else "\n"
    if not raw.endswith(nl) and not raw.endswith("\n"):
        raw += nl
    tk = max_ticket(raw)
    out = [raw]
    n_line = n_via = 0
    for t in tracks:
        pts = t["points"]
        for k in range(len(pts) - 1):
            x1, y1 = pts[k]
            x2, y2 = pts[k + 1]
            tk += 1
            body = (f'{{"partitionId":"","groupId":0,"netName":"{t["net"]}","layerId":{int(t["layer"])},'
                    f'"startX":{x1},"startY":{y1},"endX":{x2},"endY":{y2},'
                    f'"width":{t["width"]},"locked":false,"zIndex":-1}}')
            out.append(f'{{"type":"LINE","ticket":{tk},"id":"{new_id(f"line{tk}{x1}{y1}{x2}{y2}")}"}}||{body}|{nl}')
            n_line += 1
    for v in vias:
        x, y = v["at"]
        tk += 1
        body = (f'{{"partitionId":"","groupId":0,"netName":"{v["net"]}","ruleName":"",'
                f'"centerX":{x},"centerY":{y},"holeDiameter":{v["drill"]},"viaDiameter":{v["diameter"]},'
                f'"viaType":"NORMAL","topSolderExpansion":null,"bottomSolderExpansion":null,'
                f'"locked":false,"unusedInnerLayers":[],"propagationDelay":0}}')
        out.append(f'{{"type":"VIA","ticket":{tk},"id":"{new_id(f"via{tk}{x}{y}")}"}}||{body}|{nl}')
        n_via += 1

    print(json.dumps({"epcb": str(epcb), "lines": n_line, "vias": n_via,
                      "nets": sorted({t["net"] for t in tracks}), "apply": a.apply},
                     ensure_ascii=False, indent=1))
    if not a.apply:
        print("dry-run: 未写盘（加 --apply 生效）")
        return 0
    backup = epcb.with_suffix(epcb.suffix + ".bak-copper")
    if not backup.exists():
        shutil.copy2(epcb, backup)
    io.open(epcb, "w", encoding="utf-8", newline="").write("".join(out))
    print(f"已写盘 {epcb}（备份 {backup.name}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
