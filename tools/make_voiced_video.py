#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把 docs/demo-slides.html 做成带配音、字幕、转场与背景音的成片。

流程：
  1. 无头 Edge（2x 超采样）逐页截图
  2. edge-tts 逐页配音
  3. 排时间轴：每页 H = max(配音 + 间隔 + 转场重叠, 17s)，页间 xfade 转场
  4. 音频：每页配音按页起点 adelay 后混音，加低频垫底与转场 whoosh
  5. 字幕：按旁白文本 + 实测时长切句，烧进画面
  6. 响度归一 + 编码

只依赖本机已有：Edge、imageio-ffmpeg、edge_tts、numpy。中间文件全在系统临时目录。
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
import wave
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parent.parent
SLIDES = ROOT / "docs" / "demo-slides.html"
SCRIPT = ROOT / "docs" / "demo" / "vo" / "script.json"
OUT_DIR = ROOT / "docs" / "demo"
WORK = Path(tempfile.gettempdir()) / "wish2board-vo"

EDGE_CANDIDATES = [
    r"C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
    r"C:/Program Files/Microsoft/Edge/Application/msedge.exe",
]

BGM = Path(os.environ.get("WISHBOARD_BGM", r"C:/Users/ASUS/AppData/Local/Temp/bgm/Cipher2.mp3"))
HIDE_CSS = "<style>.hint,.bar,.foot{display:none!important}</style>"
NAV_HTML = """<style>
#w2b-brand{position:fixed;left:26px;top:18px;z-index:99;font:600 20px/1.2 "Microsoft YaHei";color:#8FB3D9;letter-spacing:.5px}
#w2b-brand i{display:inline-block;width:8px;height:20px;background:#4FD1C5;margin-right:8px;vertical-align:-3px;border-radius:2px}
#w2b-nav{position:fixed;right:26px;top:16px;z-index:99;display:flex;gap:22px;font:500 17px/1 "Microsoft YaHei";color:#7F93AD}
#w2b-nav b{color:#E9F1FA;font-weight:700;border-bottom:3px solid #4FD1C5;padding-bottom:6px}
#w2b-tag{position:fixed;left:26px;top:64px;z-index:99;font:600 16px/1 "Microsoft YaHei";color:#9CC0E4;background:rgba(13,22,35,.55);border:1px solid rgba(79,209,197,.45);border-radius:999px;padding:9px 16px}
</style><div id="w2b-brand"><i></i>DreamEDA · AI Agent 赛道</div><div id="w2b-nav"></div><script>(function(){var NAV=["开场","问题","输入","契约","生成","改版","拒单","多模型","仓库","证据","怎么看","边界"];var MAP=[0,1,2,3,4,4,5,6,7,7,8,9,10,11,11];function paint(){var h=(location.hash||"#1");var i=parseInt(h.replace(/[^0-9]/g,""),10);if(isNaN(i))i=1;var a=MAP[Math.max(0,Math.min(MAP.length-1,i-1))]||0;var box=document.getElementById("w2b-nav");if(!box)return;box.innerHTML=NAV.map(function(n,k){return k===a?"<b>"+n+"</b>":"<span>"+n+"</span>"}).join("");}window.addEventListener("load",paint);window.addEventListener("hashchange",paint);var tg=document.getElementById("w2b-tag");if(tg)tg.style.display=(i===15?"none":"block");paint();})();</script>"""


# 转场：按顺序循环，0.55s；只用不会让文字抖动的类型（无缩放）
# 转场按「同一类型不连用」排：柔推 / 擦除 / 圆形展开 / 上滑 / 像素化 / 径向 /
# 左右平滑推 / 横向切片。ffmpeg 的 xfade 有 50+ 种，这里只挑肉眼舒服、对静态
# 图不糊的几种；整条片子里每种出现 1–2 次，避免重复感。
TRANSITIONS = [
    "smoothleft", "circleopen", "fade", "smoothup", "wiperight", "pixelize",
    "slideup", "radial", "smoothright", "hlslice", "circleclose", "slideleft",
    "diagtl", "horzopen", "vertopen", "wipetl", "wipedown", "hbl",
    "diagbr", "vertclose", "wipeup", "fadeblack", "slideright", "horzclose",
    "vbl", "wipetr", "fadewhite", "distance", "rectcrop",
    "squeezev", "squeezeh", "zoomin", "fadegrays", "dissolve",
]

