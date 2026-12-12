#!/usr/bin/env python3
"""按「每板铺铜配方」统一重铺，避免不同轮次用不同 clear / 缝合间距导致结果漂移。

配方依据：客户端规则 6 mil + 10 mil 栅格的最坏边距 = CLEAR − 7.07 − 1 ≈ CLEAR − 8.1，
所以 CLEAR ≥ 15 才稳；某些板的小封装焊盘（SOT-223 / SOT-23-6）需要按网络额外加余量，
否则 0.0 mil 贴死（Q/R/T 的前科）。

用法:
  python tools/pour_profiles.py [--only A,B] [--apply]
"""
from __future__ import annotations
import argparse, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# case: (clear, stitch, pad_extra, pad_extra_net, margin)
PROFILES = {
    "A": (16, 100, 0, "", 2),
    "B": (16, 100, 0, "", 2),
    "D": (16, 100, 0, "", 2),
    "E": (16, 100, 0, "", 2),
    "K": (16, 100, 0, "", 2),
    "L": (16, 100, 0, "", 2),
    "M": (16, 100, 0, "", 2),
    "N": (16, 100, 0, "", 2),
    "P": (16, 100, 0, "", 2),
    "Q": (20, 100, 0, "V33:20", 4),
    "R": (20, 100, 0, "3V3:20,5V:14", 2),
    "T": (20, 100, 6, "SW:20,V33:20", 2),
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    cases = [c.strip().upper() for c in a.only.split(",") if c.strip()] or list(PROFILES)
    for c in cases:
        clear, stitch, pe, pen, mg = PROFILES[c]
        env = {"DIRS": f"{ROOT / 'cases' / c / 'out'}", "POUR_CLEAR": str(clear),
               "STITCH_SPACING": str(stitch), "PAD_EXTRA": str(pe), "PAD_EXTRA_NET": pen, "STITCH_MARGIN": str(mg)}
        if not a.apply:
            print(f"{c}: clear={clear} stitch={stitch} pad_extra={pe} net={pen or '-'} margin={mg}")
            continue
        import os
        e = dict(os.environ); e.update(env)
        r = subprocess.run(["bash", str(ROOT / "tools" / "repour_all.sh")], env=e,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
        out = (r.stdout or "") + (r.stderr or "")
        line = [l for l in out.splitlines() if "STATUS" in l]
        print(line[-1] if line else f"{c}: 失败（rc={r.returncode}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
