# 许愿台 · 从一句话到一块板

#嘉立创EDA AI生态热身赛

[**▶ 在线观看参赛演示 · 04:22**](https://dreamnotenough.github.io/wish2board/) · [高清 MP4](https://dreamnotenough.github.io/wish2board/review.mp4) · [中文字幕](https://dreamnotenough.github.io/wish2board/review.srt) · [示例 A 工程](https://dreamnotenough.github.io/wish2board/WishBoard-A.zip) · [安装说明](../desktop/)

做课程设计或验证样板时，能不能保留原板上的电容，单换一颗电阻就把定时灯调到 2 Hz？本片从一次选型超差开始，演示怎样验证约束、处理冲突、生成副本和核对结果。片中还展示了低通、高通与分压组合，原生工程中的接口定位和模拟超限记录。

[浏览器免安装试用](https://dreamnotenough.github.io/wish2board/lab.html) · [逐焊盘核对](https://dreamnotenough.github.io/wish2board/audit.html)

在线实验和 L4 温湿度报警为视频制作后新增的独立示例。

## 操作与复现

1. 在 Windows 上安装 Node.js、启动嘉立创 EDA 专业版，打开[桌面版 v1.2.0](https://github.com/dreamnotenough/wish2board/releases/tag/v1.2.0)。解压上方示例 A，保留 cases/A/out 内的 sch 和 pcb 目录。
2. 选“原工程改版”，载入 .eprj3 后点“检查工程”。额外锁定填 C5，手动改值填 `C5=10uF`，应提示冲突。
3. 清空手动改值，保持锁定，把自动调频目标设为 2 Hz。生成后核对 C5 仍为 4.7 µF，R6 从 100 kΩ 变为 27 kΩ，标称约 1.989 Hz。注意高电平占空比升至 82.5%。

[离线案例](../../README.md#三个可运行案例) · [目标验收表](../../README.md#目标验收表) · [按负载设计及通道改版](../desktop/verification-v1.2.md) · [发布简介](upload-copy.md)

## 章节

- [00:00　从封装间距说起](https://dreamnotenough.github.io/wish2board/#t=0)
- [00:13　试算频率和预算](https://dreamnotenough.github.io/wish2board/#t=13.18)
- [00:42　锁住 C5，改到 2 Hz](https://dreamnotenough.github.io/wish2board/#t=42.38)
- [01:08　设计三路信号板](https://dreamnotenough.github.io/wish2board/#t=68.88)
- [01:32　在图纸和 PCB 上找接口](https://dreamnotenough.github.io/wish2board/#t=92.16)
- [01:51　调整四层板的装配间距](https://dreamnotenough.github.io/wish2board/#t=111.74)
- [02:09　检查六层板的采样时序](https://dreamnotenough.github.io/wish2board/#t=129.44)
- [02:26　逐条复核五条提示](https://dreamnotenough.github.io/wish2board/#t=146.24)
- [02:54　比对引脚与采购料号](https://dreamnotenough.github.io/wish2board/#t=174.02)
- [03:14　复测三个助手的答案](https://dreamnotenough.github.io/wish2board/#t=194.16)
- [03:30　打样文件与模拟超限](https://dreamnotenough.github.io/wish2board/#t=210.34)
- [03:53　新版能力与限制](https://dreamnotenough.github.io/wish2board/#t=232.96)
- [04:00　安装与示例路径](https://dreamnotenough.github.io/wish2board/#t=240.16)
- [04:07　复现锁定冲突](https://dreamnotenough.github.io/wish2board/#t=247.36)
- [04:14　核对改版结果与源码](https://dreamnotenough.github.io/wish2board/#t=254.56)

## 版本、限制与来源

参赛片为 1920 × 1080、25 帧/秒、4 分 21.76 秒。前 3 分 52.96 秒保留原演示，使用 v1.1.0 和早期录屏。片尾增加 28.8 秒的图文说明，介绍 v1.2.0 的适用范围、安装、改版与复查。画面内有字幕，另附 60 条 SRT 文本，前 52 条对应旁白，后 8 条为片尾说明。

自动求解限于已支持的电路和能解析的完整工程。标称计算未纳入所有容差与温漂。3.68 V 是模拟输入，尚未焊接上电。旁白使用剪映“曼波讲故事”合成，配乐为原创。画面含操作实录、示意和重排的测试记录。换料与料号核对使用 [JLC-DFM-Agent](https://github.com/zhu778/jlc-dfm-agent) 与 [OhmWatch](https://github.com/Austin176/ohmwatch) 的公开样例，第三方内容权利归原作者。

观看页打不开时，可从 [GitHub 下载完整参赛片](https://github.com/dreamnotenough/wish2board/raw/refs/heads/main/docs/watch/review.mp4)，也可下载 [v1.2.0 原实操片 · 03:53](https://github.com/dreamnotenough/wish2board/releases/download/v1.2.0/WishBoard-Demo.mp4)。后者不含补充片尾。

## 归档 · 03:30 录制版

下面保留旧版对应的功能和时间点。

[播放配乐版](https://github.com/dreamnotenough/wish2board/raw/refs/heads/main/docs/demo/wishboard-live.mp4) · [字幕](stars/captions.srt) · [章节](stars/chapters.txt) · [标志](stars/brand.png)

#嘉立创EDA AI生态热身赛

这段演示面向需要改电路、核对封装的硬件学习者。先试改呼吸灯频率，观察偏差和预算如何影响选型，再用嘉立创 EDA 复查板上的器件位置。40 份 STM32 工程供对照，当时的自动生成只覆盖定时电路。

**跟做**　按[安装步骤](../../README.md#三个可运行案例)启动 `python agent/workbench.py`，将 A 改为 2 Hz。C5 为 2.2 µF，标称 2.182 Hz，超出 8% 的偏差限制。再把预算降至 1 元，应拒绝生成。另可运行[三个命令行案例](../../README.md#三个可运行案例)，对照[目标验收表](../../README.md#目标验收表)。尚未实板验证。

视频已烧录单层字幕。SRT 仅供重新剪辑，请保留在独立目录，播放时关闭外挂字幕及自动字幕。

全片 13 章。L 系列采用 HS96L03W2C03 三维模型。模型对话为 12 月 17 日历史记录，新一轮见[同题复测](../../datasets/retest/)。02:01 起查看三维装配及 L2 板上参考电阻，02:34 起看 S01 双点测温，03:05 起进入 40 板导航和集成测控实例。

对话为真实消息节选重新排版，按键为逻辑动画，三维分层按工程坐标绘制。中文合成旁白，原创程序配乐。未做实板验证。

维护时依次运行 tools/stars_film.py、stars_sound.py、stars_mux.py，各脚本参数为同一个工作目录。使用 Windows 中文字体、Python、Pillow、NumPy、SciPy、OpenCV、ModernGL、imageio-ffmpeg 及项目原有 Node.js 环境。同步更换 voice.wav、cue.json、captions.srt 与 chapters.txt。




### 历史实录的重新生成方法

在仓库根目录的 PowerShell 执行以下命令。最后一步合成会更新历史实录文件，不会生成当前的参赛片，操作前请保留上一版。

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


[1080p 主片](https://github.com/dreamnotenough/wish2board/raw/refs/heads/main/docs/demo/wish2board-demo.mp4) · [720p 轻量版](https://github.com/dreamnotenough/wish2board/raw/refs/heads/main/docs/demo/wish2board-demo-720p.mp4) · [分镜预览](contact-sheet.png) · [检测数据](qc-report.json) · [发布文案](upload-copy.md)

主片长约 2 分 47 秒，每秒 50 帧。三维片头和叠层示意使用工程的实际焊盘、过孔和铜线坐标，元件外形、丝印和内层着色作了简化。操作部分沿用前版实录，连接器与检查数据以本版工程为准。片中 30 板为基础集，AF 是片外独立扩展。合成音使用 Qwen3-TTS 1.7B CustomVoice 预设 Serena，使用自然口语指令，保留原始音高，配乐及音效由脚本合成。

| 镜头 | 核对内容 | 依据 |
|---|---|---|
| 01–04 | 一句话、四个功能块、模型复验 | [输入](../../cases/A/wish.md)、[模型记录](../recheck.md) |
| 05–09 | 日志节选、供电下限、定时网络与贴片插座 | [运行日志](v2/run.txt)、[工程 A](../../cases/A/out/) |
| 10–12 | 查看布线、修改频率、打开改版报告 | [录屏素材](v3/) · [新版旁白](v4/) |
| 13–16 | 测试点、六层板、规则边界、拒绝超范围请求 | [工程 B](../../cases/B/out/)、[工程 E](../../cases/E/out/)、[拒单 C](../../cases/C/out/report.html) |
| 17–18 | 三十份工程与复现入口 | [测量手册](../lab.md) |

### 早期版本重新渲染

在 Windows 使用支持 OpenGL 3.3 的显卡、微软雅黑和 Consolas 字体，以及主页说明的专业版几何脚本。以下命令从仓库根目录执行。使用保留的原声轨与实录，无需重新下载模型。新的输出目录防止复用上次渲染缓存。

~~~powershell
python -m pip install pillow numpy scipy moderngl imageio-ffmpeg
$env:WISH_FILM = "$PWD/build/video3"
python tools/film_v3.py (1..18)
python tools/film_mix.py mix movie
~~~

在输出目录中查看 mix.mp4 与 dry.mp4。后者保留人声及转场音效，方便重新配乐。脚本运行依赖专业版脚本库中的 lib/drc.js，环境变量 EASYEDA_SKILL 应指向包含该文件的 scripts 目录。分句字幕按字符比例估时，没有做逐字强制对齐。