# 大章节卡：第 1/3/5/7/9/12 页在开头 2.4 s 叠一张滑入的章节条
CHAPTERS = {
    1: ("01", "问题"),
    3: ("02", "输入"),
    5: ("03", "生成"),
    7: ("04", "改版"),
    9: ("05", "多模型"),
    12: ("06", "怎么看"),
}


def _chapter_card(path, num: str, name: str):
    """章节卡：左上角半透明底条 + 序号 + 章节名（PIL 渲染，避免 drawtext 字体回退）。"""
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1920, 1080
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    fl = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 92)
    fs = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 40)
    x, y = int(W * 0.695), int(H * 0.105)
    d.rounded_rectangle([x - 26, y - 18, x + 400, y + 104], radius=14, fill=(10, 16, 26, 190))
    d.text((x, y), num, font=fl, fill=(242, 179, 60, 245))
    d.text((x + 128, y + 34), name, font=fs, fill=(230, 237, 245, 245))
    d.rectangle([x, y + 96, x + 128, y + 99], fill=(79, 209, 197, 240))
    img.save(path)


def chapter_filter(idx: int) -> str:
    """章节卡：滑入 + 淡出。ffmpeg 的 drawtext/表达式里参数用逗号分隔，
    所有函数参数里的逗号必须转义成 \\, 否则整段 filter 会被切碎（之前章节卡不显示就是这个原因）。"""
    if idx not in CHAPTERS:
        return ""
    return ""  # 章节卡改为叠加预渲染 PNG（见 _chapter_card / build_clips）


XFADE = 0.55
LEAD = 0.28  # 每页配音相对画面起点延后一点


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
    kw.setdefault("encoding", "utf-8")
    kw.setdefault("errors", "replace")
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
    html = (SLIDES.read_text(encoding="utf-8").replace("</body>", HIDE_CSS + NAV_HTML + "</body>"))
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
                "--force-device-scale-factor=2",
                f"--screenshot={png.as_posix()}",
                "--virtual-time-budget=3500", f"{url}#{i}",
            ], timeout=120)
        if not png.exists():
            raise SystemExit(f"截图失败: {page['id']}")
        shots[page["id"]] = png
    return shots



# 朗读用替换：画面/字幕保留原样，只改送进 TTS 的文本
# 规则来自实际听感问题：数字连读、英文缩写、带连字符的型号
TTS_FIX = [
    ("Type-C", "泰普 C"),
    ("USB-C", "USB C"),
    ("NE555", "N E 五五五"),
    ("555", "五五五"),
    ("DRC", "D R C"),
    ("BOM", "B O M"),
    ("CPL", "C P L"),
    ("LCSC", "L C S C"),
    ("eprj3", "E P R J 三"),
    ("PCB", "P C B"),
    ("datasets", "数据集"),
    ("Gerber", "杰伯"),
    ("EDA", "E D A"),
    ("PD", "P D"),
    ("16P", "十六 P"),
    ("45°", "四十五度"),
    ("XH2.54", "X H 二点五四"),
    ("TP4056", "T P 四零五六"),
    ("TP1", "T P 一"),
    ("0.5Hz", "零点五赫兹"),
    ("1Hz", "一赫兹"),
    ("1 Hz", "一赫兹"),
    ("Hz", "赫兹"),
    ("R8", "R 八"),
    ("R1", "R 一"),
    ("C5", "C 五"),
    ("C1", "C 一"),
    ("J2", "J 二"),
    ("J1", "J 一"),
    ("TP2", "T P 二"),
    ("U2", "U 二"),
    ("U1", "U 一"),
    ("U3", "U 三"),
    ("Q1", "Q 一"),
    ("AMS1117", "A M S 一一一七"),
    ("MP1584", "M P 一五八四"),
    ("DCDC", "D C D C"),
    ("3V3", "三 V 三"),
    ("5V", "五 V"),
    ("12V", "十二 V"),
    ("VIN", "V I N"),
    ("VBAT", "V BAT"),
    ("VCC", "V C C"),
    ("VBUS", "V BUS"),
    ("VOUT", "V OUT"),
    ("GND", "G N D"),
    ("VU", "V U"),
    ("A/B/D/E/K/L/M/N/P/Q/R/T", "十二块板"),
    ("GitHub", "GitHub"),
    ("Agent", "Agent"),
]


