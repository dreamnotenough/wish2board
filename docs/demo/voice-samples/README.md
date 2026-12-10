# 配音样音（同一句话，五种音色）

同一句：“做一块锂电池供电、Type-C 充电的 555 呼吸灯板，1Hz 呼吸，15 元以内，两层板。”
生成模型：**Kokoro-82M**（Apache-2.0，可商用；本机 venv 装在 `%TEMP%\kokoro`，`KOKORO_PIP` 可指向镜像）。
命令：`python tools/make_voiced_video.py`（设置 `KOKORO_PY=<venv python>`、`KOKORO_VOICE=<voice>` 即整片换声）。

| 文件 | voice | 音色印象 |
|---|---|---|
| `kokoro-zf_xiaoxiao.mp3` | zf_xiaoxiao | 女声，温和清晰（当前默认） |
| `kokoro-zf_xiaoyi.mp3` | zf_xiaoyi | 女声，偏轻快 |
| `kokoro-zm_yunxi.mp3` | zm_yunxi | 男声，口语自然 |
| `kokoro-zm_yunjian.mp3` | zm_yunjian | 男声，沉稳 |
| `kokoro-zm_yunyang.mp3` | zm_yunyang | 男声，播音腔 |

> 选好后告诉我编号即可；我会用该音色重做整片（旁白+字幕时间轴自动重排）并重新部署线上视频。
> 英文/型号朗读规则集中在 `tools/make_voiced_video.py` 的 `TTS_FIX`（eprj3→E P R J 三、DRC→D R C、0.5Hz→零点五赫兹 等），字幕保持原样不改。
