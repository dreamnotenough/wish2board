#!/usr/bin/env python3
"""Compose 12 schematic PNGs into one labelled sheet (4x3)."""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
CASES = ["A", "B", "D", "E", "K", "L", "M", "N", "P", "Q", "R", "T"]
COL, ROW = 4, 3
CELL_W, CELL_H = 900, 560
PAD = 18
HEAD = 30


def font(sz: int):
    for n in ("msyhbd.ttc", "msyh.ttc", "simhei.ttf"):
        try:
            return ImageFont.truetype("C:/Windows/Fonts/" + n, sz)
        except Exception:
            pass
    return ImageFont.load_default()


def meta(c: str) -> str:
    layers = parts = None
    try:
        d = json.loads((ROOT / f"cases/{c}/out/finish-note.json").read_text(encoding="utf-8"))
        layers, parts = d.get("layers"), d.get("parts")
    except Exception:
        pass
    if layers is None or parts is None:
        try:
            d = json.loads((ROOT / f"cases/{c}/design.json").read_text(encoding="utf-8"))
            b = d.get("board") or {}
            if layers is None:
                layers = b.get("layers") or (len((b.get("stackup") or {}).get("copper") or []) or None)
            if parts is None:
                parts = b.get("parts") or len(d.get("parts") or {}) or None
            if parts is None:
                parts = sum(len(x.get("parts") or []) for x in (d.get("blocks") or [])) or None
        except Exception:
            pass
    bits = [c]
    if layers: bits.append(f"{layers} 层")
    if parts: bits.append(f"{parts} 件")
    return " · ".join(bits)


def main() -> None:
    imgs = []
    for c in CASES:
        p = ROOT / f"cases/{c}/out/sch.png"
        im = Image.open(p).convert("RGB")
        im.thumbnail((CELL_W - 2 * PAD, CELL_H - HEAD - 2 * PAD))
        imgs.append((c, im))
    W, H = COL * CELL_W, ROW * CELL_H
    sheet = Image.new("RGB", (W, H), (10, 16, 24))
    d = ImageDraw.Draw(sheet)
    f = font(26)
    for i, (c, im) in enumerate(imgs):
        r, q = divmod(i, COL)
        x0, y0 = q * CELL_W, r * CELL_H
        d.text((x0 + PAD, y0 + 12), meta(c), font=f, fill=(240, 180, 41))
        ox = x0 + (CELL_W - im.width) // 2
        oy = y0 + HEAD + (CELL_H - HEAD - im.height) // 2
        sheet.paste(im, (ox, oy))
        d.rectangle([x0 + 4, y0 + 4, x0 + CELL_W - 5, y0 + CELL_H - 5],
                    outline=(40, 52, 66), width=2)
    out = ROOT / "docs/images/sch-boards-12.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print("wrote", out, sheet.size)
    dst = Path(r"F:/嘉立创比赛/PCB工程/全部原理图_12块.png")
    sheet.save(dst)
    print("copied", dst)


if __name__ == "__main__":
    main()