def tts_text(text: str) -> str:
    for a, b in TTS_FIX:
        text = text.replace(a, b)
    return text

def synth_kokoro(pages: list[dict]) -> dict[str, Path]:
    """用本机 Kokoro-82M（Apache-2.0）合成；KOKORO_PY 指向装有 torch/kokoro 的 venv python。"""
    import json as _json, os, subprocess as _sp
    py = os.environ.get("KOKORO_PY")
    if not py:
        raise SystemExit("KOKORO_PY 未设置（指向 kokoro venv 的 python.exe）")
    vo = WORK / "vo"; vo.mkdir(parents=True, exist_ok=True)
    voice = os.environ.get("KOKORO_VOICE", "zf_xiaoxiao")
    jobs = [{"id": p["id"], "text": p.get("say") or tts_text(p["text"])} for p in pages]
    jf = WORK / "kokoro-jobs.json"; jf.write_text(_json.dumps(jobs, ensure_ascii=False), encoding="utf-8")
    out = _sp.run([py, str(ROOT / "tools" / "kokoro_synth.py"), "--jobs", str(jf), "--out", str(vo),
                   "--voice", voice], capture_output=True, text=True, cwd=str(ROOT))
    if out.returncode != 0:
        raise SystemExit(f"kokoro 失败: {out.stderr[-800:]}")
    m = _json.loads(out.stdout.strip().splitlines()[-1])
    print(f"[kokoro] {len(m)} 页，voice={voice}")
    return {k: Path(v) for k, v in m.items()}


def synth(pages: list[dict], voice: str, rate: str) -> dict[str, Path]:
    if os.environ.get("KOKORO_PY"):
        return synth_kokoro(pages)
    import asyncio

    import edge_tts

    vo = WORK / "vo"
    vo.mkdir(parents=True, exist_ok=True)
    st = SCRIPT.stat().st_mtime
    tracks: dict[str, Path] = {}

    async def one(page: dict) -> None:
        import hashlib
        tag = hashlib.md5(tts_text(page["text"]).encode("utf-8")).hexdigest()[:8]
        mp3 = vo / f"{page['id']}-{tag}.mp3"
        if not (mp3.exists() and mp3.stat().st_mtime >= st and mp3.stat().st_size > 1000):
            await edge_tts.Communicate(tts_text(page["text"]), voice, rate=rate).save(str(mp3))
        tracks[page["id"]] = mp3

    async def all_pages() -> None:
        for page in pages:
            await one(page)

    asyncio.run(all_pages())
    for page in pages:
        if page["id"] not in tracks:
            raise SystemExit(f"配音失败: {page['id']}")
    return tracks



def normalize_voice(tracks: dict[str, Path]) -> dict[str, Path]:
    """把每页配音统一到 -18 LUFS（静态增益），并转成 48k wav。

    TTS 每页的原始电平差得很远（实测 -24 ~ -18 dB），直接混音会出现
    「这一页很响、下一页很轻」。这里逐页测一次再补固定增益。
    """
    ff = ffmpeg()
    out: dict[str, Path] = {}
    for pid, mp3 in tracks.items():
        wav = WORK / "vo" / f"{pid}.wav"
        meas = run([ff, "-hide_banner", "-i", str(mp3), "-af",
                    "loudnorm=I=-18:TP=-2:print_format=json", "-f", "null", "-"]).stdout
        m = re.search(r'"input_i"\s*:\s*"(-?[0-9.]+)"', meas)
        gain = (-18.0 - float(m.group(1))) if m else 6.0
        gain = max(-6.0, min(18.0, gain))
        run([ff, "-y", "-i", str(mp3), "-af",
             f"volume={gain:.2f}dB,alimiter=limit=0.9", "-ar", "48000", "-ac", "1",
             "-c:a", "pcm_s16le", str(wav)])
        out[pid] = wav
    return out


def layout(durs: list[float], gap: float) -> tuple[list[float], list[float], float]:
    """返回每页起点、每页画面长度、总时长。页与页之间重叠 XFADE。"""
    starts, holds = [], []
    cur = 0.0
    for i, d in enumerate(durs):
        hold = round(max(d + gap + (XFADE if i < len(durs) - 1 else 0.0), 17.0), 3)
        starts.append(round(cur, 3))
        holds.append(hold)
        cur = cur + hold - (XFADE if i < len(durs) - 1 else 0.0)
    return starts, holds, round(cur, 3)


