#!/usr/bin/env python3
"""校验外部给的摆放建议（zone → ref/x/y/rot）能不能直接用来生成板子。

用法：python tools/check_placement.py --design cases/A/design.json --place <place.json>
检查三类硬错：① 位号与设计不一致（多/少）；② 器件出框；③ 器件重叠。
只做几何判定，不看网表——它挡的是"模型凭空加料"和"摆到板外"，不是电气正确性。
"""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path


def outline_of(part: dict) -> tuple[float, float]:
    fp = part.get("footprint")
    if isinstance(fp, dict) and fp.get("outline"):
        x1, y1, x2, y2 = fp["outline"]
        return (x2 - x1), (y2 - y1)
    return 80.0, 40.0  # 0603 兜底


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--design", required=True)
    ap.add_argument("--place", required=True)
    ap.add_argument("--margin", type=float, default=40.0, help="器件外沿到板边的最小距离（mil）")
    a = ap.parse_args()

    design = json.loads(Path(a.design).read_text(encoding="utf-8"))
    place = json.loads(Path(a.place).read_text(encoding="utf-8"))
    W, H = design["board"]["width"], design["board"]["height"]
    parts = {p["id"]: p for p in design["parts"]}
    want, got = set(parts), {q["ref"] for q in place["place"]}

    errors, warns = [], []
    extra, missing = sorted(got - want), sorted(want - got)
    if extra:
        errors.append(f"多出位号 {extra}：设计里没有这些器件（模型凭空加料）")
    if missing:
        errors.append(f"缺少位号 {missing}：没有位置就无法生成")

    boxes = {}
    for q in place["place"]:
        ref = q["ref"]
        if ref not in parts:
            continue
        w, h = outline_of(parts[ref])
        if int(q.get("rot", 0)) % 180 == 90:
            w, h = h, w
        x, y = float(q["x"]), float(q["y"])
        if x - w / 2 < a.margin or x + w / 2 > W - a.margin or y - h / 2 < a.margin or y + h / 2 > H - a.margin:
            errors.append(f"{ref} 出框：中心 ({x:.0f},{y:.0f}) 尺寸 {w:.0f}x{h:.0f}，板框 {W}x{H}")
        boxes[ref] = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)

    refs = sorted(boxes)
    for i, r1 in enumerate(refs):
        for r2 in refs[i + 1:]:
            ax1, ay1, ax2, ay2 = boxes[r1]
            bx1, by1, bx2, by2 = boxes[r2]
            ox = min(ax2, bx2) - max(ax1, bx1)
            oy = min(ay2, by2) - max(ay1, by1)
            if ox > 0 and oy > 0:
                errors.append(f"{r1} 与 {r2} 重叠 {ox:.0f}x{oy:.0f} mil")

    print(f"板框 {W} x {H} mil，器件 {len(parts)}，建议 {len(got)}")
    if errors:
        for e in errors:
            print("  FAIL", e)
    if warns:
        for w in warns:
            print("  WARN", w)
    if not errors:
        print("  PASS 位号一致、全部在框内、无重叠")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
