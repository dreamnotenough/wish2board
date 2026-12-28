# WishBoard 许愿台

许愿台把中文硬件需求拆成电路模块，检查预算和约束，生成嘉立创 EDA 可编辑工程。输入条件有冲突时，工具会给出拒绝原因。自动生成范围和预制板库分开说明。

[三个可运行案例](#三个可运行案例) · [目标验收表](#目标验收表) · [模型复测与原始答复](datasets/retest/) · [按位号查三维模型](docs/fab/assembly40.csv) · [电路取舍与参考资料](docs/special.md)

## Windows 桌面版 1.2.0

[**下载桌面版**](https://github.com/dreamnotenough/wish2board/releases/download/v1.2.0/WishBoard-x64.exe) · [安装与复现](docs/desktop/) · [实操片 03:53](docs/desktop/desktop.mp4) · [更新与校验值](https://github.com/dreamnotenough/wish2board/releases/tag/v1.2.0)

[下载新板和改版样例](https://github.com/dreamnotenough/wish2board/releases/download/v1.2.0/WishBoard-Examples.zip) · [查看多工程复核与适用条件](docs/desktop/verification-v1.2.md)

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

下文的定时电路命令行示例覆盖 **USB-C 取电、单节锂电充电、TLC555 定时与 LED 驱动**。工程库另收录 STM32 采集、通信、监测板和布线变体。它们由专用脚本构建，可在嘉立创 EDA 专业版继续编辑。全部板卡仍待实物验证。

[![B42 原理图、PCB 走线与三维视图的录屏预览](docs/showcase/eda.gif)](advanced/B42/)

*嘉立创 EDA 专业版实录 · [B42 四层 CAN 采样板](advanced/B42/README.md) · 55 个器件，42 个网络。沿 U5 找到 R22 与总线接口。55 个器件均已绑定三维模型。*

**三维预览缺件时**　先确认客户端联网，等模型加载后旋转视角，检查连接器、屏幕后方的器件。可在 [1,723 个位号](docs/fab/assembly40.csv) 中查模型编号，与原理图、PCB 的器件属性比对。运行 `python tools/assembly40.py` 可复查绑定。表中 28 种模型按外形复用，无法证明原厂尺寸或装配公差。

[查看原版 40 板的三维实录与检查结果](docs/inspection.md) · [查看三维装配与布线复核](docs/3d.md) · [40 板逐板数据](docs/fab/models.csv) · [11 块主控板改版对照](docs/fab/routing.csv)

*三维预览用于检查方向和空间，打板前请核对外壳、插拔路径和实际料号。*

## 先试一次

桌面版用户可直接按[使用说明](docs/desktop/)操作。以下命令用于原有的定时板工作台。

Windows PowerShell 下使用 Git 和 Python 3.11 或更新版本。离线试算使用已保存的输入，无需模型账号和 EDA 客户端。

~~~powershell
git clone https://github.com/dreamnotenough/wish2board.git
Set-Location wish2board
python agent/selftest.py
python agent/host_review.py
python agent/workbench.py
~~~

自检预期 60/60。打开 [本地工作台](http://127.0.0.1:8765)，选择 A。试算只改变参数，右侧板图保留已保存的工程。按 Ctrl+C 停止服务。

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

<details>
<summary>运行 A、B、C 三个案例</summary>

## 三个可运行案例

~~~powershell
python agent/pipeline.py --case cases/A --skip-llm --no-verify
python agent/pipeline.py --case cases/B --skip-llm --no-verify
python agent/pipeline.py --case cases/C --skip-llm --no-verify
~~~

| 案例与输入 | 预期结果 | 可核对的结果 |
|---|---|---|
| [A](cases/A/wish.md) 单节锂电，约 1 Hz，预算 15 元 | composed，C5 为 4.7 µF，标称 1.021 Hz | [原理图](cases/A/out/sch.png) · [电源核算](cases/A/power.json) · [制造文件](cases/A/out/manufacture/) |
| [B](cases/B/wish.md) 降至 0.5 Hz，加输出测试点 | composed，TP1 位于 OUT 端点，板框及已有器件位置不变 | [改版差异](cases/B/diff.json) · [网表](cases/B/out/netcheck.txt) · [工程](cases/B/out/) |
| [C](cases/C/wish.md) 5 元、百瓦 PD 输出和降压 | refused，功能未实现、链路不完整、预算低于筛选阈值 | [原因与替代选项](cases/C/refusal.json) |

读取已有契约会写入各案例的 replay 子目录。去掉 --no-verify 才会启动 EDA。C 的拒单属于预期结果，不调用 EDA。12 元是筛选策略，尚无整板低于 15 元的采购证明。

</details>

<details>
<summary>安装完整生成环境并接入本地模型</summary>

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
python tools/check_inner_planes.py D E
python tools/check_release.py
~~~

预期四次生成均为 ok。请保留整个 out 目录，用专业版打开其中的 .eprj3。制造文件在 manufacture，原理图和 PCB 的可编辑数据分别在 sch 和 pcb。用浏览器打开 report.html 看汇总。一次回放约三分钟，依本机环境而定。[复测数据](docs/replay.md)

要试新需求，可以使用已安装的 Ollama 和已下载的本地模型。在仓库下创建独立目录，避免覆盖现有案例。默认模型接口配置见 [agent/llm.py](agent/llm.py)，下面的命令只使用本地模型。

~~~powershell
New-Item -ItemType Directory -Path scratch/myboard -Force
'用 USB-C 给单节锂电池充电，驱动 555 呼吸灯，1 Hz，预算 20 元。' | Set-Content scratch/myboard/wish.md -Encoding utf8
python agent/pipeline.py --case scratch/myboard --model ollama:glm4:9b --no-verify
Get-Content scratch/myboard/contract.json -Encoding utf8
python agent/pipeline.py --case scratch/myboard --skip-llm
~~~

请在最后一步前核对契约。模型可能多加功能，或把周期错当频率。六款本地模型在新题上有四款符合六项预设条件，其中一款另加了锁定项。另附 [OpenAI Codex 会话契约](datasets/codex-case-a.json)。模型仅负责解析，组合、放置、布线、复查与导出由脚本和 EDA 客户端执行。

</details>

<details>
<summary>验收项和证据</summary>

## 目标验收表

| 目标 | 实现和验收方法 | 状态 |
|---|---|---|
| 拆解需求、选型、预算与结构筛选 | [契约](agent/contract.py)校验字段，[组合器](agent/compose.py)核对功能、层数、预算和板框 | 仅覆盖已实现的定时链路 |
| 输出原理图、PCB、BOM 与制造数据 | [生成器](agent/timer_pipeline.py)构建工程，[制造检查](tools/timer_audit.py)核对位号、坐标、接口槽孔和铜区 | A、B、D、E 已实际回放 |
| 增量改版 | 对比 A 和 B 的器件、位置和网络，改 C5 并增加 TP1 | 设计数据增量变更，重新生成工程 |
| 保留锁定项 | 对照修改前后的板框、引脚网络及位置 | B 锁定板框和原有位置，无安装孔，跳过该项 |
| 电气和制造复查 | [电源核算](agent/power.py)、原理图检查、网表对照、6 mil 本地检查、客户端 DRC、Gerber 反查 | 本地 0 错误、5 警告，未做实物测试 |
| 多层板 | [四层 D](cases/D/out/) 与 [六层 E](cases/E/out/) 交替设置内层 GND 和 VBAT | 客户端多层规则与内层铜区复查通过，待板厂 DFM |
| 失败和复现 | [C 拒单](cases/C/refusal.json)、[六模型新题](datasets/unseen/)、[演示源码](docs/demo/) | 保留反例和错误条件 |

</details>

## 参与和复核

提交问题时请附板号、工程版本、器件位号、复现步骤和检查输出。涉及电气参数请附原厂手册页码。请先移除令牌、账号和电脑私有路径。

[本地预览和部署](docs/DEPLOY-TRAE.md) · [MIT 许可](LICENSE) · [参赛要求](https://oshwhub.com/activities/ai-hardware-tool-ecosystem) · [演示发布说明](docs/demo/upload-copy.md) · [原版视频](docs/demo/wishboard-full.mp4) · [精简版](docs/demo/wishboard-review.mp4)

#嘉立创EDA AI生态热身赛
