#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 Gerber ZIP 里读「真实设计参数」，用于把用户板和我们的板做量化对照。

只做可复现的解析，不猜：
- 每层统计 aperture（%ADD..%）与 D01 使用次数 → 线宽/焊盘尺寸的实际分布；
- 单位按 %MOMM / %MOIN 换算到 mil；
- 通过 GKO/GM1 或最大坐标估板幅。

用法：
  python tools/compare_gerber_spec.py --zip <gerber.zip> [--zip ...] --label 用户板 --label A板
输出：一份 markdown 表（每层一行）。
"""
from __future__ import annotations

import argparse
import io
import re
import zipfile
from collections import Counter, defaultdict

AD = re.compile(r"%ADD(\d+)([A-Za-z_.$][\w.$]*),([^*%]*)\*%")
MO = re.compile(r"%MO(MM|IN)\*%")
FS = re.compile(r"%FSLAX(\d)(\d)Y(\d)(\d)\*%")
DRAW = re.compile(r"D0?1\*")


def parse_layer(text: str) -> dict:
    unit_mil = 39.3701 if (m := MO.search(text)) and m.group(1) == "MM" else 1.0
    fs = FS.search(text)
    dec = int(fs.group(2)) if fs else 4  # 小数位数
    scale = 10 ** dec
    unit_scale = unit_mil / scale  # 坐标整数 → mil

    ap = {}
    for m in AD.finditer(text):
        code, shape, params = m.group(1), m.group(2)[0], m.group(3)
        nums = []
        for p in params.split("X"):
            p = p.strip()
            if not p:
                continue
            try:
                nums.append(float(p))
            except ValueError:
                nums.append(None)
        # 尺寸字段在 X 之后：C 直径；R/O 宽高；P 外径x孔
        ap[f"D{code}"] = (shape, [n * unit_mil for n in nums if n is not None])

    use = Counter()
    cur = None
    coords = []
    for line in text.splitlines():
        m = re.match(r"^(?:G54)?(D\d+)\*$", line.strip())
        if m:
            cur = m.group(1)
            continue
        if DRAW.search(line) and cur:
            use[cur] += line.count("D01") or 1
        if line.startswith("X") or line.startswith("Y"):
            for v in re.findall(r"[XY](-?\d+)", line):
                coords.append(int(v))

    widths = Counter()
    for code, n in use.items():
        shape, nums = ap.get(code, ("?", []))
        if shape == "C" and nums:
            width = round(nums[0] / 3.93701, 1)  # mil → 0.0254mm? 这里保留 mil→0.1mm
            widths[(round(nums[0], 1), n)] += 1
    return {
        "unit": "mm" if unit_mil != 1.0 else "in",
        "apertures": len(ap),
        "drawn": sum(use.values()),
        "widths_mil": sorted({(w, n) for (w, n) in widths}, reverse=True)[:12],
        "extent_mil": (max(coords) - min(coords)) * unit_scale if coords else None,
    }


def layers_of(z: zipfile.ZipFile) -> dict[str, str]:
    out = {}
    for name in z.namelist():
        if name.endswith("/"):
            continue
        try:
            raw = z.read(name).decode("utf-8", "replace")
        except Exception:  # noqa: BLE001
            continue
        if "%FS" in raw or "%ADD" in raw:
            out[name] = raw
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", action="append", required=True)
    ap.add_argument("--label", action="append", required=True)
    a = ap.parse_args()
    for label, zp in zip(a.label, a.zip):
        print(f"\n## {label}  ({zp})")
        with zipfile.ZipFile(zp) as z:
            for name, text in sorted(layers_of(z).items()):
                info = parse_layer(text)
                ws = ", ".join(f"{w}mil×{n}" for w, n in info["widths_mil"][:6])
                print(
                    f"- `{name}`: 孔径 {info['apertures']} 种 / 绘制 {info['drawn']} 次"
                    f" / 主尺寸 {ws or '—'}"
                )


if __name__ == "__main__":
    main()
