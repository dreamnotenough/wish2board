#!/usr/bin/env python3
"""30 秒动效样片：逐帧画出来，再交给 ffmpeg 编码。

为什么不用幻灯片：用户要的是"动起来"，所以每帧都重画——
数字滚动、卡片弹入、闸门依次点亮、板子滑入 + 标注线生长、结尾计数。
没有缩放抖动（上一版 zoompan 的毛病），位移都用缓动函数。
"""
from __future__ import annotations

import math
import os
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H, FPS, SEC = 1920, 1080, 30, 30
N = FPS * SEC
BG = (8, 13, 22)
INK = (238, 244, 250)
DIM = (128, 145, 168)
AMBER = (242, 179, 60)
CYAN = (79, 209, 197)
GREEN = (110, 214, 148)
CARD = (16, 25, 39)
LINE = (30, 44, 64)

FONT_DIRS = [Path("F:/Windows/Fonts"), Path("C:/Windows/Fonts")]
FONT_FILES = {
    "bold": ["msyhbd.ttc", "msyh.ttc", "simhei.ttf"],
    "mono": ["consola.ttf", "cour.ttf"],
}


def font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    for name in FONT_FILES[kind]:
        for d in FONT_DIRS:
            p = d / name
            if p.exists():
                try:
                    return ImageFont.truetype(str(p), size)
                except OSError:
                    continue
    return ImageFont.load_default()


def ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def text(_d, xy, s, f, fill=INK, alpha=1.0):
    """返回一层透明文字，交给 Frame.finish 合成（不做 canvas 内直接绘制，保证顺序可控）。"""
    if alpha <= 0.02:
        return None
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text(xy, s, font=f, fill=tuple(fill) + (int(255 * min(1.0, alpha)),))
    return layer


class Frame:
    def __init__(self):
        self.img = Image.new("RGB", (W, H), BG)
        self.d = ImageDraw.Draw(self.img)
        self.layers: list[Image.Image] = []

    def add(self, layer):
        if layer is not None:
            self.layers.append(layer)

    def finish(self) -> Image.Image:
        out = self.img
        for l in self.layers:
            out = Image.alpha_composite(out.convert("RGBA"), l).convert("RGB")
        return out


def grid(d: ImageDraw.ImageDraw, off: float):
    step = 64
    for x in range(-step, W + step, step):
        d.line([(x + off % step, 0), (x + off % step, H)], fill=(14, 21, 33))
    for y in range(0, H, step):
        d.line([(0, y), (W, y)], fill=(14, 21, 33))


def chrome(fr: Frame, t: float, page: str, pct: int):
    d = fr.d
    d.rectangle([0, 0, W, 64], fill=(11, 18, 30))
    fr.add(text(None, (48, 20), "DREAMEDA · WISHBOARD", font("bold", 22), INK))
    fr.add(text(None, (430, 22), "一句话 / 契约 / .eprj3 / 双 DRC / Gerber", font("bold", 18), DIM))
    fr.add(text(None, (W - 300, 22), f"{page}   {pct:3d}%", font("mono", 20), AMBER))
    # 进度条
    d.rectangle([0, 62, W, 64], fill=(24, 34, 50))
    d.rectangle([0, 62, int(W * t / SEC), 64], fill=AMBER)


def scene_title(fr: Frame, t: float):
    a = ease(t / 0.9)
    dx = int(lerp(-40, 0, a))
    fr.add(text(None, (150 + dx, 300), "把一句话愿望", font("bold", 86), INK, a))
    fr.add(text(None, (150 + dx, 410), "变成能打样的工程", font("bold", 86), AMBER, a))
    b = ease((t - 0.5) / 0.9)
    fr.add(text(None, (152, 545), "DreamEDA 许愿台 · 嘉立创 EDA AI 生态热身赛", font("bold", 30), DIM, b))
    if t > 1.2:
        e = ease((t - 1.2) / 0.6)
        y = lerp(700, 660, e)
        fr.d.rectangle([150, y, 150 + int(760 * e), y + 3], fill=CYAN)


