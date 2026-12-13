# 演示视频 · 第二版

[1080p 完整版](wish2board-demo.mp4) · [720p 轻量版](wish2board-demo-720p.mp4) · [分镜预览](contact-sheet.png) · [质检记录](qc-report.json) · [发布文案](upload-copy.md)

时长 3 分 16 秒，1920 × 1080，24 帧，中文合成旁白与硬字幕。按 FFmpeg ebur128 全片检测，综合响度 −17.3 LUFS，真峰值 −1.4 dBFS。按 0.1 像素阈值未发现持续 0.35 秒以上的黑场。

第 5 段为真实命令和日志节选加速回放。B 改版之后的三个片段，是在本地启动试算服务，用隔离浏览器操作并录制。电路图片为嘉立创 EDA 客户端导出。片中没有实物点亮或充电测试。主视频之外的旧版竖屏、静音片和动效样片保留作历史素材，不应作为本次投稿。

## 重建

从仓库根目录在 Windows 执行。需要微软雅黑和 Consolas，已包含合成语音音频。请用新的工作目录，避免复用早期缓存。

~~~powershell
python -m pip install pillow imageio-ffmpeg playwright
python -m playwright install chromium
python tools/demo_v2.py scratch/movie
python tools/demo_live.py scratch/movie
~~~

最终文件为 scratch/movie/full.mp4。前一条只生成讲解片段，后一条增加实机浏览器操作。模型复验输入与数据见 [验证记录](../recheck.md)。

制作参考 [HyperFrames](https://github.com/heygen-com/hyperframes)、[Remotion Skills](https://github.com/remotion-dev/skills) 的分镜组织和可编程视频思路。实际图形用 Pillow 绘制，Playwright 录制本机操作，FFmpeg 编码与检测。旁白采用 Edge TTS 云希。
