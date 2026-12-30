> **早期版本记录。** 当前版本请查看[项目首页](../README.md)、[参赛演示](https://dreamnotenough.github.io/wish2board/)与[复现步骤](reproducibility.md)。

# 视频终检（2026-12-10）

成片：`docs/demo/wish2board-demo.mp4`（720p 部署版另存 `docs/demo/` 下）。

## 技术指标（`tools/qc_video.py` 实测）

```
时长 232.63 s（3:52.6） · 1920×1080 · 30 fps · aac 48 kHz 单声道
响度 -16.25 LUFS（target -16±2） · true peak -1.1 dBTP · LRA 2.7
黑场片段 0 段 · 有音轨 ✓ · 大小 17.52 MB
qc-report.json: pass = true
```

## 开场与片尾（你最早提的第一条）

- 开场 P1（0.43 s 起）：先说结论：一句话的愿望，交给它，几分钟后变成一块能打样的板。接下来这三分钟，你会看到它怎么发生。
- 片尾 P15：这就是完整链路：从一句话，到能下单的文件。仓库里每个数字都能点开核对。谢谢观看。
- 开场与片尾各占 1 页（约 14 s / 12 s），中间 13 页是正文，字幕共 64 条，末条到 3:44，最后留 8 s 片尾板。

## 声音与读音

- 音色 `zh-CN-XiaoxiaoNeural`，语速 +3%，48 kHz；BGM 有 ducking，人声段自动压低。
- `TTS_FIX` 表把容易读错的词替换成中文音读，正文里出现的关键词：`Gerber`×2、`DRC`×2、`555`×1、`BOM`×1；`Type-C` 走中文「Type-C 充电」读法；工程文件统一说「工程文件」，避免把 `.eprj3` 逐字母念出来。

## 还没做的

- `eprj3` / `USB-C` 这两个词在旁白里没有直接出现（分别用「工程文件」和「Type-C」代替）；如果你要求「原词照读」，需要改 `docs/demo/vo/script.json` 里两处并重跑 `python tools/make_voiced_video.py`。
