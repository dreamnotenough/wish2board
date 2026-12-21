# 繁星若尘 · 许愿台

[播放配乐版](wishboard-live.mp4) · [字幕](stars/captions.srt) · [章节](stars/chapters.txt) · [标志](stars/brand.png)

#嘉立创EDA AI生态热身赛

这段演示面向需要改电路、核对封装的硬件学习者。先试改呼吸灯频率，观察偏差和预算如何影响选型，再用嘉立创 EDA 复查板上的器件位置。40 份 STM32 工程供对照，自动生成目前只覆盖定时电路。

**跟做**　按[安装步骤](../../README.md#先试一次)启动 `python agent/workbench.py`，将 A 改为 2 Hz。C5 为 2.2 µF，标称 2.182 Hz，超出 8% 的偏差限制。再把预算降至 1 元，应拒绝生成。另可运行[三个命令行案例](../../README.md#三个可运行案例)，对照[目标验收表](../../README.md#目标验收表)。尚未实板验证。

视频已烧录单层字幕。SRT 仅供重新剪辑，请保留在独立目录，播放时关闭外挂字幕及自动字幕。

全片 13 章。L 系列采用 HS96L03W2C03 三维模型。模型对话为 12 月 17 日历史记录，新一轮见[同题复测](../../datasets/retest/)。02:01 起查看三维装配及 L2 板上参考电阻，02:34 起看 S01 双点测温，03:05 起进入 40 板导航和集成测控实例。

对话为真实消息节选重新排版，按键为逻辑动画，三维分层按工程坐标绘制。中文合成旁白，原创程序配乐。未做实板验证。

维护时依次运行 tools/stars_film.py、stars_sound.py、stars_mux.py，各脚本参数为同一个工作目录。使用 Windows 中文字体、Python、Pillow、NumPy、SciPy、OpenCV、ModernGL、imageio-ffmpeg 及项目原有 Node.js 环境。同步更换 voice.wav、cue.json、captions.srt 与 chapters.txt。




## 重新生成两版视频

在仓库根目录的 PowerShell 执行以下命令。最后一步合成会更新仓库中的在线版，操作前请保留上一版。

```powershell
$work = Join-Path $env:TEMP "WishBoardFilm"
$env:PYTHONUTF8 = "1"
python tools/stars_film.py $work
python tools/stars_sound.py $work
python tools/stars_mux.py $work
python tools/stars_verify.py $work
```

全片 210 秒，每秒 50 帧。验证脚本对比两版的 51 段旁白和参考音轨，再逐帧检测字幕区亮度。修改字幕位置后需同步调整检测区域。改时长需同时更新镜头、混音和检测脚本。发布前更新 docs/fab/release-sha256.json 中的在线版摘要，并执行 python tools/check_release.py。

[发布文案与选曲](upload-copy.md)

## 早期版本 · 从一句话到一块板


[1080p 主片](wish2board-demo.mp4) · [720p 轻量版](wish2board-demo-720p.mp4) · [分镜预览](contact-sheet.png) · [检测数据](qc-report.json) · [发布文案](upload-copy.md)

主片长约 2 分 47 秒，每秒 50 帧。三维片头和叠层示意使用工程的实际焊盘、过孔和铜线坐标，元件外形、丝印和内层着色作了简化。操作部分沿用前版实录，连接器与检查数据以本版工程为准。片中 30 板为基础集，AF 是片外独立扩展。合成音使用 Qwen3-TTS 1.7B CustomVoice 预设 Serena，使用自然口语指令，保留原始音高，配乐及音效由脚本合成。

| 镜头 | 核对内容 | 依据 |
|---|---|---|
| 01–04 | 一句话、四个功能块、模型复验 | [输入](../../cases/A/wish.md)、[模型记录](../recheck.md) |
| 05–09 | 日志节选、供电下限、定时网络与贴片插座 | [运行日志](v2/run.txt)、[工程 A](../../cases/A/out/) |
| 10–12 | 查看布线、修改频率、打开改版报告 | [录屏素材](v3/) · [新版旁白](v4/) |
| 13–16 | 测试点、六层板、规则边界、拒绝超范围请求 | [工程 B](../../cases/B/out/)、[工程 E](../../cases/E/out/)、[拒单 C](../../cases/C/out/report.html) |
| 17–18 | 三十份工程与复现入口 | [测量手册](../lab.md) |

## 重新渲染

在 Windows 使用支持 OpenGL 3.3 的显卡、微软雅黑和 Consolas 字体，以及主页说明的专业版几何脚本。以下命令从仓库根目录执行。使用保留的原声轨与实录，无需重新下载模型。新的输出目录防止复用上次渲染缓存。

~~~powershell
python -m pip install pillow numpy scipy moderngl imageio-ffmpeg
$env:WISH_FILM = "$PWD/build/video3"
python tools/film_v3.py (1..18)
python tools/film_mix.py mix movie
~~~

在输出目录中查看 mix.mp4 与 dry.mp4。后者保留人声及转场音效，方便重新配乐。脚本运行依赖专业版脚本库中的 lib/drc.js，环境变量 EASYEDA_SKILL 应指向包含该文件的 scripts 目录。分句字幕按字符比例估时，没有做逐字强制对齐。
