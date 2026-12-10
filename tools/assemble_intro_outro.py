#!/usr/bin/env python3
"""拼接 开场 + 主片 + 片尾（xfade 0.5s + acrossfade），输出 docs/demo/wish2board-demo.mp4。"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TMP = Path(os.environ.get("TEMP", r"C:/Users/ASUS/AppData/Local/Temp"))
INTRO = TMP / "introoutro/clip-intro.mp4"
OUTRO = TMP / "introoutro/clip-outro.mp4"
MAIN = ROOT / "docs/demo/wish2board-demo.mp4"
FINAL = ROOT / "docs/demo/wish2board-demo-joined.mp4"
XF = 0.5


def ffmpeg() -> str:
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def dur(p: Path) -> float:
    out = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(p)],
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    for line in out.splitlines():
        if "Duration:" in line:
            hms = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = hms.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    raise RuntimeError(f"no duration: {p}")


def main() -> int:
    di, dm, do = dur(INTRO), dur(MAIN), dur(OUTRO)
    o1 = di - XF
    o2 = o1 + dm - XF
    total = di + dm + do - 2 * XF
    print(f"intro={di:.2f} main={dm:.2f} outro={do:.2f} -> total={total:.2f} (offsets {o1:.2f}, {o2:.2f})")
    vf = (
        f"[0:v][1:v]xfade=transition=fade:duration={XF}:offset={o1:.3f}[a];"
        f"[a][2:v]xfade=transition=fade:duration={XF}:offset={o2:.3f}[v]"
    )
    af = (
        f"[0:a][1:a]acrossfade=d={XF}:c1=tri:c2=tri[a1];"
        f"[a1][2:a]acrossfade=d={XF}:c1=tri:c2=tri[a]"
    )
    cmd = [
        ffmpeg(), "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(INTRO), "-i", str(MAIN), "-i", str(OUTRO),
        "-filter_complex", vf + ";" + af,
        "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-r", "30", "-c:a", "aac", "-b:a", "160k", "-ac", "1", "-ar", "48000",
        "-movflags", "+faststart",
        str(FINAL),
    ]
    print("ffmpeg ...")
    subprocess.run(cmd, check=True)
    print("wrote", FINAL, f"{FINAL.stat().st_size / 1048576:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
