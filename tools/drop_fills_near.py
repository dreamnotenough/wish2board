#!/usr/bin/env python3
"""按几何位置删除铺铜（FILL）记录：删掉与给定圆/方块相交的指定网络填充。

用于把"贴着封装槽/连接器焊盘"的 GND 填充挖掉——这类填充在客户端 DRC 里报
`Fill Region to Slot Region 0.0`，但客户端只给显示短 id、不给对象 hex id，
只能按坐标定位。

用法：
  python tools/drop_fills_near.py --dir cases/K/out --net GND \
      --at 305.8,574 --at 534.2,574 --radius 60 [--apply]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def fill_bbox(body: dict) -> tuple[float, float, float, float] | None:
    x1 = y1 = 1e9
    x2 = y2 = -1e9
    for seg in body.get("path") or []:
        if not isinstance(seg, list) or not seg:
            continue
        if seg[0] == "R" and len(seg) >= 5:
            _, x, y, w, h = seg[:5]
            x1, y1 = min(x1, x), min(y1, y)
            x2, y2 = max(x2, x + w), max(y2, y + h)
        elif seg[0] == "P":
            for pt in seg[1:]:
                if isinstance(pt, (list, tuple)) and len(pt) >= 2:
                    x1, y1 = min(x1, pt[0]), min(y1, pt[1])
                    x2, y2 = max(x2, pt[0]), max(y2, pt[1])
    if x1 > x2:
        return None
    return x1, y1, x2, y2


def hit(bb, cx, cy, r) -> bool:
    x1, y1, x2, y2 = bb
    # bbox 到圆心的最近点
    nx = min(max(cx, x1), x2)
    ny = min(max(cy, y1), y2)
    return (nx - cx) ** 2 + (ny - cy) ** 2 <= r * r


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--net", default="GND")
    ap.add_argument("--at", action="append", required=True, help="x,y （mil，绝对坐标）")
    ap.add_argument("--radius", type=float, default=60)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()

    pts = [tuple(float(v) for v in s.split(",")) for s in a.at]
    epcb = sorted(Path(a.dir).glob("pcb/*.epcb2"))
    if not epcb:
        raise SystemExit("找不到 pcb/*.epcb2")
    p = epcb[0]
    lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    keep, dropped = [], []
    for line in lines:
        if not line.startswith('{"type":"FILL"'):
            keep.append(line)
            continue
        body = json.loads(line.split("||", 1)[1].rstrip("|\n"))
        if body.get("netName") != a.net:
            keep.append(line)
            continue
        bb = fill_bbox(body)
        if bb and any(hit(bb, cx, cy, a.radius) for cx, cy in pts):
            dropped.append((line.split("|", 1)[0][:48], [round(v, 1) for v in bb]))
            continue
        keep.append(line)

    print(f"net={a.net} targets={len(pts)} radius={a.radius} dropped={len(dropped)}")
    for d in dropped[:10]:
        print("  -", d)
    if a.apply and dropped:
        p.write_text("\n".join(keep) + "\n", encoding="utf-8")
        print("wrote", p, "lines", len(lines), "->", len(keep))


if __name__ == "__main__":
    main()
