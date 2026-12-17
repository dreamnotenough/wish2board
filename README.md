# DreamEDA 许愿台 · WishBoard

[完整演示 · 4 分 05 秒](docs/demo/wishboard-full.mp4) · [精简版](docs/demo/wishboard-review.mp4) · [八板修订与参考资料](docs/dec17.md) · [上一版视频](docs/demo/wishboard-40.mp4) · [Word 查看与部署手册](docs/WishBoard.docx) · [本轮电路和模型验证](docs/review40.md)

**输入一句硬件需求，生成一块可以在嘉立创 EDA 专业版继续编辑的板。** 当前完整生成链路面向 USB-C 充电、单节锂电供电、TLC555 定时和 LED 驱动。第二次许愿可以改变节奏、增加输出测试点并核对锁定项。

[早期演示](https://github.com/dreamnotenough/wish2board/raw/refs/heads/main/docs/demo/wish2board-demo.mp4) · [视频分镜](docs/demo/contact-sheet.png) · [物料核对](docs/bom-parts.md) · [本地工程展厅](index.html) · [逐板检查报告](docs/boards.pdf) · [主案例工程目录](cases/A/out/) · [硬件限制](docs/KNOWN_ISSUES.md) · [模型实测](docs/recheck.md) · [活动页](https://oshwhub.com/activities/ai-hardware-tool-ecosystem)

#嘉立创EDAAI生态热身赛

[40 板复核表](docs/fab/boards.csv) · [9 款 STM32 接线与复现](advanced/README.md) · [直流供电极性](advanced/power.md) · [增量改版记录](advanced/revision.json)

本轮检查 919 个器件、15,639 对二维包络，6 mil 检查无错误。[112 条本地提示](docs/fab/warnings.csv)和 [324 条原理图提示](docs/fab/schematic.csv)保留供复核。未实物试装或通电。早期截图、视频及生成统计以其当时的版本为准。

**40 份可编辑工程**，其中基础集 30 份涵盖 2、4、6 层，包含主案例改版和布线变体。新增样板以脚本搭建，完整自然语言生成能力范围见上文。

**环境终端**　[AF 环境采集与显示终端](advanced/AF/README.md)独立于 30 个基础案例，包含 STM32F103C8T6 工程、SHT30 与 SSD1306 模块接线、串口例程和已编译 HEX。视频和自动统计仍按基础集展示。

[新增九款 STM32 板](advanced/README.md)，二、四、六层各三块，配诊断固件和制板文件。[8 块直流输入修订](advanced/power.md)采用 9 个 MX128L 直插端子，Q 和 AF 的 6 组扩展接口也改成直插排针。基础集保留 81 个 PH 贴片座。按[装配说明](docs/fab/assembly.md)与[每板引脚表](docs/fab/placement.csv)验收。原理图规则提示另见[逐项记录](docs/fab/schematic.csv)。所有工程仍处于设计验证阶段。

[30 板选型与测量手册](docs/lab.md) · [原理图总览](docs/images/sch-boards-30.png) · [PCB 总览](docs/images/boards-30.png) · [逐板工艺复核](docs/fab/README.md) · [66 条警告明细](docs/fab/warnings.csv) · [标称计算](docs/calculations.md) · [设计参考](docs/sources-v3.md)

![案例 B 的可编辑板图，左侧为 USB-C，右侧为定时与驱动](cases/B/out/pcb.png)

## 先试一次

Windows PowerShell 下安装 Python 3.11 或更新版本和 Git，运行以下命令。离线试算只使用标准库，无需模型账号和 EDA。

~~~powershell
git clone https://github.com/dreamnotenough/wish2board.git
Set-Location wish2board
python agent/selftest.py
python agent/workbench.py
~~~

自检预期 58/58。打开 [本地许愿台](http://127.0.0.1:8765)，选 A，把频率改为 0.5 Hz，勾选增加 OUT 测试点，点“运行试算”。应看到 C5 为 10 µF，理论频率 0.48 Hz，器件数从 20 增至 21。选 B 查看对应的已生成板图和报告，选 C 查拒单原因。按 Ctrl+C 退出。试算时仅重算参数，右侧显示仓库保存的截图。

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

![案例 A 的四个原理图分区](cases/A/out/sch.png)

## 硬件边界

本地展厅请在克隆后使用浏览器打开仓库根目录 index.html。

主板 44.45 × 27.94 mm。低压定时器采用 TI TLC555CDR，USB-C 使用 TYPE-C-31-M-12。仅考虑带保护的单节锂电池。充电电流标称约 600 mA，先核对电池倍率、极性、输入电流能力与温升。灯效和充电终止行为尚未实测。五条警告见 [本地原始输出](cases/A/out/drc.json)，该历史文件名的内容为文本。36 处固定槽已加宽焊环，已核对 87 个空脚和 176 个机械固定焊盘。88 个两针座全部改为 JST PH 立式贴片 C160352，取消 176 个原插件孔。[包络与接口表](docs/fab/placement.csv)列出引脚定义。请按[装配选型](docs/fab/assembly.md)采购，并核对[逐孔结果](docs/fab/connectors.csv)。请勿直接批量下单。

K、N 是同一设计的布线变体。P、Q 的 6 mil 间距问题已处理，仍须复核电流能力、晶振及未接引脚。新版 T 为热敏电阻电桥，旧降压版本已撤下。所有工程均未经实物测试。[逐板风险](docs/KNOWN_ISSUES.md)优先于历史展厅、旧文章及早期演示。

[许可协议 MIT](LICENSE) · [提交核对](docs/submit-checklist.md) · [视频发布文案](docs/demo/upload-copy.md)