def scene_contract(fr: Frame, t: float):
    fr.add(text(None, (150, 210), "02_ 输入：一句话", font("bold", 58), INK))
    fr.add(text(None, (150, 300), "模型只做「听」：把自然语言翻译成六个字段", font("bold", 32), DIM))
    fields = [("blocks", "usb-c-sink · li-charger · timer-555 · led-driver"),
              ("rails", "VIN 5V · VBAT 4.2V · 3.3V"),
              ("frequency_hz", "1.0"),
              ("max_size_mm", "[60, 40]"),
              ("budget_cny", "15"),
              ("layers", "2")]
    for i, (k, v) in enumerate(fields):
        st = 0.25 + i * 0.22
        e = ease((t - st) / 0.45)
        if e <= 0:
            continue
        y = 400 + i * 92
        x = int(lerp(110, 150, e))
        fr.d.rounded_rectangle([x, y, x + 1180, y + 76], 12, fill=CARD, outline=LINE)
        fr.add(text(None, (x + 24, y + 22), k, font("mono", 26), CYAN, e))
        fr.add(text(None, (x + 330, y + 22), v, font("mono", 24), INK, e))


def scene_gates(fr: Frame, t: float):
    fr.add(text(None, (150, 200), "03_ 五道闸门：不通过就不出图", font("bold", 58), INK))
    gates = ["生成工程", "本地 DRC", "客户端 DRC", "电源核算", "导出制造"]
    for i, g in enumerate(gates):
        st = 0.2 + i * 0.55
        e = ease((t - st) / 0.4)
        x = 150 + i * 330
        col = GREEN if e > 0.6 else (CARD, LINE)
        fr.d.rounded_rectangle([x, 380, x + 280, 560], 14,
                               fill=CARD, outline=(GREEN if e > 0.6 else LINE), width=3)
        fr.add(text(None, (x + 30, 410), g, font("bold", 30), INK, ease((t - st) / 0.3)))
        if e > 0.5:
            fr.add(text(None, (x + 30, 480), "PASS", font("bold", 40), GREEN, ease((t - st - 0.3) / 0.3)))
    done = sum(1 for i in range(5) if t > 0.2 + i * 0.55 + 0.3)
    bar = int(1180 * done / 5)
    fr.d.rectangle([150, 640, 1330, 654], fill=(24, 34, 50))
    fr.d.rectangle([150, 640, 150 + bar, 654], fill=GREEN)


def scene_board(fr: Frame, t: float, board: Path):
    fr.add(text(None, (150, 190), "04_ 产物：能直接下单的文件", font("bold", 58), INK))
    if board.exists():
        img = Image.open(board).convert("RGB")
        iw, ih = img.size
        scale = 640 / ih
        img = img.resize((int(iw * scale), 640))
        e = ease(t / 0.8)
        x = int(lerp(-700, 130, e))
        fg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        fg.paste(img, (x, 300))
        fr.add(fg)
        if t > 0.8:
            g = ease((t - 0.8) / 0.7)
            fr.d.line([(x + img.size[0] + 60, 320), (x + img.size[0] + 60, 320 + int(560 * g))], fill=CYAN, width=4)
            fr.add(text(None, (x + img.size[0] + 90, 330), "Gerber 14 files", font("mono", 26), INK, g))
            fr.add(text(None, (x + img.size[0] + 90, 380), "BOM 1 sheet", font("mono", 26), INK, g))
            fr.add(text(None, (x + img.size[0] + 90, 430), "CPL 8 KB", font("mono", 26), INK, g))
            fr.add(text(None, (x + img.size[0] + 90, 500), "52 pins · 0 error", font("bold", 32), GREEN, g))


