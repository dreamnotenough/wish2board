#!/usr/bin/env python3
"""把铺铜（FILL）从槽孔/禁布矩形里"挖"出来（裁剪，而不是整块删除）。

客户端 DRC 会报 `Fill Region to Slot Region 0.0`：GND 填充贴着封装槽孔壁。
整块删会把铜切成孤岛（实测 K 3→4 更差），所以这里只把与禁布矩形相交的部分裁掉，
其余铜保持连续。

用法：
  python tools/trim_fills_at_slots.py --dir cases/K/out --net GND \
      --slot 249.7,552.8,31.5,59.1 --slot 590.3,552.8,31.5,59.1 \
      --slot 249.7,717.4,31.5,47.2 --slot 590.3,717.4,31.5,47.2 \
      --margin 8 [--apply]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def fill_rects(body: dict):
    """把 FILL 的 path 拆成矩形列表（只处理 R 段，P 段退化为其 bbox）。"""
    out = []
    for seg in body.get("path") or []:
        if not isinstance(seg, list) or not seg:
            continue
        if seg[0] == "R" and len(seg) >= 5:
            _, x, y, w, h = seg[:5]
            out.append([float(x), float(y), float(w), float(h)])
        elif seg[0] == "P":
            xs = [pt[0] for pt in seg[1:] if isinstance(pt, (list, tuple)) and len(pt) >= 2]
            ys = [pt[1] for pt in seg[1:] if isinstance(pt, (list, tuple)) and len(pt) >= 2]
            if xs and ys:
                out.append([min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)])
    return out


def subtract(r, box):
    """矩形 r 减去 box，返回剩余矩形列表（0~4 块）。"""
    x, y, w, h = r
    bx, by, bw, bh = box
    ix1, iy1 = max(x, bx), max(y, by)
    ix2, iy2 = min(x + w, bx + bw), min(y + h, by + bh)
    if ix1 >= ix2 or iy1 >= iy2:
        return [r]
    out = []
    if y < iy1:                       # 上
        out.append([x, y, w, iy1 - y])
    if iy2 < y + h:                   # 下
        out.append([x, iy2, w, y + h - iy2])
    if x < ix1:                       # 左（在交集纵向范围）
        out.append([x, iy1, ix1 - x, iy2 - iy1])
    if ix2 < x + w:                   # 右
        out.append([ix2, iy1, x + w - ix2, iy2 - iy1])
    return [q for q in out if q[2] >= 1 and q[3] >= 1]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--net", default="GND")
    ap.add_argument("--slot", action="append", required=True, help="cx,cy,w,h （mil）")
    ap.add_argument("--margin", type=float, default=8)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()

    slots = []
    for s in a.slot:
        cx, cy, w, h = (float(v) for v in s.split(","))
        slots.append([cx - w / 2 - a.margin, cy - h / 2 - a.margin,
                      w + 2 * a.margin, h + 2 * a.margin])

    epcb = sorted(Path(a.dir).glob("pcb/*.epcb2"))
    if not epcb:
        raise SystemExit("找不到 pcb/*.epcb2")
    p = epcb[0]
    lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    keep, changed = [], 0
    for line in lines:
        if not line.startswith('{"type":"FILL"'):
            keep.append(line)
            continue
        head, body_s = line.split("||", 1)
        body = json.loads(body_s.rstrip("|\n"))
        if body.get("netName") != a.net:
            keep.append(line)
            continue
        rects = fill_rects(body)
        if not rects:
            keep.append(line)
            continue
        pieces = rects
        touched = False
        for box in slots:
            nxt = []
            for r in pieces:
                s = subtract(r, box)
                if len(s) != 1 or s[0] != r:
                    touched = True
                nxt.extend(s)
            pieces = nxt
        if not touched:
            keep.append(line)
            continue
        changed += 1
        if not pieces:
            continue                    # 全被吃掉 → 删掉这条
        body["path"] = [["R", round(x, 3), round(y, 3), round(w, 3), round(h, 3), 0, 0]
                        for x, y, w, h in pieces]
        keep.append(head + "||" + json.dumps(body, ensure_ascii=False, separators=(",", ":")) + "|||")

    print(f"net={a.net} slots={len(slots)} margin={a.margin} changed={changed}")
    if a.apply:
        p.write_text("\n".join(keep) + "\n", encoding="utf-8")
        print("wrote", p, "lines", len(lines), "->", len(keep))


if __name__ == "__main__":
    main()
