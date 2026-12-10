"""Kokoro-82M (Apache-2.0) 中文配音：一次加载，按页合成 wav。

在临时 venv 里跑（需要 torch/kokoro/misaki[zh]）：
  python tools/kokoro_synth.py --jobs jobs.json --out vo --voice zf_xiaoxiao --speed 1.0

jobs.json: [{"id": "p01", "text": "..."}]   （text 必须是给 TTS 的文本，可含替换后的读法）
输出: 同目录下 <id>-kokoro-<voice>.wav 与 24k 采样，另打印 JSON {"p01": "path", ...}
"""
import argparse
import json
import os
import sys
import time

os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--voice", default="zf_xiaoxiao")
    ap.add_argument("--speed", type=float, default=1.0)
    a = ap.parse_args()

    jobs = json.load(open(a.jobs, encoding="utf-8"))
    os.makedirs(a.out, exist_ok=True)
    from kokoro import KPipeline
    import numpy as np
    import soundfile as sf

    t0 = time.time()
    pipe = KPipeline(lang_code="z")
    print(f"[kokoro] pipeline ready in {time.time()-t0:.1f}s", file=sys.stderr)
    res = {}
    for j in jobs:
        t = time.time()
        audio = [np.asarray(x) for _g, _p, x in pipe(j["text"], voice=a.voice, speed=a.speed)]
        y = np.concatenate(audio) if audio else np.zeros(1, dtype=np.float32)
        p = os.path.join(a.out, f"{j['id']}-kokoro-{a.voice}.wav")
        sf.write(p, y, 24000)
        res[j["id"]] = p
        print(f"[kokoro] {j['id']} {len(y)/24000:.2f}s audio in {time.time()-t:.1f}s", file=sys.stderr)
    print(json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