def write_wav(path: Path, samples, rate: int = 48000) -> None:
    import numpy as np

    x = np.clip(samples, -1.0, 1.0)
    data = (x * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(data.tobytes())


def wav_read(path: Path, rate: int):
    import numpy as np

    # 二进制输出必须单独跑，不能走 run()（它会按文本解码）
    import subprocess

    proc = subprocess.run([ffmpeg(), "-v", "quiet", "-i", str(path), "-f", "f32le",
                           "-acodec", "pcm_f32le", "-ac", "1", "-ar", str(rate), "-"],
                          stdout=subprocess.PIPE, check=True)
    return np.frombuffer(proc.stdout, dtype=np.float32).copy()


def make_bgm(total: float, rate: int = 48000) -> Path:
    """背景音乐：CC BY 的曲子循环铺底，循环点做 2 s 交叉淡化，首尾淡入淡出。

    旧版是三个正弦叠出来的「嗡鸣」，被用户点名要换掉。这里改成真实音乐，
    并在 loop 处 overlap-add，避免接缝处出现咔哒声。
    """
    import numpy as np

    ff = ffmpeg()
    src = WORK / "bgm_src.wav"
    if not src.exists():
        run([ff, "-y", "-i", str(BGM), "-ac", "1", "-ar", str(rate),
             "-c:a", "pcm_s16le", str(src)])
    raw = wav_read(src, rate)
    n = raw.size
    xf = int(2.0 * rate)
    # 首尾交叉：把尾巴 fade-out 后叠到开头，得到可无缝循环的一段
    if n > 2 * xf:
        head = raw[:xf] * np.linspace(0, 1, xf, dtype=np.float32)
        loop = raw[: n - xf].copy()
        loop[:xf] += raw[n - xf:] * np.linspace(1, 0, xf, dtype=np.float32)
    else:
        loop = raw
    reps = int(np.ceil(total / (loop.size / rate))) + 1
    sig = np.tile(loop, reps)[: int(total * rate)].astype(np.float32)
    fade_in = int(2.0 * rate)
    fade_out = int(3.0 * rate)
    sig[:fade_in] *= np.linspace(0, 1, fade_in, dtype=np.float32)
    sig[-fade_out:] *= np.linspace(1, 0, fade_out, dtype=np.float32)
    peak = float(np.max(np.abs(sig))) or 1.0
    sig = sig / peak * 0.30
    out = WORK / "bgm.wav"
    write_wav(out, sig, rate)
    return out


def make_whoosh(total: float, at: list[float], rate: int = 48000) -> Path:
    """转场 whoosh：带包络的带通噪声，短促、很轻。"""
    import numpy as np

    n = int(total * rate)
    out = np.zeros(n)
    rng = np.random.default_rng(7)
    dur = 0.42
    m = int(dur * rate)
    tt = np.arange(m) / rate
    env = np.exp(-((tt - 0.16) ** 2) / (2 * 0.075 ** 2))
    base = rng.normal(0, 1, m) * env
    # 简易带通：差分去低频 + 简单平滑去极高频
    base = np.diff(base, prepend=0.0)
    kernel = np.ones(6) / 6.0
    base = np.convolve(base, kernel, mode="same")
    for s in at:
        i = int(s * rate)
        if 0 <= i < n - m:
            out[i:i + m] += base * 0.12
    write_wav(WORK / "whoosh.wav", out, rate)
    return WORK / "whoosh.wav"


def make_impact(total: float, at: list[float], rate: int = 48000) -> Path:
    """低频落板音：55 Hz 正弦 + 快速衰减，用来给开场和「拒单」那一下加重量。"""
    import numpy as np

    n = int(total * rate)
    out = np.zeros(n, dtype=np.float32)
    for t0 in at:
        i0 = int(t0 * rate)
        if i0 >= n:
            continue
        dur = int(0.45 * rate)
        t = np.arange(dur, dtype=np.float32) / rate
        env = np.exp(-t * 9.0) * (1.0 - np.exp(-t * 120.0))
        wave = (0.85 * np.sin(2 * np.pi * 55 * t) + 0.15 * np.sin(2 * np.pi * 110 * t)) * env
        end = min(n, i0 + dur)
        out[i0:end] += 0.18 * wave[: end - i0]
    write_wav(WORK / "impact.wav", out, rate)
    return WORK / "impact.wav"



def make_ticks(total: float, at: list[float], rate: int = 48000) -> Path:
    """章节切换的一下轻 tick（2.6 kHz 短正弦 + 噪声微尘）。"""
    import numpy as np

    n = int(total * rate)
    out = np.zeros(n, dtype=np.float32)
    rng = np.random.default_rng(11)
    for t0 in at:
        i0 = int(t0 * rate)
        if i0 >= n:
            continue
        dur = int(0.09 * rate)
        t = np.arange(dur, dtype=np.float32) / rate
        env = np.exp(-t * 60.0)
        tone = 0.6 * np.sin(2 * np.pi * 2600 * t) + 0.25 * np.sin(2 * np.pi * 1300 * t)
        dust = rng.normal(0, 0.25, dur)
        w = (tone + dust) * env
        end = min(n, i0 + dur)
        out[i0:end] += 0.16 * w[: end - i0]
    write_wav(WORK / "tick.wav", out, rate)
    return WORK / "tick.wav"


def make_ding(total: float, at: list[float], rate: int = 48000) -> Path:
    """收尾提示音：两个泛音 + 长衰减。"""
    import numpy as np

    n = int(total * rate)
    out = np.zeros(n, dtype=np.float32)
    for t0 in at:
        i0 = int(t0 * rate)
        if i0 >= n:
            continue
        dur = int(1.2 * rate)
        t = np.arange(dur, dtype=np.float32) / rate
        env = np.exp(-t * 4.2)
        w = (0.55 * np.sin(2 * np.pi * 880 * t) + 0.3 * np.sin(2 * np.pi * 1320 * t)
             + 0.15 * np.sin(2 * np.pi * 1760 * t)) * env
        end = min(n, i0 + dur)
        out[i0:end] += 0.12 * w[: end - i0]
    write_wav(WORK / "ding.wav", out, rate)
    return WORK / "ding.wav"


def build_audio(pages: list[dict], tracks: dict[str, Path], starts: list[float],
                durs: list[float], total: float) -> Path:
    ff = ffmpeg()
    if BGM.exists():
        bgm = make_bgm(total)
    else:
        print(f"      [warn] 没找到背景音乐 {BGM}，本次只出人声（设 WISHBOARD_BGM 可指定）")
        bgm = None
    whoosh = make_whoosh(total, [s - 0.12 for s in starts[1:]])
    refusal_at = next((starts[i] for i, pg in enumerate(pages) if "拒单" in pg.get("title", "")), None)
    # 卡点只放三处：开场、拒单页、结论页（用户反馈「特效太少」但不滥用）
    beat = [0.05]
    if refusal_at:
        beat.append(refusal_at)
    beat.append(round(starts[-1] + 0.3, 2))
    impact = make_impact(total, beat)
    inputs: list[str] = []
    filters: list[str] = []
    labels: list[str] = []
    for i, page in enumerate(pages):
        inputs += ["-i", str(tracks[page["id"]])]
        ms = int((starts[i] + LEAD) * 1000)
        filters.append(f"[{i}:a]adelay={ms}|{ms},volume=1.0[a{i}]")
        labels.append(f"[a{i}]")
    k = len(pages)
    if bgm is not None:
        inputs += ["-i", str(bgm)]
    base = k + (1 if bgm is not None else 0)
    inputs += ["-i", str(whoosh)]
    filters.append(f"[{base}:a]volume=0.55[wh]")
    inputs += ["-i", str(impact)]
    filters.append(f"[{base + 1}:a]volume=0.9[im]")
    tick_at = [starts[i] + 0.02 for i in sorted(CHAPTERS)]
    ding_at = [starts[-1] + 0.5]
    inputs += ["-i", str(make_ticks(total, tick_at))]
    filters.append(f"[{base + 2}:a]volume=0.9[tk]")
    inputs += ["-i", str(make_ding(total, ding_at))]
    filters.append(f"[{base + 3}:a]volume=1.0[dg]")
    # 人声先过一遍高通 + 轻压缩，去掉 TTS 的干硬感
    filters.append("".join(labels) + f"amix=inputs={k}:normalize=0,"
                   "highpass=f=95,acompressor=threshold=0.06:ratio=3:attack=8:release=180,"
                   "volume=1.25[voice]")
    # BGM 用 voice 做 sidechain：说话时自动压 6 dB，句间回弹
    filters.append(f"[voice]asplit=2[vmain][vkey]")
    if bgm is not None:
        filters.append(f"[{k}:a]volume=0.20[bgmin]")
        filters.append("[bgmin][vkey]sidechaincompress=threshold=0.015:ratio=6:attack=20:release=380[bgmd]")
        filters.append("[bgmd][vmain][wh][im][tk][dg]amix=inputs=6:normalize=0:dropout_transition=0[mixed]")
    else:
        filters.append("[vmain][wh][im][tk][dg]amix=inputs=5:normalize=0:dropout_transition=0[mixed]")
    filters.append("[mixed]alimiter=limit=0.95[out]")
    out = WORK / "narration_mix.wav"
    run([ff, "-y", *inputs, "-filter_complex", ";".join(filters),
         "-map", "[out]", "-t", f"{total:.3f}", "-ar", "48000", "-ac", "1",
         "-c:a", "pcm_s16le", str(out)])
    # 整段做一次「静态增益」到 -16 LUFS：不用单遍 loudnorm，
    # 它是动态压缩，会把句间空档里的 BGM 也抬起来，人声与底噪就分不开了。
    meas = run([ff, "-hide_banner", "-i", str(out), "-af",
                "loudnorm=I=-16:TP=-1.5:print_format=json", "-f", "null", "-"]).stdout
    m = re.search(r'"input_i"\s*:\s*"(-?[0-9.]+)"', meas)
    gain = -16.0 - float(m.group(1)) if m else 0.0
    gain = max(-12.0, min(12.0, gain))
    fixed = WORK / "narration_mix_g.wav"
    run([ff, "-y", "-i", str(out), "-af",
         f"volume={gain:.2f}dB,alimiter=limit=0.94", "-ar", "48000", "-ac", "1",
         "-c:a", "pcm_s16le", str(fixed)])
    print(f"      响度对齐：{m.group(1) if m else '?'} LUFS → 静态增益 {gain:+.1f} dB")
    return fixed


def split_text(text: str, max_len: int = 22) -> list[str]:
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


def ts(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_srt(pages: list[dict], starts: list[float], durs: list[float]) -> Path:
    blocks, n = [], 0
    for i, page in enumerate(pages):
        rows = split_text(page["text"])
        weights = [len(r) for r in rows]
        total_w = sum(weights) or 1
        cursor = starts[i] + LEAD + 0.15
        span = max(0.6, durs[i] - 0.15)
        for row, w in zip(rows, weights):
            dur = span * w / total_w
            n += 1
            blocks.append(f"{n}\n{ts(cursor)} --> {ts(cursor + dur - 0.05)}\n{row}\n")
            cursor += dur
    srt = WORK / "narration.srt"
    srt.write_text("\n".join(blocks), encoding="utf-8")
    return srt



HIGHLIGHT_RE = re.compile(r"([0-9]+(?:\.[0-9]+)?(?:\s?(?:s|ms|Hz|KB|B|MB|mil|mm|元|层|条|针|段|个|套))?|[A-Za-z][A-Za-z0-9\-_.]{1,})")


def build_ass(pages: list[dict], starts: list[float], durs: list[float]) -> Path:
    """生成 .ass：把数字与英文词染成琥珀色，其余保持白色。"""
    head = (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\n"
        "WrapStyle: 2\nScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: Def,Microsoft YaHei,68,&H00FFFFFF,&H00FFFFFF,&H00201810,&HA8000000,"
        "-1,0,0,0,100,100,0,0,3,1,0,2,80,80,40,1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    rows, n = [], 0
    for i, page in enumerate(pages):
        lines = split_text(page["text"])
        weights = [len(r) for r in lines]
        total_w = sum(weights) or 1
        cursor = starts[i] + LEAD + 0.15
        span = max(0.6, durs[i] - 0.15)
        for line, w in zip(lines, weights):
            dur = span * w / total_w
            hi = HIGHLIGHT_RE.sub(lambda m: r"{\c&H3CB3F2&}" + m.group(1) + r"{\c&HFFFFFF&}", line)
            rows.append(
                f"Dialogue: 0,{ass_ts(cursor)},{ass_ts(cursor + dur - 0.05)},Def,,0,0,0,,{{\\fad(140,140)}}{hi}"
            )
            cursor += dur
            n += 1
    out = WORK / "narration.ass"
    out.write_text(head + "\n".join(rows) + "\n", encoding="utf-8")
    return out


def ass_ts(t: float) -> str:
    h = int(t // 3600)
    m = int(t % 3600 // 60)
    s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"



SECTIONS = [
    "开场", "问题", "输入", "契约", "生成", "产物", "改版", "拒单",
    "多模型", "仓库", "证据", "怎么看", "边界",
]


def badge_filter(idx: int, total: int) -> str:
    name = SECTIONS[idx] if idx < len(SECTIONS) else ""
    text = f"{idx + 1:02d}/{total:02d} · {name}"
    font = "C\\:/Windows/Fonts/msyh.ttc"
    return (
        f"drawtext=fontfile='{font}':text='{text}':x=w-tw-26:y=100:"
        f"fontsize=26:fontcolor=0x7F93AD@0.85"
    )

def motion_filter(idx: int, hold: float) -> str:
    """漂浮运镜：整页缩到 94% 放进更大的画布，再平移裁回来。

    关键约束：页面（2714x1526）永远小于裁框（2880x1620），所以不管怎么移，
    页面四边都在画面内——只用位移制造运动，**不做缩放**，从根上避免裁字。
    """
    h = max(hold, 0.1)
    DX, DY = 60, 18
    kind = idx % 4
    if kind == 0:      # 上浮
        dx, dy = 0, f"{DY}*(1-2*min(t/{h:.3f},1))"
    elif kind == 1:    # 下沉
        dx, dy = 0, f"{DY}*(2*min(t/{h:.3f},1)-1)"
    elif kind == 2:    # 右漂
        dx, dy = f"{DX}*(1-2*min(t/{h:.3f},1))", 0
    else:              # 左漂
        dx, dy = f"{DX}*(2*min(t/{h:.3f},1)-1)", 0
    settle = "eq=brightness='0.030*max(0,1-t/0.32)':eval=frame,"
    return ("scale=2714:1526:flags=lanczos,pad=3200:1800:243:137:color=0x0A0F17,"
            f"crop=w=2880:h=1620:x='(iw-ow)/2+({dx})':y='(ih-oh)/2+({dy})',"
            "scale=1920:1080:flags=lanczos," + settle + "format=yuv420p")


def render_clips(pages: list[dict], shots: dict[str, Path], holds: list[float]) -> Path:
    ff = ffmpeg()
    clips = WORK / "clips"
    clips.mkdir(parents=True, exist_ok=True)
    cards = WORK / "cards"
    cards.mkdir(parents=True, exist_ok=True)
    for i, page in enumerate(pages):
        hold = holds[i]
        tail = (0.85) if i < len(pages) - 1 else 0.0
        clip = clips / f"{page['id']}.mp4"
        n_pages = len(pages)
        seg = 1920 / n_pages
        bars = []
        for k in range(n_pages):
            color = "0xF2B33C" if k == i else "0x1B2A3E"
            bars.append(f"drawbox=x={k * seg:.1f}:y=0:w={seg - 5:.1f}:h=5:color={color}@0.95:t=fill")
        bars.append(
            f"drawbox=x={i * seg:.1f}:y=0:w='({seg - 5:.1f})*min(t/{hold:.3f},1)':h=5:"
            f"color=0x4FD1C5@0.95:t=fill"
        )
        base = (f"fps=30,{motion_filter(i, hold)},setsar=1,{badge_filter(i, n_pages)},"
                + ",".join(bars) + ","
                + f"drawbox=x=0:y=ih-6:w='iw*t/{hold}':h=3:color=0x4FD1C5@0.9:t=fill")
        inputs = ["-y", "-loop", "1", "-i", str(shots[page["id"]])]
        if i in CHAPTERS:
            num, name = CHAPTERS[i]
            card = cards / f"ch{i:02d}.png"
            if not card.exists():
                _chapter_card(card, num, name)
            inputs += ["-loop", "1", "-i", str(card)]
            graph = (f"[0:v]{base},format=yuva420p[base];"
                     f"[1:v]format=rgba,fade=t=in:st=0:d=0.35:alpha=1[card];"
                     f"[base][card]overlay=0:0:enable='lt(t,2.4)',format=yuv420p[v]")
            vf_args = ["-filter_complex", graph, "-map", "[v]"]
        else:
            vf = base + ",format=yuv420p"
            if tail:
                vf += f",tpad=stop_mode=clone:stop_duration={tail:.2f}"
            vf_args = ["-vf", vf]
        if i in CHAPTERS and tail:
            vf_args = ["-filter_complex", graph.replace(",format=yuv420p[v]", f",format=yuv420p,tpad=stop_mode=clone:stop_duration={tail:.2f}[v]"), "-map", "[v]"]
        run([ff] + inputs + vf_args + ["-frames:v", str(int(round((hold + tail) * 30))),
                               "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", str(clip)])
    return clips


def join_with_transitions(pages: list[dict], clips: Path, starts: list[float]) -> Path:
    ff = ffmpeg()
    n = len(pages)
    inputs: list[str] = []
    for page in pages:
        inputs += ["-i", str(clips / f"{page['id']}.mp4")]
    parts = []
    prev = "[0:v]"
    for i in range(1, n):
        t = TRANSITIONS[(i - 1) % len(TRANSITIONS)]
        dur = (0.45, 0.60, 0.75)[(i - 1) % 3]
        tail_need = dur + 0.05
        out = f"[v{i}]"
        parts.append(f"{prev}[{i}:v]xfade=transition={t}:duration={dur}:offset={starts[i] - dur:.3f}{out}")
        prev = out
    out = WORK / "video_only.mp4"
    run([ff, "-y", *inputs, "-filter_complex", ";".join(parts), "-map", prev,
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", str(out)])
    return out


def mux(silent: Path, narration: Path, srt: Path, out: Path) -> Path:
    ff = ffmpeg()
    total = duration(silent)
    sub = srt.as_posix().replace(":", r"\:")
    vf = f"subtitles='{sub}'"
    if os.environ.get("VIDEO_FADES", "1") != "0":
        vf += (f",fade=t=in:st=0:d=0.5,"
               f"fade=t=out:st={max(0.0, total - 0.32):.3f}:d=0.30")
    af = ("highpass=f=85,lowpass=f=11500,"
          "acompressor=threshold=-19dB:ratio=2.6:attack=6:release=160:makeup=2,"
          "loudnorm=I=-16:TP=-1.5:LRA=11")
    out.parent.mkdir(parents=True, exist_ok=True)
    run([ff, "-y", "-i", str(silent), "-i", str(narration), "-vf", vf, "-af", af,
         "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "1",
         "-movflags", "+faststart", "-shortest", str(out)])
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT_DIR / "wish2board-demo.mp4"))
    ap.add_argument("--voice", default=None, help="覆盖 script.json 里的音色")
    ap.add_argument("--rate", default=None, help="覆盖语速，如 +5%%")
    args = ap.parse_args()

    cfg = json.loads(SCRIPT.read_text(encoding="utf-8"))
    if args.voice: cfg["voice"] = args.voice
    if args.rate: cfg["rate"] = args.rate
    pages = cfg["pages"]
    gap = float(cfg.get("gap_s", 0.45))
    WORK.mkdir(parents=True, exist_ok=True)

    print(f"[1/6] 渲染 {len(pages)} 页画面（2x 超采样）")
    shots = render_frames(pages)
    print("[2/6] 逐页配音", cfg["voice"], cfg["rate"])
    tracks = normalize_voice(synth(pages, cfg["voice"], cfg["rate"]))
    durs = [duration(tracks[p["id"]]) for p in pages]
    starts, holds, total = layout(durs, gap)
    print(f"      时间轴 {total:.1f}s，转场 {XFADE}s × {len(pages) - 1}，最短页 {min(holds):.1f}s")
    print("[3/6] 混音（配音 + 垫底 + 转场）")
    audio = build_audio(pages, tracks, starts, durs, total)
    print("[4/6] 排字幕")
    srt = build_srt(pages, starts, durs)
    ass = build_ass(pages, starts, durs)
    print("[5/6] 编码画面并加转场")
    clips = render_clips(pages, shots, holds)
    silent = join_with_transitions(pages, clips, starts)
    print("[6/6] 烧字幕 + 导出")
    out = mux(silent, audio, ass, Path(args.out))
    print(json.dumps({
        "out": str(out),
        "bytes": out.stat().st_size,
        "duration_s": round(duration(out), 2),
        "transitions": len(pages) - 1,
        "pages": [{"id": p["id"], "start": starts[i], "hold": holds[i], "speech": round(durs[i], 2)}
                  for i, p in enumerate(pages)],
        "work": str(WORK),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
