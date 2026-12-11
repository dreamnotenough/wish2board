#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 design.json 里某个功能块整体平移（器件 + 该块的引脚短线），用于压缩原理图幅面。

这批板的原理图是「每脚 NET 标签」风格——块内只有「引脚 → 标签」的短线，跨块连接靠
网络名，不靠实体导线，所以整块平移不会破坏网络。

归属判据不再靠包围盒猜，而是用 build.js --geometry 输出里每根引脚的绝对落点
（sheetAt）：导线端点与某块某脚的落点重合，才算这根导线归该块。这样相邻两块的
标签短线不会互相误判。

用法：
  python tools/relayout_sch.py --design cases/L/design.json \
      --move "03 通道 3"=-2000,-520 --move "00 电源入口"=1570,0 [--apply]
  默认 dry-run，只打印平移后的包围盒；--apply 才写盘（先备份 design.json.bak-relayout）。
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = Path("D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts/build.js")


def bbox(place: dict, refs: list[str]):
    pts = [place[r][:2] for r in refs if r in place]
    if not pts:
        return None
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), max(xs), min(ys), max(ys)


def pin_tips(design: Path) -> list[tuple[float, float, str]]:
    """调用 build.js --geometry 拿每根引脚的绝对落点（sheet 坐标）。"""
    with tempfile.TemporaryDirectory() as td:
        proc = subprocess.run(
            ["node", str(BUILD), "--design", str(design), "--dir", td, "--geometry"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        if proc.returncode != 0:
            sys.stderr.write(proc.stdout[-3000:] + "\n" + proc.stderr[-3000:] + "\n")
            raise SystemExit("build.js --geometry 失败")
        geo = json.loads(proc.stdout[proc.stdout.find("{"):])
    tips = []
    for part in geo.get("parts", []):
        for pin in part.get("pins", []):
            at = pin.get("sheetAt")
            if at:
                tips.append((round(at[0], 3), round(at[1], 3), part["ref"]))
    return tips


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--design", required=True)
    ap.add_argument("--move", action="append", default=[], help='标题=dx,dy')
    ap.add_argument("--move-ref", action="append", default=[], help='器件位号=dx,dy（只挪一个器件及其引脚短线）')
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()

    path = Path(a.design).resolve()
    d = json.loads(path.read_text(encoding="utf-8"))
    sch = d["sch"]
    place = sch["place"]
    wires = sch.get("wires", [])
    blocks = {b["title"]: b["parts"] for b in d.get("blocks", [])}

    moves = {}
    for expr in a.move:
        title, delta = expr.split("=")
        dx, dy = (float(x) for x in delta.split(","))
        moves[title.strip()] = (dx, dy)
    ref_moves = {}
    for expr in a.move_ref:
        ref, delta = expr.split("=")
        dx, dy = (float(x) for x in delta.split(","))
        ref_moves[ref.strip()] = (dx, dy)
    for t in moves:
        if t not in blocks:
            raise SystemExit(f"没有这个块：{t}（可选：{', '.join(blocks)}）")

    tips = pin_tips(path)
    ref2block = {ref: t for t, refs in blocks.items() for ref in refs}
    tip2block = {(x, y): ref2block.get(ref) for x, y, ref in tips if ref in ref2block}

    print("平移前包围盒：")
    for t, refs in blocks.items():
        bb = bbox(place, refs)
        if bb:
            print(f"  {t}: x {bb[0]:.0f}..{bb[1]:.0f}  y {bb[2]:.0f}..{bb[3]:.0f}")
    total = bbox(place, list(place))
    print(f"  全图: 宽 {total[1]-total[0]:.0f} 高 {total[3]-total[2]:.0f}")

    tip2ref = {(x, y): ref for x, y, ref in tips}

    def owner(w):
        for p in (w["points"][0], w["points"][-1]):
            k = tip2block.get((round(p[0], 3), round(p[1], 3)))
            if k:
                return k
        return None

    def owner_ref(w):
        for p in (w["points"][0], w["points"][-1]):
            k = tip2ref.get((round(p[0], 3), round(p[1], 3)))
            if k:
                return k
        return None

    for t, (dx, dy) in moves.items():
        for ref in blocks[t]:
            if ref in place:
                p = place[ref]
                place[ref] = [p[0] + dx, p[1] + dy, *p[2:]]
        moved = missed = 0
        for w in wires:
            o = owner(w)
            if o == t:
                w["points"] = [[p[0] + dx, p[1] + dy] + list(p[2:]) for p in w["points"]]
                moved += 1
            elif o is None:
                missed += 1
        print(f"  {t}: 平移 ({dx:+.0f}, {dy:+.0f})，器件 {len(blocks[t])} 个，"
              f"导线 {moved} 条，无法判归属 {missed} 条")

    for ref, (dx, dy) in ref_moves.items():
        if ref not in place:
            raise SystemExit(f"没有这个器件：{ref}")
        p = place[ref]
        place[ref] = [p[0] + dx, p[1] + dy, *p[2:]]
        n = 0
        for w in wires:
            if owner_ref(w) == ref:
                w["points"] = [[q[0] + dx, q[1] + dy] + list(q[2:]) for q in w["points"]]
                n += 1
        print(f"  器件 {ref}: 平移 ({dx:+.0f}, {dy:+.0f})，导线 {n} 条")

    total = bbox(place, list(place))
    print(f"平移后全图: x {total[0]:.0f}..{total[1]:.0f}  y {total[2]:.0f}..{total[3]:.0f}"
          f"  → 宽 {total[1]-total[0]:.0f} 高 {total[3]-total[2]:.0f}")

    if not a.apply:
        print("dry-run：加 --apply 才写盘")
        return
    bak = path.with_suffix(path.suffix + ".bak-relayout")
    if not bak.exists():
        shutil.copy2(path, bak)
    path.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"已写盘；备份 {bak.name}")


if __name__ == "__main__":
    main()
