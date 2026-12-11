#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""删除"几乎重合"的过孔：只处理同网 GND 的缝合孔对，保留第一个。

客户端 DRC 里有 `Hole to Hole 0.0 < 6.0` 一类违例，来源是重铺时新增的缝合孔与旧孔挨在一起。
两个孔都是 GND 缝合孔时，删掉后来的那个不会断开任何网络（GND 是整片平面）。

用法：
  python tools/epcb_dedupe_near_vias.py --dir cases/L/out [--radius 6] [--apply]
不给 --apply 只打印将删/将保留的孔，不改文件。改完请重跑本地 DRC + 客户端 DRC。
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
from pathlib import Path

VIA_RE = re.compile(r'^\{"type":"VIA"')


def load(path: Path):
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    out = []
    for ln in lines:
        body = None
        if VIA_RE.match(ln):
            try:
                body = json.loads(ln.split("||", 1)[1].rstrip("|"))
            except Exception:
                body = None
        out.append((ln, body))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--radius", type=float, default=6.0, help="两孔中心距小于该值视为重合（mil）")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    d = Path(args.dir)
    pcb = next((d / "pcb").glob("*.epcb2"))
    rows = load(pcb)
    vias = []
    for idx, (ln, body) in enumerate(rows):
        if body is None:
            continue
        gid = (body.get("id") or "")
        net = body.get("netName") or ""
        x = body.get("centerX")
        y = body.get("centerY")
        if x is None or y is None:
            continue
        vias.append({"idx": idx, "id": body.get("id"), "net": net, "x": float(x), "y": float(y), "ticket": body.get("ticket")})

    gone = set()
    keep = []
    removed = []
    for v in sorted(vias, key=lambda r: (r["y"], r["x"])):
        if v["net"] != "GND":
            keep.append(v)
            continue
        hit = None
        for k in keep:
            if k["net"] != "GND":
                continue
            if math.hypot(k["x"] - v["x"], k["y"] - v["y"]) < args.radius:
                hit = k
                break
        if hit is None:
            keep.append(v)
        else:
            gone.add(v["idx"])
            removed.append((v["id"], round(v["x"], 1), round(v["y"], 1), hit["id"]))

    print(f"{pcb}: vias={len(vias)} remove={len(removed)}")
    for r in removed[:20]:
        print("   -", r)
    if not args.apply or not removed:
        return 0

    shutil.copy2(pcb, pcb.with_suffix(pcb.suffix + ".bak-neardupe"))
    lines = []
    for idx, (ln, body) in enumerate(rows):
        if idx in gone:
            continue
        lines.append(ln)
    pcb.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("written", pcb)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
