# 配音音色候选（同一句、同一语速 +3%）

用 `edge-tts`（微软 Edge 的神经语音，免费、可商用场景按 Edge 条款使用）生成，四段同一句话：

| 文件 | 音色 ID | 风格 |
|---|---|---|
| `xiaoxiao.mp3` | zh-CN-XiaoxiaoNeural | 女声，最常用、亲和、偏讲解 |
| `yunxi.mp3` | zh-CN-YunxiNeural | 男声，偏年轻、叙述（当前成片用的就是它） |
| `yunjian.mp3` | zh-CN-YunjianNeural | 男声，新闻/纪录片腔，字正腔圆 |
| `xiaoyi.mp3` | zh-CN-XiaoyiNeural | 女声，偏活泼、轻快 |

改音色只需一行：`python tools/make_voiced_video.py --voice zh-CN-YunjianNeural`（默认 Yunxi，`--rate +3%` 可调语速）；
读音修正表在 `tools/make_voiced_video.py` 的 `TTS_FIX`（Type-C / 555 / DRC / eprj3 / Gerber / .eprj3 等），
改完重跑即生效。
