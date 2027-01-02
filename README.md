# 许愿台 WishBoard

#嘉立创EDA AI生态热身赛

许愿台把中文需求变成嘉立创 EDA 可编辑工程。输入预算、目标频率和不能动的器件，先看选型与偏差，再生成原理图、PCB 和制造文件。遇到锁定冲突、物料不一致或超出支持范围的需求，软件会停下并说明原因。

[**免安装试用**](https://dreamnotenough.github.io/wish2board/lab.html) · [**▶ 在线看参赛演示 · 04:22**](https://dreamnotenough.github.io/wish2board/)　·　[**下载 Windows 桌面版 1.3.0**](https://github.com/dreamnotenough/wish2board/releases/download/v1.3.0/WishBoard-x64.exe)　·　[安装与使用](docs/desktop/)　·　[三个可运行案例](#三个可运行案例)　·　[目标验收表](#目标验收表)

| 从哪里开始 | 如何验证 |
|---|---|
| [00:37　预算拦截](https://dreamnotenough.github.io/wish2board/#t=37.37) | 将预算改为 1 元，检查停止生成的原因。12 元是筛选阈值，采购价格需另核 |
| [00:42　锁定改版](https://dreamnotenough.github.io/wish2board/#t=42.38) | [下载示例 A](https://dreamnotenough.github.io/wish2board/WishBoard-A.zip)，完整解压后打开 cases/A/out 的工程。锁住 C5 再调到 2 Hz，核对 R6 和占空比 |
| [01:08　三路设计](https://dreamnotenough.github.io/wish2board/#t=68.88) | 把低通、高通和采样分压放在同一块板上，对照原理图与物料表 |
| [03:53　版本与复现](https://dreamnotenough.github.io/wish2board/#t=232.96) | 片中主体使用 v1.1.0 和早期录屏。片尾说明当时版本的能力及安装步骤，另有 [v1.2.0 工程复核](docs/desktop/verification-v1.2.md) |

[下载参赛视频](https://dreamnotenough.github.io/wish2board/review.mp4) · [备用下载，原版 03:53](https://github.com/dreamnotenough/wish2board/releases/download/v1.2.0/WishBoard-Demo.mp4) · [字幕和章节](docs/demo/) · [源码入口](agent/pipeline.py) · [模型原始答复](datasets/retest/)

**验证范围**　本项目已验证软件流程、工程文件和标称计算。视频中的 3.68 V 是模拟输入，尚未焊接上电。自动设计仅覆盖已实现的电路，工程库中的成品板不代表均可从任意描述自动生成。

### 1.3.0 新增了哪些检查？

**选对板子，也可能拿错打样包。** 把另一块板的 ZIP 改成相同文件名，桌面版会在保存读数前拦截。改动 BOM 后，界面会指出具体文件。恢复原件，点击“重新核对”，就能继续填写。CSV 附版本号、工程与打样包的 SHA-256。[两份工程的复现步骤与实测边界](docs/desktop/verification-v1.3.md)

**符号和 PCB 一致，脚名仍可能错。** “原工程改版”可按[原厂脚号检查符号和 I²C 地址](docs/parts/pin-audit.md)。在 B62 的内存副本里把 U6 第 5 脚接地，U6 就会和 U4 同占 0x48。程序能找出冲突，真实 ACK 仍需上板测量。

[本机模型交叉复算](docs/parts/agent-check-v1.3.md) · [错版回归用例](agent/test_packcheck.py) · [校验下载文件](https://github.com/dreamnotenough/wish2board/releases/download/v1.3.0/SHA256SUMS.txt)

## 先在浏览器里试

| 体验 | 可复核的结果 |
|---|---|
| [定时灯改版](https://dreamnotenough.github.io/wish2board/lab.html#timer) | 锁住 C5，将目标改到 2 Hz。对照波形和占空比，下载仅改 R6 的可编辑工程副本。再锁住 R6，检查冲突拦截 |
| [温湿度报警](https://dreamnotenough.github.io/wish2board/lab.html#climate) | 超过 30 ℃ 报警，回到 29 ℃ 保持，降至 27 ℃ 解除。手机浏览器可导入串口日志。[STM32 固件与接线](examples/climate/) |
| [逐焊盘看差异](https://dreamnotenough.github.io/wish2board/audit.html) | 读取 A、B 原生图板并比对网络。保留 68 条原映射，增加 TP1.1。模拟把 R8.1 从 VBAT 改接 GND，检查能否拦截 |
| [查手册与接线](docs/parts/) | 从 TI TLC555 的引脚表、推荐范围和计算式核对图板及阻容值，列出与参考电路的差异 |

这几个入口无需配置模型。网页只对示例 A 生成副本，温湿度页面提供模拟输入和文件回放。网页不会运行 EDA，也不会把模拟数据当作传感器实测值。新实验见[使用与验证](docs/lab-online.md)。

## 三个可运行案例

安装 [Git](https://git-scm.com/downloads) 和 [Python 3.11 或更高版本](https://www.python.org/downloads/)。以下离线测试使用保存的需求契约，只需 Python 标准库，无需模型账号、Node.js 或 EDA 客户端。在 Windows PowerShell 运行，已克隆的用户直接从仓库根目录执行 Python 命令。

~~~powershell
git clone https://github.com/dreamnotenough/wish2board.git
Set-Location wish2board
python agent/selftest.py
python agent/pipeline.py --case cases/A --skip-llm --no-verify
python agent/pipeline.py --case cases/B --skip-llm --no-verify
python agent/pipeline.py --case cases/C --skip-llm --no-verify
~~~

自检预期 **60/60**。各案例的实际输出保存在 `cases/<编号>/replay/`。按下表检查状态与文件内容，C 按预期拒绝时也会返回退出码 0。

| 输入 | 预期结果 | 本次输出和仓库内的对照资料 |
|---|---|---|
| [A 定时灯](cases/A/wish.md) · 1 Hz，15 元 | `composed`，C5 为 4.7 µF，标称 1.021 Hz | `power.json` · [参考计算](cases/A/power.json) |
| [B 从 A 改版](cases/B/wish.md) · 降至 0.5 Hz，增加测试点 | `composed`，C5 为 10 µF，标称 0.480 Hz，TP1 接 OUT。板框和原器件位置保持不变，无安装孔，跳过孔位检查 | `diff.json` · [参考差异](cases/B/diff.json) |
| [C 超范围需求](cases/C/wish.md) · 5 元、100 W USB PD 与降压 | `refused`，功能尚未实现、链路不完整、预算不足。3 条原因、2 条建议，未生成工程 | `refusal.json` 和 `out/report.html` · [参考原因](cases/C/refusal.json) |

**再试两种层数**　以下两例均应返回 `composed`。检查各自 `replay/design.json` 的 `board.layers`，D 为 4，E 为 6。四层板本身不会触发 C 的拒绝。

~~~powershell
python agent/pipeline.py --case cases/D --skip-llm --no-verify
python agent/pipeline.py --case cases/E --skip-llm --no-verify
~~~

`--skip-llm` 读取已有契约，`--no-verify` 只做判定和设计组合。要复核原生工程、DRC 与制造文件，请按下方[完整环境](#安装完整生成环境)运行。可对照[已有回放](docs/replay.md)和[案例说明](cases/)。

## 一条命令复核改版

在仓库根目录运行 `python tools/review_demo.py`，打开 `scratch/review-demo/index.html`。报告按位号、脚号列出网络差异，分别展示合法改动和内存中模拟的误改。无需模型、EDA 或第三方包。[复核范围与反例](docs/review-demo.md)

执行 `python tools/check_parts.py --self-test` 可检查手册、图板映射和错误输入。检查通过后仍须处理输出中的人工复核提示。

## 目标验收表

| 目标 | 实现和验收方法 | 状态 |
|---|---|---|
| 手册与总线核对 | [检查脚本](tools/check_pinrules.py)比对指定封装、脚号、脚名与静态地址，[反例](agent/test_pinrules.py)仅改内存副本 | [覆盖、限制及模型误答](docs/parts/pin-audit.md)，真实 ACK 仍需测量 |
| 拆解需求、选型、预算与结构筛选 | [契约](agent/contract.py)校验字段，[组合器](agent/compose.py)核对功能、层数、预算和板框 | 命令行案例覆盖定时链路，桌面版另支持下列独立信号通道 |
| 输出原理图、PCB、BOM 与制造数据 | [生成器](agent/timer_pipeline.py)构建工程，[制造检查](tools/timer_audit.py)核对位号、坐标、接口槽孔和铜区 | A、B、D、E 已实际回放 |
| 增量改版 | 对比 A 和 B 的器件、位置和网络，改 C5 并增加 TP1 | 设计数据增量变更，重新生成工程 |
| 保留锁定项 | 对照修改前后的板框、引脚网络及位置 | B 锁定板框和原有位置，无安装孔，跳过孔位检查 |
| 电气和制造复查 | [电源核算](agent/power.py)、原理图检查、网表对照、6 mil 本地检查、客户端 DRC、Gerber 反查 | 本地 0 错误、5 警告，未做实物测试 |
| 多层板 | [四层 D](cases/D/out/) 与 [六层 E](cases/E/out/) 交替设置内层 GND 和 VBAT | 客户端多层规则与内层铜区复查通过，待板厂 DFM |
| 失败和复现 | [C 拒单](cases/C/refusal.json)、[六模型新题](datasets/unseen/)、[演示说明](docs/demo/) | 保留反例和错误条件 |
| 按负载设计信号板 | [新建板复现](docs/desktop/verification-v1.2.md)输入 5 V 转 3 V、100 Hz、100 kΩ 负载，核对生成结果 | 标称 3.0022 V、100.404 Hz、166.48 µA |
| 在原生图板上调参 | [三路改版](docs/desktop/verification-v1.2.md)锁住 C1、R2、R3，核对变动位号和输出回读 | 只改 R1、C2、R4。标称 482.288 Hz、294.731 Hz、2.500 V |
| 制造资料与测试记录 | [打样与实测说明](docs/desktop/#打样与实测)核对 Gerber、BOM、坐标文件，并输入 3.68 V | 上限 3.45 V 时记录超限。仅验证模拟流程 |
| 图板变更与资料依据 | [逐脚报告](https://dreamnotenough.github.io/wish2board/audit.html)与 [TLC555 手册核对](docs/parts/) | A、B 原生文件核对及模拟误改拦截，范围限当前样例 |
| 温湿度回差 | [滑动读数](https://dreamnotenough.github.io/wish2board/lab.html#climate)或导入串口记录 | 模拟与固件逻辑分开验证，待实板测试 |

## Windows 桌面版 1.3.0

从旧版升级时，历史工程会要求重新确认来源。请保留实际下单的原文件，核对后再录入读数。[升级与验收说明](docs/desktop/verification-v1.3.md)

[安装与复现](docs/desktop/) · [更新与校验值](https://github.com/dreamnotenough/wish2board/releases/tag/v1.3.0)

[下载新板和改版样例](https://github.com/dreamnotenough/wish2board/releases/download/v1.3.0/WishBoard-Examples.zip) · [查看多工程复核与适用条件](docs/desktop/verification-v1.2.md)

先确认需求，再核对选型、原理图和 PCB，最后整理打样资料、记录测试结果。需安装 Node.js 和嘉立创 EDA 专业版。无需模型密钥即可试用规则选型。

| 想做什么 | 可复现的结果 |
|---|---|
| 将 1 kHz 低通、200 Hz 高通和 5 V 到 3 V 采样分压放到同一块板 | 搜索标准阻容，组合各通道，画原理图并生成双层共地布线。支持一至四路 |
| 5 V 转 3 V，滤波 100 Hz，负载 100 kΩ，输入静态电流不超过 0.3 mA | 标称 3.0022 V、100.404 Hz、166.48 µA。可改板宽、板高和输入方向 |
| 在原三路板锁定 C1、R2、R3 | 调到 500 Hz、300 Hz 和 2.5 V，只改 R1、C2、R4，输出工程重新识别并复算 |
| 给自己的 555 板改频率 | 在[示例 A](cases/A/out/) 上锁住 C5，设为 2 Hz，R6 从 100 kΩ 改为 27 kΩ，标称约 1.989 Hz，高电平占比约 82.5% |
| 做一块四层沙漏灯 | [原生工程与驱动](docs/desktop/example/)含 12 颗红灯，外接四个三态 GPIO。52 脚、16 个网络，原生规则与独立检查通过 |
| 从已有主控板起步 | 40 份 STM32 工程和 3 个派生方案，[双档采集](competition/F21/)、[在位联锁](competition/K41/)和[功耗记录](competition/P41/) |
| 单独做复查 | 工程逐脚核对、原生 PCB 规则检查、BOM 物料成本核算。可追溯定时板的[未接脚](docs/desktop/review_nc.csv)及[长槽焊环](docs/desktop/review_slots.csv) |

改版只写副本，限能完整解析的单页单板 `.eprj3` 阻容改值、同板同封装换料、独立无源通道调参和部分 555 电路调频。`.epro2` 仅支持只读检查。库外的新芯片和复杂拓扑仍需单独设计。当前完成软件与导出文件验证，未完成实板测试。

[![许愿台桌面版的需求确认与四层沙漏灯预览](docs/desktop/app.png)](docs/desktop/)

**40 份 STM32 示例**　18 份仪器与通信配置按信号路径重新选取电路，12 份测控工程绑定汉昇 SSD1315 屏体，另有 10 份主控基础工程。部分任务仍共享主控、测量前端和接口。尚未实板验证。

[**浏览 40 份工程**](docs/boards.md)　·　[下载完整项目](https://github.com/dreamnotenough/wish2board/archive/refs/heads/main.zip)　·　[视频简介与复现](docs/demo/)　·　[历史演示 · 03:30](https://github.com/dreamnotenough/wish2board/raw/refs/heads/main/docs/demo/wishboard-live.mp4)　·　[模型复测](docs/live.md)

| [温差报警 · 双层](series/S01/) | [比率式电阻表 · 四层](integrated/L2/) | [智能花盆 · 六层](integrated/L12/) |
|:---:|:---:|:---:|
| [![双温度传感器](series/S01/review/tilt.jpg)](series/S01/) | [![电阻表](integrated/L2/review/tilt.jpg)](integrated/L2/) | [![花盆控制器](integrated/L12/review/tilt.jpg)](integrated/L12/) |
| 两路 TMP75 测温，带回差报警 | 用板上 1 kΩ 电阻作参考 | 温湿度与光照采集，分别控制泵和灯 |

[按位号查三维模型](docs/fab/assembly40.csv) · [电路取舍与参考资料](docs/special.md)

## 从哪里开始

- **做课程实验**　[12 份集成测控工程](integrated/)提供接线、显示和校准说明。无需硬件时，用 Edge 或 Chrome 打开解压后的 `labs/monitor.html`，选择“演示水位曲线”查看模拟数据。
- **做仪器与通信实验**　[18 份应用工程](series/)包含电压统计、串行回环、电流越限监视等任务。用串口终端读取结果。
- **研究布线**　从 [10 份主控基础工程](advanced/) 中打开 [B42](advanced/B42/)，对照原理图、铜层和三维视图查看 CAN 接口。

下载后完整解压，用嘉立创 EDA 专业版打开对应目录里的 `.eprj3`，保留同级 pcb 和 sch 文件夹。集成版和旧版即使板号相同，固件和接线也不能混用。旧版仍在 [labs](labs/) 和 [cases](cases/) 中供复现。

## 打样前核对

本轮 30 份工程共 1,268 个器件，核对了 27,258 对二维包络。独立检查器的 150 条提示保留原文和判定。直插 OLED 需另核实屏体高度和引脚顺序。尚未完成实板装配、温升和精度测试。

[逐板数据](docs/fab/stm40.csv) · [原始提示及判定](docs/fab/stm40-slots.csv) · [空脚用途](docs/fab/stm40-nc.csv) · [器件方向](docs/fab/stm40-angles.csv) · [视频与字幕](docs/demo/) · [原版部署指南](docs/WishBoard.docx)

## 从一句需求生成电路

> “做一块单节锂电池供电、Type-C 充电的呼吸灯板，每秒呼吸一次，预算 15 元。”

WishBoard 把这句话拆成供电、充电、定时和 LED 驱动四个模块。你可以打开原理图检查接线，把节奏改慢并增加测试点，也可以查出哪条要求让工程无法生成。

上方的定时电路命令行示例覆盖 **USB-C 取电、单节锂电充电、TLC555 定时与 LED 驱动**。工程库另收录 STM32 采集、通信、监测板和布线变体。它们由专用脚本构建，可在嘉立创 EDA 专业版继续编辑。全部板卡仍待实物验证。

[![B42 原理图、PCB 走线与三维视图的录屏预览](docs/showcase/eda.gif)](advanced/B42/)

*嘉立创 EDA 专业版实录 · [B42 四层 CAN 采样板](advanced/B42/README.md) · 55 个器件，42 个网络。沿 U5 找到 R22 与总线接口。55 个器件均已绑定三维模型。*

**三维预览缺件时**　先确认客户端联网，等模型加载后旋转视角，检查连接器、屏幕后方的器件。可在 [1,723 个位号](docs/fab/assembly40.csv) 中查模型编号，与原理图、PCB 的器件属性比对。运行 `python tools/assembly40.py` 可复查绑定。表中 28 种模型按外形复用，无法证明原厂尺寸或装配公差。

[查看原版 40 板的三维实录与检查结果](docs/inspection.md) · [查看三维装配与布线复核](docs/3d.md) · [40 板逐板数据](docs/fab/models.csv) · [11 块主控板改版对照](docs/fab/routing.csv)

*三维预览用于检查方向和空间，打板前请核对外壳、插拔路径和实际料号。*

## 先试一次

桌面版用户可直接按[使用说明](docs/desktop/)操作。以下命令用于原有的定时板工作台。

完成上方离线案例后，在仓库根目录继续运行。

~~~powershell
python agent/host_review.py
python agent/workbench.py
~~~

打开 [本地工作台](http://127.0.0.1:8765)，选择 A。试算只改变参数，右侧板图保留已保存的工程。按 Ctrl+C 停止服务。

| 让灯慢一点 | 检查频率偏差 | 试试 1 元预算 |
|:---|:---|:---|
| 设为 0.5 Hz，勾选 OUT 测试点 | 将 A 调到 2 Hz | 保留 2 Hz，预算改为 1 元 |
| C5 为 10 µF，标称 0.48 Hz，增加 TP1 | C5 为 2.2 µF，标称 2.182 Hz，偏差约 9.1%，超出 8% | 低于 12 元初筛阈值，拒绝生成。阈值并非实际采购价 |

## 从原理图到制板文件

| [A · 呼吸灯原理图](cases/A/out/sch.png) | [B · 增加测试点后的 PCB](cases/B/out/pcb.png) |
|:---:|:---:|
| [![案例 A 原理图](cases/A/out/sch.png)](cases/A/out/sch.png) | [![案例 B 板图](cases/B/out/pcb.png)](cases/B/out/pcb.png) |

[查看改版差异](cases/B/diff.json) · [查看供电计算](cases/A/power.json) · [查看 C 的拒绝原因](cases/C/refusal.json) · [下载整库 ZIP](https://github.com/dreamnotenough/wish2board/archive/refs/heads/main.zip)

解压后，双击项目根目录的 `index.html` 筛选板号。用嘉立创 EDA 专业版打开所选板卡 `out` 内的 `.eprj3`，保留同级 `pcb` 与 `sch` 目录。在 `manufacture` 中查找物料表、坐标和 Gerber。

| [B22 · 双层采集与参考输出](advanced/B22/) | [B42 · 四层 CAN 采样](advanced/B42/) | [B62 · 六层远端监测](advanced/B62/) |
|:---:|:---:|:---:|
| [![B22](advanced/B22/out/pcb.png)](advanced/B22/out/pcb.png) | [![B42](advanced/B42/out/pcb.png)](advanced/B42/out/pcb.png) | [![B62](advanced/B62/out/pcb.png)](advanced/B62/out/pcb.png) |
| [原理图](advanced/B22/out/sch.png) · [固件](advanced/B22/firmware/) | [原理图](advanced/B42/out/sch.png) · [固件](advanced/B42/firmware/) | [原理图](advanced/B62/out/sch.png) · [固件](advanced/B62/firmware/) |

[全部板卡](docs/boards.md) · [STM32 接线与诊断](advanced/README.md) · [环境终端 AF](advanced/AF/README.md) · [输入端子极性](advanced/power.md) · [基础板测量手册](docs/lab.md)

## 同一题，为什么一次通过，另一次漏项？

把「周期 250 毫秒」换算成 4 Hz，三个助手都做对了。首轮有一个助手在三题中都漏掉了独立灯驱动。补充模块职责后重试，再按同一套规则比对。

| 应用 | 界面显示的模型 | 首轮 | 补充约定后 |
|---|---|---:|---:|
| DeepSeek Harness | DeepSeek-V4.1-Flash Max | [3/3](datasets/hosts/dsh.json) | 未复测 |
| TRAE CN | Seed-Code | [3/3](datasets/hosts/trae.json) | 未复测 |
| WorkBuddy | GLM-5.3-Flash | [0/3](datasets/hosts/wb.json) | [3/3](datasets/hosts/wb2.json) |

12 月 21 日[新一轮复测](datasets/retest/)中，WorkBuddy 的 MiniMax-M4-Highspeed 和 TRAE 的 Seed-2.2-Turbo 首轮各通过 3 题。DeepSeek-V4.1-Flash High 首轮通过 2 题，补充约定后通过 3 题。

只验证需求解析，三题不能代表通用准确率。[查看题目和复现命令](docs/live.md) · [本地模型](docs/recheck.md) · [Codex 样例](datasets/codex-case-a.json) · [历史测试](docs/models-full-names.md)

## 工程检查与限制

原版 40 份工程共 919 个器件，逐板核对了 15,639 对二维包络。6 mil 检查未报错误，另保留 [112 条本地提示](docs/fab/warnings.csv) 和 [324 条原理图提示](docs/fab/schematic.csv)。这些检查无法确认实物装配、温升和通信可靠性。锂电主案例仅考虑带保护的单节电池，充电电流标称约 600 mA，未设独立电源路径管理。请先核对电池规格和极性。上电前请确认极性、测量电源与地的阻值，再用限流电源试机。

[逐板检查表](docs/fab/boards.csv) · [连接器孔位](docs/fab/connectors.csv) · [改版前后对照](docs/dec17.md) · [硬件风险](docs/KNOWN_ISSUES.md) · [复现记录](docs/replay.md)

## 安装完整生成环境

在以上基础上安装 Node.js、[嘉立创 EDA 专业版](https://pro.lceda.cn/)和 [easyeda-eprj3-skill](https://github.com/easyeda/easyeda-eprj3-skill)。本机验证版本为专业版 4.1.126 和生成工具 2.2.11。启动客户端，按本机安装位置设置两个路径。

~~~powershell
python -m pip install openpyxl
git clone https://github.com/easyeda/easyeda-eprj3-skill.git "$HOME/easyeda-eprj3"
$env:EASYEDA_SKILL = "$HOME/easyeda-eprj3"
$env:LCEDA_PRO_CLI = "D:/lceda-pro/lceda-pro.exe"
& $env:LCEDA_PRO_CLI doctor
python agent/pipeline.py --case cases/A --skip-llm
python agent/pipeline.py --case cases/B --skip-llm
python agent/pipeline.py --case cases/D --skip-llm
python agent/pipeline.py --case cases/E --skip-llm
python tools/check_inner_planes.py D/replay E/replay
python tools/check_inner_planes.py D E
python tools/check_release.py
~~~

带 D/replay 和 E/replay 的命令检查刚生成的内层数据。后两条命令检查已入库的文件。此处命令行工具的 EASYEDA_SKILL 指向含 scripts 的仓库根目录。桌面版从源码启动时则需指向 scripts 目录。预期四次生成均为 ok。请保留整个 out 目录，用专业版打开其中的 .eprj3。制造文件在 manufacture，原理图和 PCB 的可编辑数据分别在 sch 和 pcb。用浏览器打开 report.html 看汇总。一次回放约三分钟，依本机环境而定。[复测数据](docs/replay.md)

要试新需求，可以使用已安装的 Ollama 和已下载的本地模型。在仓库下创建独立目录，避免覆盖现有案例。默认模型接口配置见 [agent/llm.py](agent/llm.py)，下面的命令只使用本地模型。

~~~powershell
New-Item -ItemType Directory -Path scratch/myboard -Force
'用 USB-C 给单节锂电池充电，驱动 555 呼吸灯，1 Hz，预算 20 元。' | Set-Content scratch/myboard/wish.md -Encoding utf8
python agent/pipeline.py --case scratch/myboard --model ollama:glm4:9b --no-verify
Get-Content scratch/myboard/contract.json -Encoding utf8
python agent/pipeline.py --case scratch/myboard --skip-llm
~~~

请在最后一步前核对契约。模型可能多加功能，或把周期错当频率。六款本地模型在新题上有四款符合六项预设条件，其中一款另加了锁定项。另附 [OpenAI Codex 会话契约](datasets/codex-case-a.json)。模型仅负责解析，组合、放置、布线、复查与导出由脚本和 EDA 客户端执行。

## 参与和复核

提交问题时请附板号、工程版本、器件位号、复现步骤和检查输出。涉及电气参数请附原厂手册页码。请先移除令牌、账号和电脑私有路径。

[本地预览和部署](docs/DEPLOY-TRAE.md) · [MIT 许可](LICENSE) · [参赛要求](https://oshwhub.com/activities/ai-hardware-tool-ecosystem) · [演示发布说明](docs/demo/upload-copy.md) · [参赛演示与版本记录](docs/demo/)
