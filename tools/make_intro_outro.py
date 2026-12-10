#!/usr/bin/env python3
"""Build intro/outro clips (card PNG + TTS + burned caption), then join with main film.

Usage: python tools/make_intro_outro.py --join
"""
from __future__ import annotations
import argparse, asyncio, json, subprocess, hashlib
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
VO = ROOT / "docs/demo/vo"
WORK = Path(r"C:/Users/ASUS/AppData/Local/Temp/introoutro")
SCRIPT = json.loads((VO / "script.json").read_text(encoding="utf-8"))
VOICE = SCRIPT["voice"]
RATE = SCRIPT["rate"]

LINES = {
    "intro": "一句话的愿望，交给它：四分钟，跑完整条链路。",
    "outro": "十二块板与原理图都在仓库，一条命令就能复现，谢谢观看。",
}
CARDS = {"intro": VO / "intro.png", "outro": VO / "outro.png"}


def ffmpeg() -> str:
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def dur(p: Path) -> float:
    out = subprocess.run([ffmpeg(), "-i", str(p)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    for ln in out.stderr.splitlines():
        if "Duration:" in ln:
            hh, mm, ss = ln.split("Duration:")[1].split(",")[0].strip().split(":")
            return int(hh) * 3600 + int(mm) * 60 + float(ss)
    raise SystemExit(f"no duration: {p}")


def font(sz: int):
    for name in ("msyhbd.ttc", "msyh.ttc"):
        try:
            return ImageFont.truetype("C:/Windows/Fonts/" + name, sz)
        except Exception:
            pass
    return ImageFont.load_default()


def compose(key: str, caption: str) -> Path:
    base = Image.open(CARDS[key]).convert("RGB")
    W, H = base.size
    f = font(40)
    d = ImageDraw.Draw(base)
    # split caption to <= 30 chars/line
    lines, cur = [], ""
    for ch in caption:
        if d.textlength(cur + ch, font=f) <= 1620:
            cur += ch
        else:
            lines.append(cur); cur = ch
    if cur:
        lines.append(cur)
    lines = ["".join(lines)]
    y = H - 52
    band = Image.new("RGBA", (W, 84), (5, 8, 14, 170))
    base.paste(Image.alpha_composite(base.crop((0, H - 92, W, H - 8)).convert("RGBA"), band).convert("RGB"), (0, H - 92))
    for i, ln in enumerate(lines):
        cy = y + i * 56
        d.text((W / 2 + 3, cy + 3), ln, font=f, fill=(0, 0, 0), anchor="mm")
        d.text((W / 2, cy), ln, font=f, fill=(245, 248, 252), anchor="mm")
    out = WORK / f"card-{key}.png"
    base.save(out)
    return out


async def _say(text: str, out: Path) -> None:
    import edge_tts
    await edge_tts.Communicate(text, VOICE, rate=RATE).save(str(out))


def synth(key: str) -> Path:
    txt = LINES[key]
    h = hashlib.md5((txt + VOICE + RATE).encode()).hexdigest()[:10]
    mp3 = WORK / f"{key}-{h}.mp3"
    if not mp3.exists():
        asyncio.run(_say(txt, mp3))
    wav = WORK / f"{key}-{h}.wav"
    subprocess.run([ffmpeg(), "-y", "-i", str(mp3), "-af",
                    "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000",
                    "-ac", "1", str(wav)], check=True, capture_output=True)
    return wav


def render(key: str) -> Path:
    card = compose(key, LINES[key])
    voice = synth(key)
    d = dur(voice) + 1.0
    out = WORK / f"clip-{key}.mp4"
    vf = ("scale=2112:1188,zoompan=z='min(zoom+0.00035,1.04)':x='iw/2-(iw/zoom/2)':"
          "y='ih/2-(ih/zoom/2)':d=1:s=1920x1080:fps=30,format=yuv420p")
    subprocess.run([ffmpeg(), "-y", "-loop", "1", "-i", str(card), "-i", str(voice),
                    "-t", f"{d:.3f}", "-vf", vf, "-r", "30",
                    "-af", "adelay=250|250,apad", "-c:v", "libx264", "-crf", "20",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", str(out)],
                   check=True, capture_output=True)
    print(f"{key}: {d:.2f}s -> {out.name}")
    return out


def join(main: Path, intro: Path, outro: Path, dest: Path) -> None:
    fd = dur(intro); md = dur(main); od = dur(outro)
    x = 0.5
    total = fd + md + od - 2 * x
    fc = (f"[0:v][1:v]xfade=transition=fade:duration={x}:offset={fd - x:.3f}[a];"
          f"[a][2:v]xfade=transition=fade:duration={x}:offset={fd + md - 2 * x:.3f}[v];"
          f"[0:a][1:a]acrossfade=d={x}[aa];[aa][2:a]acrossfade=d={x}[aout]")
    subprocess.run([ffmpeg(), "-y", "-i", str(intro), "-i", str(main), "-i", str(outro),
                    "-filter_complex", fc, "-map", "[v]", "-map", "[aout]",
                    "-c:v", "libx264", "-crf", "22", "-preset", "medium",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(dest)],
                   check=True)
    print(f"joined {total:.1f}s -> {dest}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--join", action="store_true")
    ap.add_argument("--main", default=str(ROOT / "docs/demo/wish2board-demo.mp4"))
    args = ap.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    i = render("intro"); o = render("outro")
    if args.join:
        join(Path(args.main), i, o, ROOT / "docs/demo/wish2board-demo.mp4")


if __name__ == "__main__":
    main()
