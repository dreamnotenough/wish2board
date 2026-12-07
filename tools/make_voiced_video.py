#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把 docs/demo-slides.html 做成带配音与字幕的成片。

流程：无头 Edge 逐页截图 -> edge-tts 逐页配音 -> 按配音时长排片 ->
faster-whisper 转写对齐 -> 烧字幕 + 混音 -> docs/demo/wish2board-demo-voiced.mp4

只依赖本机已有：Edge、imageio-ffmpeg 的 ffmpeg、edge_tts、faster_whisper。
中间文件全部落在系统临时目录，不污染仓库。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SLIDES = ROOT / "docs" / "demo-slides.html"
SCRIPT = ROOT / "docs" / "demo" / "vo" / "script.json"
OUT_DIR = ROOT / "docs" / "demo"
WORK = Path(tempfile.gettempdir()) / "wish2board-vo"

EDGE_CANDIDATES = [
    r"C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
    r"C:/Program Files/Microsoft/Edge/Application/msedge.exe",
]

HIDE_CSS = "<style>.hint,.bar,.foot{display:none!important}</style>"


def ffmpeg() -> str:
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def edge() -> str:
    env = os.environ.get("MSEDGE")
    if env and Path(env).exists():
        return env
    for p in EDGE_CANDIDATES:
        if Path(p).exists():
            return p
    raise SystemExit("没找到 Edge，可用环境变量 MSEDGE 指定 msedge.exe")


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, **kw)


def duration(path: Path) -> float:
    out = run([ffmpeg(), "-i", str(path)]).stdout
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", out)
    if not m:
        raise SystemExit(f"读不出时长: {path}")
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def render_frames(pages: list[dict]) -> dict[str, Path]:
    frames = WORK / "frames"
    frames.mkdir(parents=True, exist_ok=True)
    html = (SLIDES.read_text(encoding="utf-8")
            .replace("</body>", HIDE_CSS + "</body>"))
    # 相对路径在临时目录里会裂图：docs/images 一起搬，../cases 改成绝对 file URL
    img_src = ROOT / "docs" / "images"
    if img_src.is_dir():
        shutil.copytree(img_src, WORK / "images", dirs_exist_ok=True)
    html = html.replace('src="../cases/', f'src="{ROOT.as_uri()}/cases/')
    local = WORK / "slides.html"
    local.write_text(html, encoding="utf-8")
    url = local.as_uri()
    shots = {}
    for i, page in enumerate(pages, start=1):
        png = frames / f"{page['id']}.png"
        if not png.exists() or png.stat().st_mtime < SLIDES.stat().st_mtime:
            run([
                edge(), "--headless=new", "--disable-gpu", "--no-sandbox",
                "--hide-scrollbars", "--window-size=1280,720",
                "--force-device-scale-factor=1.5",
                f"--screenshot={png.as_posix()}",
                "--virtual-time-budget=3500", f"{url}#{i}",
            ], timeout=120)
        if not png.exists():
            raise SystemExit(f"截图失败: {page['id']}")
        shots[page["id"]] = png
    return shots


def synth(pages: list[dict], voice: str, rate: str) -> dict[str, Path]:
    import asyncio

    import edge_tts

    vo = WORK / "vo"
    vo.mkdir(parents=True, exist_ok=True)
    st = SCRIPT.stat().st_mtime
    tracks = {}

    async def one(page: dict) -> None:
        mp3 = vo / f"{page['id']}.mp3"
        if mp3.exists() and mp3.stat().st_mtime >= st and mp3.stat().st_size > 1000:
            tracks[page["id"]] = mp3
            return
        c = edge_tts.Communicate(page["text"], voice, rate=rate)
        await c.save(str(mp3))
        tracks[page["id"]] = mp3

    async def all_pages() -> None:
        for page in pages:
            await one(page)

    asyncio.run(all_pages())
    for page in pages:
        if page["id"] not in tracks:
            raise SystemExit(f"配音失败: {page['id']}")
    return tracks


