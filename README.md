# WishBoard 许愿台

用嘉立创 EDA 打开电路，用 STM32 读取传感器，再把测量数据送到浏览器。推荐目录收录 **40 份工程，其中 23 份带 STM32**。另保留 12 份基础实验，便于比较和复现。

[**选测控题目**](labs/README.md)　·　[**浏览工程库**](docs/boards.md)　·　[下载项目](https://github.com/dreamnotenough/wish2board/archive/refs/heads/main.zip)　·　[观看演示 · 03:30](https://github.com/dreamnotenough/wish2board/raw/refs/heads/main/docs/demo/wishboard-live.mp4)　·　[模型复测](docs/live.md)

| [智能花盆 · 六层](labs/L12/) | [比率式电阻表 · 四层](labs/L2/) | [称重计数 · 双层](labs/L7/) |
|:---:|:---:|:---:|
| [![花盆控制器顶层](labs/L12/pcb.png)](labs/L12/) | [![电阻表顶层](labs/L2/pcb.png)](labs/L2/) | [![电子秤顶层](labs/L7/pcb.png)](labs/L7/) |
| 缺水停泵、浇灌限时、补光 | 比较激励与分压读数 | 去皮、砝码校准、计件 |

## 先跑一次水位实验

<table><tr><td width="52%"><a href="labs/monitor.png"><img src="labs/monitor.png" alt="浏览器显示模拟水位及历史曲线"></a></td><td>

1. 下载并完整解压仓库，用 Edge 或 Chrome 打开 `labs/monitor.html`。
2. 点 **演示水位曲线**，观察峰值和低限报警，导出 CSV。
3. 打开 [L1 接线说明](labs/L1/)，核对模块和电平，再用嘉立创 EDA 专业版打开对应工程。

[12 个应用与验收步骤](labs/README.md) · [固件源码](labs/firmware/) · [检查明细](labs/resolution.csv)

</td></tr></table>

这些应用从五种已有主板派生，使用 STM32F103C8T6 或 CBT6，传感器、显示和功率驱动按项目外接。各板附嘉立创三维双视角与原理图。当前已做静态检查和模拟测试，未验证实板精度与可靠性。

[繁星若尘演示与字幕](docs/demo/README.md) · [原版查看与部署指南](docs/WishBoard.docx) · [六层结构示意](docs/showcase/cover.png)

## 从一句需求生成电路

> “做一块单节锂电池供电、Type-C 充电的呼吸灯板，每秒呼吸一次，预算 15 元。”

WishBoard 把这句话拆成供电、充电、定时和 LED 驱动四个模块。你可以打开原理图检查接线，把节奏改慢并增加测试点，也可以查出哪条要求让工程无法生成。

完整生成链路目前覆盖 **USB-C 取电、单节锂电充电、TLC555 定时与 LED 驱动**。工程库另收录 STM32 采集、通信、监测板和布线变体。它们由专用脚本构建，可在嘉立创 EDA 专业版继续编辑。全部板卡仍待实物验证。

[![B42 原理图、PCB 走线与三维视图的录屏预览](docs/showcase/eda.gif)](advanced/B42/)

*嘉立创 EDA 专业版实录 · [B42 四层 CAN 采样板](advanced/B42/README.md) · 55 个器件，42 个网络。沿 U5 找到 R22 与总线接口。55 个器件均已绑定三维模型。*

[查看原版 40 板的三维实录与检查结果](docs/inspection.md) · [查看三维装配与布线复核](docs/3d.md) · [40 板逐板数据](docs/fab/models.csv) · [11 块主控板改版对照](docs/fab/routing.csv)

*三维预览用于检查方向和空间，打板前请核对外壳、插拔路径和实际料号。*

## 先试一次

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
