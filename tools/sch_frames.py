#!/usr/bin/env python3
"""按 design.blocks 给原理图加模块外框（design.sch.frames）。

用法：python tools/sch_frames.py cases/R/design.json [pad]
外框矩形 = 该 block 内器件 sch.place 的包围盒外扩（左右 110、上 90、下 100 默认）。
"""
import json, sys, pathlib

def main(argv):
    path = pathlib.Path(argv[0]); pad = int(argv[1]) if len(argv) > 1 else 110
    d = json.loads(path.read_text(encoding="utf-8"))
    place = d.get("sch", {}).get("place") or {}
    frames = {}
    for i, b in enumerate(d.get("blocks") or []):
        pts = [place[p] for p in b.get("parts", []) if p in place]
        if not pts:
            continue
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        x1, x2 = min(xs) - pad, max(xs) + pad
        y1, y2 = min(ys) - 90, max(ys) + 100
        frames[str(i + 1)] = [x1, y1, x2, y2]
    d.setdefault("sch", {})["frames"] = frames
    path.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print("frames:", frames)

if __name__ == "__main__":
    main(sys.argv[1:])
