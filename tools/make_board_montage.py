#!/usr/bin/env python3
"""把 12 块板的 pcb.png 拼成 4×3 总览（带板号）。输出 docs/images/boards-12.png，并复制到交付目录。"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
CASES = ["A", "B", "K", "N", "L", "M", "D", "E", "P", "Q", "R", "T"]
CELL = (700, 525)
PAD = 10
HEAD = 34
FONT = None
for fp in ("C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf"):
    if Path(fp).exists():
        FONT = ImageFont.truetype(fp, 22)
        break

def main():
    imgs = []
    for c in CASES:
        p = ROOT / "cases" / c / "out" / "pcb.png"
        if not p.exists():
            raise SystemExit(f"missing {p}")
        im = Image.open(p).convert("RGB")
        im.thumbnail((CELL[0] - 2 * PAD, CELL[1] - HEAD - 2 * PAD), Image.LANCZOS)
        imgs.append((c, im))
    W = CELL[0] * 4 + PAD * 5
    H = CELL[1] * 3 + PAD * 4
    out = Image.new("RGB", (W, H), (14, 18, 26))
    d = ImageDraw.Draw(out)
    for i, (c, im) in enumerate(imgs):
        r, col = divmod(i, 4)
        x = PAD + col * (CELL[0] + PAD)
        y = PAD + r * (CELL[1] + PAD)
        d.text((x + 10, y + 4), c, fill=(240, 240, 245), font=FONT)
        out.paste(im, (x + (CELL[0] - im.width) // 2, y + HEAD + (CELL[1] - HEAD - im.height) // 2))
    dst = ROOT / "docs" / "images" / "boards-12.png"
    out.save(dst, quality=88)
    print("wrote", dst, out.size)
    pub = Path(r"F:\嘉立创比赛\PCB工程\全部板_12块.png")
    if pub.parent.exists():
        out.save(pub, quality=88)
        print("copied", pub)

if __name__ == "__main__":
    main()
