# 第三版设计参考与取舍

## 硬件

对照开源项目的 EAGLE 原理图与板文件，按 element、via 和 signal/polygon 计数。元件统计包含安装孔和图标等库对象，不能直接与采购清单数量比较。

| 开源项目与选取版本 | 库对象 | 过孔 | 信号多边形 | 用在本项目的设计判断 |
|---|---:|---:|---:|---|
| [Adafruit BME280](https://github.com/adafruit/Adafruit-BME280-Breakout-PCB) | 20 | 4 | 1 | 接口沿边放置。F 至 J 左进右出，留出探头接触位置。 |
| [Adafruit INA219 STEMMA QT](https://github.com/adafruit/Adafruit-INA219-Current-Sensor-PCB) | 23 | 17 | 2 | 区分电流路径与测量端。Z 在低端取样后串联隔离电阻，并给出三个电流校验点。 |
| [Adafruit MCP4725 QT](https://github.com/adafruit/Adafruit-MCP4725-PCB) | 24 | 7 | 2 | 数字输入和模拟输出分侧排布。S 用可探测的加权网络展示位权，精度取决于驱动端与电阻。 |
| [SparkFun Qwiic Button](https://github.com/sparkfun/Qwiic_Button) | 48 | 38 | 2 | 两侧连接器中心分别在 x=5.08 和 20.32 mm。多路输入使用整齐行距，并给信号与地加标识。 |

也对照了用户提供的两份 STM32 专业版工程的分区、接口方向和供电标识，未上传私人参考文件。开源项目用于研究，未复制其版图或商标。板上电路独立构建。参考 [EasyEDA Copilot](https://github.com/biosshot/easyeda-copilot) 所区分的几何和电气检查，本项目分别记录布线检查及电流、温升和信号待测项。没有运行该项目的仿真器。

P、Q 在旧版 6 mil 检查分别有 31、28 处错误。修订保持器件不动，缩小部分走线宽度。Q 还调整了晶振引出线及复位附近的折角。以原生文件重新铺铜、网表对比和导出结果为准。P 的收窄影响载流能力，禁止直接按芯片额定电流带载。T 的旧降压电路已撤下。新 T 通过电桥比较外接热敏电阻与基准分压。

器件和工艺复核入口包括 [TI TLC555](https://www.ti.com/lit/ds/symlink/tlc555.pdf)、[Nexperia 2N7002](https://assets.nexperia.com/documents/data-sheet/2N7002.pdf)、[嘉立创能力表](https://jlcpcb.com/capabilities/pcb-capabilities)。同型号仍须核对实际供货厂商和引脚顺序。

## 影像与工具

三个分享链接均从头播放到末尾并按时间轴抽帧查看。播放时静音，依据画面和字幕整理。未公开转载原片。

- [嵌入式项目技能](https://v.douyin.com/G_hqjG9fgHM/) 展示了硬件、固件与调试工具。选用 [embedded-engineering 同名实现](https://github.com/2456018331lby-dev/embedded-engineering-skill) 的器件和工程检查思路，未确认它与视频作者的版本相同。
- [动画视频三个技能](https://v.douyin.com/RZpRXtQ52Vw/) 展示了 HyperFrames、[video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft/tree/904cc60a5948149c203b9368ac9e162433e880f4) 和 [Remotion](https://github.com/remotion-dev/skills)。参考阻尼停稳、单镜头单主题和按帧计算时间线。
- [剪辑配音与字幕](https://v.douyin.com/Lvq3t-gMi44/) 介绍了配音和节奏字幕。采用本地 [Qwen3-TTS](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice) 的预设音色（第三版 Vivian，第四版 Serena），按短句分配字幕时间，未使用真人克隆或付费配音服务。

成片由 Python、Pillow、ModernGL 与 FFmpeg 实际渲染。三维板体依据工程坐标构建，元件轮廓及内层颜色为示意，制造判断请查看原生文件。实录段来自本地试算页，第三版保留了原先的真实操作过程。
