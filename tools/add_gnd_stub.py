#!/usr/bin/env python3
"""给指定坐标的 GND 焊盘补一条到最近 GND 铺铜块的短线（SMD 焊盘无法靠热焊盘辐条时用）。

用法：python tools/add_gnd_stub.py --dir cases/E/out --points "426,522.6" "174,522.6" --layer 1
"""
from __future__ import annotations
import argparse, json
from pathlib import Path


def bbox(path):
    xs, ys = [], []
    for sub in path:
        if not isinstance(sub, list):
            continue
        if sub and sub[0] == "R" and len(sub) >= 5:
            x, y, w, h = sub[1], sub[2], sub[3], sub[4]
            xs += [x, x + w]; ys += [y, y + h]
        else:
            nums = [v for v in sub if isinstance(v, (int, float))]
            xs += nums[0::2]; ys += nums[1::2]
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def nearest_edge(b, px, py):
    x1, y1, x2, y2 = b
    cx = min(max(px, x1), x2); cy = min(max(py, y1), y2)
    return cx, cy, ((cx - px) ** 2 + (cy - py) ** 2) ** 0.5


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--points", nargs="+", required=True)
    ap.add_argument("--layer", type=int, default=1)
    ap.add_argument("--width", type=float, default=10.0)
    ap.add_argument("--max-dist", type=float, default=80.0)
    a = ap.parse_args()
    pcb = Path(a.dir) / "pcb" / "PCB1.epcb2"
    lines = pcb.read_text(encoding="utf-8", errors="replace").splitlines()
    rects = []
    for l in lines:
        if '"type":"FILL"' not in l:
            continue
        _, _, body = l.partition("||")
        body = body.rstrip("|").strip()
        if not body:
            continue
        try:
            b = json.loads(body)
        except Exception:
            continue
        if b.get("netName") != "GND" or b.get("layerId") != a.layer:
            continue
        bb = bbox(b.get("path") or [])
        if bb:
            rects.append(bb)
    added, skipped = 0, 0
    for pt in a.points:
        px, py = [float(v) for v in pt.split(",")]
        inside = None
        best = None
        for bb in rects:
            cx, cy, d = nearest_edge(bb, px, py)
            if d <= 0.01:
                inside = bb
                break
            if d <= a.max_dist and (best is None or d < best[2]):
                best = (cx, cy, d)
        if inside is not None:
            # 焊盘落在铺铜矩形内部：客户端会按净空重算铺铜（挖出热隔离），
            # 所以补一条 30 mil 的短线把焊盘接进铜里，方向取矩形内更长的一侧。
            x1, y1, x2, y2 = inside
            up, dn = y2 - py, py - y1
            cx, cy = (px, py + 30) if up >= 30 else (px, py - 30) if dn >= 30 else (px + 30, py)
            best = (cx, cy, 0.0)
        if best is None:
            print(f"  {pt}: 无可用 GND 铺铜块（≤{a.max_dist} mil）"); skipped += 1; continue
        cx, cy, d = best
        rec = ('{"type":"LINE","ticket":0,"id":"stub%08x"}||{"partitionId":"","groupId":0,'
               '"netName":"GND","layerId":%d,"startX":%.1f,"startY":%.1f,"endX":%.1f,"endY":%.1f,'
               '"width":%.1f,"locked":false,"zIndex":-1}|') % (abs(hash(pt)) & 0xffffffff, a.layer, px, py, cx, cy, a.width)
        lines.append(rec)
        added += 1
        print(f"  {pt}: 连到 ({cx:.0f},{cy:.0f})，间距 {d:.1f} mil")
    if added:
        pcb.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"added={added} skipped={skipped}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