def build_narration(pages: list[dict], tracks: dict[str, Path], gap: float) -> tuple[Path, list[float], list[float]]:
    ff = ffmpeg()
    gap_mp3 = WORK / "gap.mp3"
    if not gap_mp3.exists():
        run([ff, "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", f"{gap:.2f}",
             "-c:a", "libmp3lame", "-b:a", "48k", str(gap_mp3)])
    gap_len = duration(gap_mp3)

    lines, cursor, starts, durs = [], 0.0, [], []
    for page in pages:
        mp3 = tracks[page["id"]]
        d = duration(mp3)
        starts.append(cursor)
        durs.append(d)
        lines.append(f"file '{mp3.as_posix()}'")
        cursor += d
        lines.append(f"file '{gap_mp3.as_posix()}'")
        cursor += gap_len
    concat = WORK / "audio_list.txt"
    concat.write_text("\n".join(lines) + "\n", encoding="utf-8")
    out = WORK / "narration.mp3"
    run([ff, "-y", "-f", "concat", "-safe", "0", "-i", str(concat), "-c", "copy", str(out)])
    return out, starts, durs


def split_text(text: str, max_len: int = 22) -> list[str]:
    """按标点切成不超过 max_len 的短句，保证一行字幕不挤满屏。"""
    parts = re.split(r"(?<=[，。：；、？！])", text)
    rows: list[str] = []
    cur = ""
    for part in parts:
        part = part.strip()
        if not part:
            continue
        if len(cur) + len(part) <= max_len:
            cur += part
            continue
        if cur:
            rows.append(cur)
        while len(part) > max_len * 1.5:
            rows.append(part[: int(max_len * 1.2)])
            part = part[int(max_len * 1.2):]
        cur = part
    if cur:
        rows.append(cur)
    return [r for r in rows if r]


def build_srt(pages: list[dict], starts: list[float], durs: list[float]) -> Path:
    """直接用旁白文本 + 实测时长排字幕，避免语音识别把专有名词听错。"""
    blocks, n = [], 0
    for i, page in enumerate(pages):
        rows = split_text(page["text"])
        weights = [len(r) for r in rows]
        total_w = sum(weights) or 1
        cursor = starts[i] + 0.15
        span = max(0.6, durs[i] - 0.15)
        for row, w in zip(rows, weights):
            dur = span * w / total_w
            n += 1
            blocks.append(f"{n}\n{ts(cursor)} --> {ts(cursor + dur - 0.04)}\n{row}\n")
            cursor += dur
    srt = WORK / "narration.srt"
    srt.write_text("\n".join(blocks), encoding="utf-8")
    return srt


def to_float32_wav(audio: Path) -> Path:
    """先转成 16k 单声道 wav 并自己解码成 float32，绕开 PyAV 版本不兼容。"""
    import numpy as np

    wav = WORK / "narration16k.wav"
    run([ffmpeg(), "-y", "-i", str(audio), "-ar", "16000", "-ac", "1",
         "-c:a", "pcm_s16le", str(wav)])
    import wave

    with wave.open(str(wav), "rb") as f:
        raw = f.readframes(f.getnframes())
    samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    return samples


def transcribe(audio: Path, model_size: str) -> Path:
    from faster_whisper import WhisperModel

    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    samples = to_float32_wav(audio)
    segments, _ = model.transcribe(samples, language="zh", vad_filter=True,
                                   beam_size=1, condition_on_previous_text=False)
    lines, n = [], 0
    for seg in segments:
        text = seg.text.strip()
        if not text:
            continue
        n += 1
        lines.append(f"{n}\n{ts(seg.start)} --> {ts(seg.end)}\n{text}\n")
    srt = WORK / "narration.srt"
    srt.write_text("\n".join(lines), encoding="utf-8")
    return srt


