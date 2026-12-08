# 素材与授权

## 背景音乐

| 曲目 | 作者 | 许可 | 来源 |
|---|---|---|---|
| **Cipher 2** | Kevin MacLeod (incompetech.com) | **CC BY 4.0** | https://incompetech.com/music/royalty-free/mp3-royaltyfree/Cipher2.mp3 |

按 CC BY 4.0 要求，成片说明里保留署名：

> Music: "Cipher 2" by Kevin MacLeod (incompetech.com), licensed under CC BY 4.0.

音乐文件不入库（4.2 MB 的第三方音频没必要进 git）。重建视频时放这个位置即可：

```bash
mkdir -p /c/Users/ASUS/AppData/Local/Temp/bgm
curl -L -o /c/Users/ASUS/AppData/Local/Temp/bgm/Cipher2.mp3 \
  "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Cipher2.mp3"
# 或指定任意本地音频：WISHBOARD_BGM=/path/track.mp3 python tools/make_voiced_video.py
```

找不到文件时会自动降级成「只有人声」，不会让构建失败。

## 配音

- 音色：**zh-CN-YunjianNeural**（微软 Edge 在线语音，男性解说音色），速度 +2%；
- 由 `edge_tts` 在构建时生成，不存储任何真人录音，也不克隆任何人的声音；
- 全部旁白文本在 `docs/demo/vo/script.json`，改词后重跑一条命令即可。

## 画面

- 全部由 `docs/demo-slides.html` 渲染，无第三方图片；
- 板图来自本项目 `cases/*/out` 的真实截图；
- 图表/差异图由 `tools/make_*.py` 生成。