def scene_numbers(fr: Frame, t: float):
    fr.add(text(None, (150, 210), "05_ 这一版做到了什么", font("bold", 58), INK))
    items = [("5", "可跑案例", "生成 / 改版 / 拒单 / 四层 / 六层"),
             ("11", "模型实测", "7 家厂商 + 2 个 Agent 宿主"),
             ("2·4·6", "三种层数", "同一套 placement，换层不改设计")]
    for i, (num, label, sub) in enumerate(items):
        st = 0.2 + i * 0.9
        e = ease((t - st) / 0.6)
        if e <= 0:
            continue
        x = 150 + i * 560
        fr.d.rounded_rectangle([x, 330, x + 500, 700], 18, fill=CARD, outline=LINE)
        fr.add(text(None, (x + 40, 380), num, font("bold", 96), AMBER, e))
        fr.add(text(None, (x + 40, 530), label, font("bold", 30), INK, ease((t - st - 0.2) / 0.4)))
        fr.add(text(None, (x + 40, 590), sub, font("bold", 21), DIM, ease((t - st - 0.3) / 0.4)))


def scene_end(fr: Frame, t: float):
    a = ease(t / 0.7)
    fr.add(text(None, (150, 380), "判定不交给模型，交给确定性规则。", font("bold", 70), INK, a))
    b = ease((t - 0.6) / 0.7)
    fr.add(text(None, (152, 500), "github.com/dreamnotenough/wish2board", font("mono", 30), CYAN, b))
    c = ease((t - 1.0) / 0.7)
    fr.add(text(None, (152, 560), "#嘉立创EDA AI生态热身赛", font("mono", 26), DIM, c))


def render(board: Path, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    for i in range(N):
        t = i / FPS
        fr = Frame()
        grid(fr.d, off=-t * 30)
        page, pct = "01/05", 6
        if t < 5.5:
            scene_title(fr, t)
        elif t < 11.5:
            scene_contract(fr, t - 5.5); page, pct = "02/05", 26
        elif t < 17.5:
            scene_gates(fr, t - 11.5); page, pct = "03/05", 48
        elif t < 23.5:
            scene_board(fr, t - 17.5, board); page, pct = "04/05", 68
        elif t < 27.5:
            scene_numbers(fr, t - 23.5); page, pct = "05/05", 86
        else:
            scene_numbers(fr, 4.0)
            overlay = Frame()
            scene_end(overlay, t - 27.5)
            fr.layers.append(overlay.img.convert("RGBA").point(lambda v: v))
            page, pct = "05/05", 100
        chrome(fr, t, page, int(pct * clamp01(t / SEC)))
        fr.finish().save(out_dir / f"f{i:04d}.png")


def encode(frames: Path, out: Path, bgm: Path | None):
    ff = None
    try:
        import imageio_ffmpeg
        ff = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        ff = os.environ.get("FFMPEG") or "ffmpeg"
    cmd = [ff, "-y", "-framerate", str(FPS), "-i", str(frames / "f%04d.png")]
    if bgm and bgm.exists():
        cmd += ["-stream_loop", "-1", "-i", str(bgm)]
        audio = "[1:a]atrim=0:%d,afade=t=in:st=0:d=1.2,afade=t=out:st=%d:d=2.5,volume=0.5[a]" % (SEC, SEC - 2.5)
        cmd += ["-filter_complex", audio, "-map", "0:v", "-map", "[a]", "-c:a", "aac", "-b:a", "128k", "-shortest"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    board = root / "cases" / "A" / "out" / "pcb.png"
    frames = Path(os.environ.get("TEMP", ".")) / "wishboard-motion"
    out = root / "docs" / "demo" / "motion-30s.mp4"
    bgm = Path("C:/Users/ASUS/AppData/Local/Temp/bgm/Cipher2.mp3")
    print(f"board={board} exists={board.exists()}")
    render(board, frames)
    encode(frames, out, bgm)
    print(f"done: {out} {out.stat().st_size/1048576:.2f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