def ts(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def render_clips(pages: list[dict], shots: dict[str, Path], durs: list[float], gap: float) -> Path:
    ff = ffmpeg()
    clips = WORK / "clips"
    clips.mkdir(parents=True, exist_ok=True)
    lines = []
    for i, page in enumerate(pages):
        hold = round(durs[i] + gap, 3)
        clip = clips / f"{page['id']}.mp4"
        vf = (f"scale=2040:1148:flags=lanczos,"
              f"zoompan=z='min(1+0.00012*on,1.057)':d={int(hold*30)}:"
              f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1920x1080:fps=30,"
              f"drawbox=x=0:y=ih-5:w='iw*t/{hold}':h=5:color=0x4FD1C5@0.85:t=fill,"
              f"format=yuv420p")
        run([ff, "-y", "-loop", "1", "-i", str(shots[page["id"]]), "-vf", vf,
             "-frames:v", str(int(hold * 30)), "-c:v", "libx264", "-preset", "veryfast",
             "-crf", "20", str(clip)])
        lines.append(f"file '{clip.as_posix()}'")
    lst = WORK / "video_list.txt"
    lst.write_text("\n".join(lines) + "\n", encoding="utf-8")
    silent = WORK / "video_only.mp4"
    run([ff, "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(silent)])
    return silent


def mux(silent: Path, narration: Path, srt: Path, out: Path) -> Path:
    ff = ffmpeg()
    total = duration(silent)
    sub = srt.as_posix().replace(":", r"\:")
    style = ("FontName=Microsoft YaHei,FontSize=20,PrimaryColour=&H00FFFFFF,"
             "OutlineColour=&H80000000,BorderStyle=1,Outline=1,Shadow=0,MarginV=34")
    vf = (f"subtitles='{sub}':force_style='{style}',"
          f"fade=t=in:st=0:d=0.6,fade=t=out:st={max(0.0, total - 0.9):.3f}:d=0.9")
    af = "loudnorm=I=-16:TP=-1.5:LRA=11"
    out.parent.mkdir(parents=True, exist_ok=True)
    run([ff, "-y", "-i", str(silent), "-i", str(narration),
         "-vf", vf, "-af", af,
         "-c:v", "libx264", "-preset", "medium", "-crf", "24", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", "-shortest", str(out)])
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--whisper-model", default="small")
    ap.add_argument("--out", default=str(OUT_DIR / "wish2board-demo.mp4"))
    ap.add_argument("--asr-check", action="store_true", help="额外跑一遍 ASR 做复核（慢，默认关）")
    args = ap.parse_args()

    cfg = json.loads(SCRIPT.read_text(encoding="utf-8"))
    pages = cfg["pages"]
    gap = float(cfg.get("gap_s", 0.45))
    WORK.mkdir(parents=True, exist_ok=True)

    print(f"[1/6] 渲染 {len(pages)} 页画面")
    shots = render_frames(pages)
    print("[2/6] 逐页配音", cfg["voice"], cfg["rate"])
    tracks = synth(pages, cfg["voice"], cfg["rate"])
    print("[3/6] 拼旁白音轨")
    narration, starts, durs = build_narration(pages, tracks, gap)
    total = duration(narration)
    print(f"      旁白 {total:.1f}s，{len(pages)} 段")
    print("[4/6] 按旁白文本排字幕")
    srt = build_srt(pages, starts, durs)
    if args.asr_check:
        print("      ASR 复核（只报告，不替换字幕）")
        asr = transcribe(narration, args.whisper_model)
        print(f"      ASR 段数 {len(asr.read_text(encoding='utf-8').splitlines())} 行，见 {asr}")
    print("[5/6] 排片 + 淡入淡出")
    silent = render_clips(pages, shots, durs, gap)
    print("[6/6] 烧字幕 + 混音 + 导出")
    out = mux(silent, narration, srt, Path(args.out))
    print(json.dumps({
        "out": str(out),
        "bytes": out.stat().st_size,
        "duration_s": round(duration(out), 2),
        "narration_s": round(total, 2),
        "pages": [{"id": p["id"], "start": round(starts[i], 2), "speech": round(durs[i], 2)}
                  for i, p in enumerate(pages)],
        "work": str(WORK),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
