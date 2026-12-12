#!/usr/bin/env python3
"""把某个器件的引脚短线改成交错长度的“梳状”扇出，减少密脚标签叠字。

只动 wires（引脚端不动，只改标签端沿该脚朝外的方向伸出），不移动器件。
用法：python tools/sch_comb_fan.py --design cases/P/design.json --ref U1 [--base 40 --step 18] [--apply]
"""
from __future__ import annotations
import argparse, json, subprocess, sys
from pathlib import Path

PINS_JS = Path("D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts/pins.js")


def pins_of(out: Path) -> dict:
    r = subprocess.run(["node", str(PINS_JS), "--dir", str(out), "--json"], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(r.stderr[:400])
    m = {}
    for p in json.loads(r.stdout):
        m.setdefault(p["ref"], []).append(p)
    return m


def unit(d) -> tuple[float, float]:
    d = str(d).lower()
    if d in ("l", "left", "180"): return (-1, 0)
    if d in ("r", "right", "0"): return (1, 0)
    if d in ("u", "up", "90", "top"): return (0, 1)
    if d in ("d", "down", "270", "bottom"): return (0, -1)
    return (1, 0)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--design", required=True)
    ap.add_argument("--ref", required=True)
    ap.add_argument("--base", type=float, default=40)
    ap.add_argument("--step", type=float, default=20)  # 保持 10 mil 栅格
    ap.add_argument("--mode", choices=["alt", "ramp"], default="alt")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    dp = Path(a.design); des = json.loads(dp.read_text(encoding="utf-8"))
    pins = pins_of(dp.parent / "out").get(a.ref) or []
    if not pins:
        sys.exit(f"{a.ref}: 取不到引脚")
    wires = des["sch"]["wires"]
    sides: dict[str, list[dict]] = {}
    for p in pins:
        sides.setdefault(str(p["dir"]).lower(), []).append(p)
    changed = 0
    for d, ps in sides.items():
        ux, uy = unit(d)
        # 沿“垂直于出线方向”的坐标排序，使相邻脚长度递增
        ps.sort(key=lambda p: (p["y"] if ux else p["x"]))
        for i, p in enumerate(ps):
            L = a.base + ((i % 2) * a.step if a.mode == "alt" else i * a.step)
            tx, ty = round(p["x"] + ux * L, 2), round(p["y"] + uy * L, 2)
            for w in wires:
                pts = w["points"]
                if len(pts) != 2:
                    continue   # 多段折线不动，避免破坏正交
                if abs(pts[0][0] - p["x"]) <= 0.6 and abs(pts[0][1] - p["y"]) <= 0.6:
                    if [round(pts[1][0], 2), round(pts[1][1], 2)] != [tx, ty]:
                        pts[1] = [tx, ty]; changed += 1
                    break
                if abs(pts[-1][0] - p["x"]) <= 0.6 and abs(pts[-1][1] - p["y"]) <= 0.6:
                    if [round(pts[-2][0], 2), round(pts[-2][1], 2)] != [tx, ty]:
                        pts[-2] = [tx, ty]; changed += 1
                    break
    print(f"{a.ref}: {len(pins)} 脚 / {changed} 条线改长度（base={a.base} step={a.step}）")
    if a.apply:
        dp.write_text(json.dumps(des, ensure_ascii=False, indent=1), encoding="utf-8")
        print("written", dp)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
