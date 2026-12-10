# -*- coding: utf-8 -*-
"""给成片加开场/结束卡（PIL 出图 + ffmpeg 拼接，硬切，不改主片内容）。

用法: python tools/add_bumpers.py --main docs/demo/_main_nofade.mp4 --out docs/demo/wish2board-demo.mp4
主片建议用 VIDEO_FADES=0 渲染（避免切口处黑闪），本脚本负责首尾淡入淡出。
"""
import argparse, pathlib, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parents[1]
WORK = pathlib.Path(__import__("os").environ.get("TEMP", "/tmp")) / "wish2board-bumpers"
FONT = "C:/Windows/Fonts/msyhbd.ttc"
REG = "C:/Windows/Fonts/msyh.ttc"
BG, AMBER, TEAL, WHITE, MUTED = (11, 18, 32), (242, 179, 60), (79, 209, 197), (236, 241, 247), (150, 162, 178)


def card(path: pathlib.Path, blocks, accent_bar=True):
    W, H = 1920, 1080
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    if accent_bar:
        d.rectangle([0, 0, W, 8], fill=AMBER)
    y = 150
    for text, size, color, gap in blocks:
        f = ImageFont.truetype(FONT if size >= 40 else REG, size)
        d.text((150, y), text, font=f, fill=color)
        y += size + gap
    im.save(path)


def clip(ff, image, out, secs, fade_in=0.0, fade_out=0.0):
    vf = "scale=2016:1134,crop=1920:1080"
    if fade_in: vf += f",fade=t=in:st=0:d={fade_in}"
    if fade_out: vf += f",fade=t=out:st={secs - fade_out:.3f}:d={fade_out}"
    subprocess.run([ff, "-y", "-loop", "1", "-t", f"{secs}", "-i", str(image),
                    "-f", "lavfi", "-t", f"{secs}", "-i", "anullsrc=r=48000:cl=mono",
                    "-vf", vf, "-r", "30", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-shortest", str(out)],
                   check=True, capture_output=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--main", default=str(ROOT / "docs/demo/_main_nofade.mp4"))
    ap.add_argument("--out", default=str(ROOT / "docs/demo/wish2board-demo.mp4"))
    ap.add_argument("--intro", type=float, default=2.6)
    ap.add_argument("--outro", type=float, default=3.2)
    a = ap.parse_args()
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    WORK.mkdir(parents=True, exist_ok=True)

    card(WORK / "intro.png", [
        ("嘉立创 EDA AI 生态热身赛 · AI AGENT 赛道", 40, TEAL, 46),
        ("DreamEDA 许愿台", 128, WHITE, 30),
        ("把一句愿望，变成能打样的工程", 64, AMBER, 44),
        ("愿望 → 契约 → .eprj3 → 双道 DRC → Gerber / BOM", 36, MUTED, 30),
        ("全程真机执行，画面里每个数字都能在仓库里点开核对", 32, MUTED, 0),
    ])
    card(WORK / "outro.png", [
        ("谢谢观看", 96, WHITE, 50),
        ("GitHub 仓库　　github.com/dreamnotenough/wish2board", 40, WHITE, 26),
        ("在线展厅　　　37ogpuyyp8kixvzb7ga.traesite.cn/contest/", 40, WHITE, 26),
        ("一条命令复现　python agent/selftest.py → 49/49", 40, AMBER, 46),
        ("#嘉立创EDA AI生态热身赛　#嘉立创EDA CLI API　#AI硬件开发工具生态热身赛", 30, TEAL, 0),
    ])
    clip(ff, WORK / "intro.png", WORK / "intro.mp4", a.intro, fade_in=0.45)
    clip(ff, WORK / "outro.png", WORK / "outro.mp4", a.outro, fade_out=0.30)
    out = pathlib.Path(a.out)
    subprocess.run([ff, "-y", "-i", str(WORK / "intro.mp4"), "-i", a.main, "-i", str(WORK / "outro.mp4"),
                    "-filter_complex", "[0:v][0:a][1:v][1:a][2:v][2:a]concat=n=3:v=1:a=1[v][a]",
                    "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "23",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
                    str(out)], check=True, capture_output=True)
    print("bumpers ok:", out, out.stat().st_size)
    return 0


if __name__ == "__main__":
    sys.exit(main())
