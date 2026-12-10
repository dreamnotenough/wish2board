# 配音候选（同一句台词 × 5 音色）

页面：`index.html`（本地双击即可试听）。

| # | 音色 | 命令 | 时长/字节 |
|---|---|---|---|
| ① | XiaoXiao（当前成片） | `--voice zh-CN-XiaoxiaoNeural` | 54,432 B |
| ② | YunJian（男，松弛） | `--voice zh-CN-YunxiNeural` | 52,128 B |
| ③ | YunJian（男，纪录片） | `--voice zh-CN-YunjianNeural` | 51,840 B |
| ④ | XiaoYi（女，年轻） | `--voice zh-CN-XiaoyiNeural` | 54,864 B |
| ⑤ | YunYang（男，新闻） | `--voice zh-CN-YunyangNeural` | 50,112 B |

台词：「做一块锂电池供电、Type-C 充电的 555 呼吸灯板，一赫兹呼吸，两分钟内拿到能打样的工程。」（全部 +2% 语速）

选定后重跑整片：

```bash
python tools/make_voiced_video.py --voice zh-CN-YunxiNeural
bash tools/assemble_intro_outro.py && python tools/qc_video.py --video docs/demo/wish2board-demo.mp4
```

英文/符号读法由脚本内 `TTS_FIX` 词表兜住（16P、45°、XH2.54、TP4056、AMS1117、MP1584、DCDC、3V3、VIN/VOUT/GND/VBUS 等）。

更「真人」但不要合成音：提供任意 TTS API key（ElevenLabs / 火山 / 阿里云 / MiniMax），我接进同一条 `synth()` 即可，其余流程不变。
