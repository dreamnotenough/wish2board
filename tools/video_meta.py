#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""读成片质检报告（docs/demo/qc-report.json），给各生成器提供统一的时长/体积口径。"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QC = ROOT / "docs" / "demo" / "qc-report.json"


def _fmt(seconds: float) -> str:
    s = int(round(seconds))
    return f"{s // 60} 分 {s % 60:02d} 秒"


def video_meta(video: Path | None = None) -> dict:
    dur, mb = 0.0, 0.0
    if QC.exists():
        try:
            q = json.loads(QC.read_text(encoding="utf-8"))
            dur = float(q.get("duration") or 0)
            mb = float(q.get("mb") or 0)
        except Exception:
            pass
    if not dur and video and Path(video).exists():
        import subprocess

        import imageio_ffmpeg

        out = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-i", str(video)],
                             capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
        m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", out)
        if m:
            h, mi, s = m.groups()
            dur = int(h) * 3600 + int(mi) * 60 + float(s)
    return {"duration_s": round(dur, 2), "duration_text": _fmt(dur) if dur else "数分钟", "mb": round(mb, 1)}


if __name__ == "__main__":
    print(json.dumps(video_meta(ROOT / "docs" / "demo" / "wish2board-demo.mp4"), ensure_ascii=False))
