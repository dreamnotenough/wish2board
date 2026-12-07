#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""成片质检：时长/分辨率/帧率/音轨/响度/黑场 + 接触表。

用法：python tools/qc_video.py [--video docs/demo/wish2board-demo-voiced.mp4]
输出：docs/demo/qc-report.json、docs/demo/contact-sheet.png
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def ffmpeg() -> str:
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def run(args: list[str]) -> str:
    p = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return p.stdout


def probe(video: Path) -> dict:
    out = run([ffmpeg(), "-i", str(video)])
    info = {}
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", out)
    if m:
        h, mi, s = m.groups()
        info["duration_s"] = round(int(h) * 3600 + int(mi) * 60 + float(s), 2)
    v = re.search(r"Video:.*?(\d{2,5})x(\d{2,5}).*?(\d+\.?\d*) fps", out)
    if v:
        info["width"], info["height"] = int(v.group(1)), int(v.group(2))
        info["fps"] = float(v.group(3))
    info["has_audio"] = "Audio:" in out
    a = re.search(r"Audio:\s*(\w+).*?(\d+) Hz, (\w+), (\w+)", out)
    if a:
        info["audio_codec"], info["audio_rate"], info["audio_channels"] = a.group(1), int(a.group(2)), a.group(3)
    return info


def loudness(video: Path) -> dict:
    out = run([ffmpeg(), "-hide_banner", "-i", str(video), "-af",
               "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", out, re.S)
    if not m:
        return {"error": "loudnorm 没输出 JSON"}
    d = json.loads(m.group(0))
    return {k: float(d[k]) for k in ("input_i", "input_tp", "input_lra", "input_thresh")}


def black_segments(video: Path, tmp: Path) -> list[dict]:
    out = run([ffmpeg(), "-hide_banner", "-i", str(video), "-vf",
               "blackdetect=d=0.4:pix_th=0.10", "-an", "-f", "null", "-"])
    segs = []
    for m in re.finditer(r"black_start:([\d.]+) black_end:([\d.]+) black_duration:([\d.]+)", out):
        segs.append({"start": float(m.group(1)), "end": float(m.group(2)),
                     "duration": float(m.group(3))})
    return segs


def contact_sheet(video: Path, dur: float, out: Path, cols: int = 5, rows: int = 2) -> Path:
    from PIL import Image

    n = cols * rows
    tmp = Path(tempfile.mkdtemp(prefix="qc-"))
    shots = []
    for i in range(n):
        t = dur * (i + 0.5) / n
        png = tmp / f"f{i}.png"
        run([ffmpeg(), "-y", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1",
             "-vf", "scale=640:-1", str(png)])
        if png.exists():
            shots.append((t, Image.open(png).convert("RGB")))
    if not shots:
        raise SystemExit("没抽到帧")
    w, h = shots[0][1].size
    sheet = Image.new("RGB", (w * cols, h * rows), (14, 23, 38))
    for i, (_, im) in enumerate(shots):
        sheet.paste(im, ((i % cols) * w, (i // cols) * h))
    sheet.save(out)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", default=str(ROOT / "docs" / "demo" / "wish2board-demo-voiced.mp4"))
    args = ap.parse_args()
    video = Path(args.video)
    if not video.exists():
        raise SystemExit(f"没有文件: {video}")

    info = probe(video)
    info["bytes"] = video.stat().st_size
    info["mb"] = round(info["bytes"] / 1048576, 2)
    if info.get("has_audio"):
        info["loudness"] = loudness(video)
    info["black_segments"] = black_segments(video, Path(tempfile.gettempdir()))

    checks = {
        "1080p": info.get("width") == 1920 and info.get("height") == 1080,
        "时长>=150s": (info.get("duration_s") or 0) >= 150,
        "有音轨": bool(info.get("has_audio")),
        "响度-16±2LUFS": abs((info.get("loudness") or {}).get("input_i", -99) + 16) <= 2,
        "无黑场": len(info["black_segments"]) == 0,
    }
    info["checks"] = checks
    info["pass"] = all(checks.values())

    out_dir = video.parent
    report = out_dir / "qc-report.json"
    report.write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sheet = contact_sheet(video, info.get("duration_s", 0), out_dir / "contact-sheet.png")
    print(json.dumps({"report": str(report), "sheet": str(sheet), "pass": info["pass"],
                      "duration": info.get("duration_s"), "mb": info["mb"],
                      "checks": checks}, ensure_ascii=False, indent=2))
    return 0 if info["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
