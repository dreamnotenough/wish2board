# DreamEDA 许愿台（WishBoard）

12 块可直接打开的嘉立创 EDA 工程（2 / 4 / 6 层；单板、三通道、四通道），每块都带逐项体检报告与可下单的 Gerber/BOM。

| 入口 | 地址 |
|---|---|
| 在线展厅（12 块板总览） | https://37ogpuyyp8kixvzb7ga.traesite.cn/ |
| 参赛专题页（单页、无需登录） | https://37ogpuyyp8kixvzb7ga.traesite.cn/contest/ |
| 演示视频（4:23，1080p 配音字幕） | [docs/demo/wish2board-demo.mp4](docs/demo/wish2board-demo.mp4) |
| 交付清单（逐板文件与校验） | [docs/DELIVERY.md](docs/DELIVERY.md) |

[![selftest](https://github.com/dreamnotenough/wish2board/actions/workflows/selftest.yml/badge.svg)](https://github.com/dreamnotenough/wish2board/actions/workflows/selftest.yml)
[![演示视频](https://img.shields.io/badge/演示视频-4:23_配音字幕_1080p_开场结束卡-2C7AC0)](docs/demo/wish2board-demo.mp4)
[![案例](https://img.shields.io/badge/案例-12_可复跑-5FD08A)](cases)


## 当前状态（2026-12-12）

| 指标 | 数值 | 复核方式 |
|---|---|---|
| 可打开工程 | **12 块**（2 层 10 / 4 层 1 / 6 层 1） | `cases/<id>/out/*.eprj3` |
| 走线 / 过孔 | **2,218 / 1,195** | `python tools/check_delivery.py` |
| 本地 DRC（6 mil 规则） | **11/12 零 error**（E 1 条） | `drc.js --dir cases/<id>/out --clearance 4` |
| 客户端 DRC（JLC 规则集） | **9/12 零违例**（E 5 条、K 2 条、N 2 条） | `python tools/client_drc.py <id>` |
| 判定规则 / 自检 | **38 条 / 49 项** | `python agent/selftest.py` |
| 已知 8 条残余 | 性质与处置见 [docs/KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md) | 已判为「接受不修」，含打样检查项 |

> **口径说明（评审可对照）**：`走线/过孔` 取 `.epcb2` 里的 `LINE`/`VIA` 记录数；客户端 DRC 输出里的
> "83 vias" 会把 4 个插件孔焊盘也计入（E 板 79 vs 83），两者差 4 属统计口径不同。
> 客户端 DRC 的 `count` 字段是"规则分组数"，本仓库报的是**违例条目数**（`errors` 数组长度，E 5 / K 3）。

> 一句话许愿，交一块能打样的板。2026 嘉立创EDA AI 生态热身赛参赛作品（AI Agent 赛道）。
> 报名项目名：**DreamEDA 许愿台：把愿望变成工程**；仓库名 `wish2board`，代码里的产品名是 WishBoard。
> 话题：#嘉立创EDA AI生态热身赛 #嘉立创EDA CLI API AI硬件开发工具生态热身赛

许愿板把「需求 → 契约 → 电路 → 工程 → 检查 → 制造文件」整条链路交给 Agent；人只做两件事：说出愿望、判断结果对不对。

```
一句愿望 ──► wish.json 契约 ──► 功能块组合 ──► .eprj3 工程 ──► 双道 DRC ──► Gerber / BOM
（自然语言）  （白名单+硬约束）   （确定性脚本）   （原理图+PCB）    （本地6mil+嘉立创口径）（可直接下单）
```

## 12 块板一览

![12 块板：2 层 / 4 层 / 6 层 / 16P](docs/images/boards-12.png)

![12 块板的原理图](docs/images/sch-boards-12.png)

| 板 | 层 | 器件(焊盘) | 走线 | 过孔 | 铺铜 | 本地 DRC | 客户端 DRC |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A 单板呼吸灯 | 2 | 54 | 150 | 139 | — | 0 error / 2 warn | **0** |
| B 增量改版 | 2 | 54 | 154 | 160 | — | 0 error / 2 warn | **0** |
| D 四层 | 4 | 54 | 140 | 163 | — | 0 error / 2 warn | **0** |
| E 六层 | 6 | 54 | 163 | 184 | — | 1 error / 2 warn | 5 |
| K 16P 取电 | 2 | 64 | 177 | 142 | — | 0 error / 2 warn | 2 |
| L 三通道 | 2 | 97 | 345 | 691 | 内层 2 面 | 0 error / 1 warn | **0** |
| M 四通道 | 2 | 126 | 456 | 590 | 内层 2 面 | 0 error / 1 warn | **0** |
| N 16P 小座 | 2 | 64 | 163 | 137 | — | 0 error / 2 warn | 2 |
| P 直插版 | 2 | 48 | 158 | 232 | — | 0 error / 1 warn | **0** |
| Q STM32 双控 | 2 | 88 | 168 | 160 | — | 0 error / 2 warn | **0** |
| R 双路电源 | 2 | 30 | 71 | 163 | — | 0 error / 1 warn | **0** |
| T 呼吸灯 V2 | 2 | 31 | 73 | 320 | — | 0 error / 1 warn | **0** |
| **合计** | | | **2218** | **3081** | | | **9/12 零违例** |

> 表格由 `python tools/update_readme_table.py` 现场生成：**本地 DRC** 用 `drc.js --clearance 4`，**客户端 DRC** 数 `cases/<id>/out/drc-client.json` 里的 errors（嘉立创客户端 `JLCPCB Capability` 规则集）。
> 客户端 0 违例的是 A/B/D/L/M/N/P/Q/R/T 十块；只剩 E 5 条、K 3 条，全部是**转换封装的内部几何**（E 的 TP4056/USB-C 封装、K 的 16P USB-C Slot），逐条列在 [docs/KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md)。

## 先看这个：在线展厅 / 数据集

- **展厅（单文件，离线可开）**：`index.html` —— 案例卡片、五道闸门流水线、原理图重排前后对照、22 个模型矩阵（9 API + 7 宿主 + 6 本地）、数据集入口，页面上的数字全部由 `cases/*/report.json` 生成，可逐条核对。
  公网版：`https://dreamnotenough.github.io/wish2board/`（仓库根目录已放 `index.html`，开启 Pages 即生效，步骤见文末）。
- **数据集（可复算的 CSV）**：`datasets/` —— `rules.csv`（38 条判定：5 闸门 + 10 契约字段 + 14 DRC + 9 电源；拒单判定内嵌在契约字段里）、`cases.csv`（13 行：A–T 各案例实测数字）、`models.csv`（16 行：9 API + 7 宿主）、`local-models.csv`（6 个 Ollama 本地模型）。
  重新生成：`python tools/make_dataset.py`；重建展厅：`python tools/make_dashboard.py`。

## 评审 60 秒路径

不想读整篇的话，按这四步看，每步都能点开核对：

1. **数字** → 下面「三个案例的真实结果」表，每个数字对应 `cases/<id>/report.json` 与 `out/` 里的原始输出。
2. **能跑吗** → `python agent/selftest.py`（49 项断言，不联网、不装客户端），或看 Actions 的 `selftest` 徽章。
3. **模型兼容** → `docs/models.md`（9 API 模型 / 7 厂商）+ `docs/trae-validation.md`（Trae 宿主内 7 个模型实测）+ `agent/matrix_local.py`（本地 6 模型离线复跑）。
4. **赛规逐条** → `docs/compliance-audit.md`（提交要求 / 兼容性 / 硬规则 → 证据 → 状态）。

提交页每个字段怎么填、写成什么样，见 [`docs/submission-fields.md`](docs/submission-fields.md)。

## 一句话跑一个案例

```bash
# 依赖：嘉立创EDA 专业版 4.1.70+（实测 4.1.126）、Node 18+、Python 3.10+
export LCEDA_PRO_CLI="$LCEDA_PRO_CLI"     # 客户端 CLI 路径
export EASYEDA_SKILL="D:/<本地 skill 目录>/easyeda-eprj3"

python agent/pipeline.py --case cases/A
python tools/reproduce_case.py A --widen   # 一键复现该板全部交付物（含铺铜/丝印/客户端 DRC） --model "Qwen3.8-Flash (0.52x)"   # 许愿 → 出图（约 3 分钟）
python agent/pipeline.py --case cases/B --model "Qwen3.8-Flash (0.52x)"   # 增量改版 + lock 校验
python agent/pipeline.py --case cases/C --model "Qwen3.8-Flash (0.52x)"   # 不可行 → 拒单 + 替代方案
python agent/matrix.py  --case cases/A                                    # 多模型兼容矩阵
```

模型 key 从环境变量 `BAOMIAO_API_KEY` 或 `$DSH_HOME/.credentials.yaml` 读取，**不进仓库**（仓库里只有 `.env.example`）。

## 文档索引

> 板子是怎么重排、怎么布线、丝印与铺铜规则、2/4/6 层各自的证据：见 [docs/pcb-layout.md](docs/pcb-layout.md)。 视频 4 分 23 秒、12 种转场、配音+字幕，见 [docs/demo/](docs/demo/)。

| 文档 | 读者 | 内容 |
| --- | --- | --- |
| [`docs/bom-parts.md`](docs/bom-parts.md) | 评审 / 采购 | **逐个器件的料号（LCSC）**、封装与「待确认」项及原因；同源 CSV 在 `datasets/parts.csv` |
| [`docs/board-audit.md`](docs/board-audit.md) | 评审 | 板级一致性审计：design 与板上位号双向对齐、丝印是否贴器件、料号覆盖 |
| [`docs/ir.md`](docs/ir.md) | 评审 | 设计意图 IR 与语义差分：A→B 到底改了什么（器件/网络/锁项） |
| [`docs/review/index.html`](docs/review/index.html) | 评审 | **评审台**：四工程指标、多模型评审、三份换件判定、对照图与审计，一页看完 |
| [`docs/review/README.md`](docs/review/README.md) | 评审 | PCB 评审两件工具（版本 diff + 规则自检）与三块板的全项结果 |
| [`docs/reference-notes.md`](docs/reference-notes.md) | 评审 | 参考过的第三方板子、学到什么、读完即删的处置；含「空 epcb2 = 312 B」的对照 |
| [`docs/plane-cuts.md`](docs/plane-cuts.md) | 评审 | 内层平面被信号线切开的面积占比；D 1.24%、E 0.65%，含「不能简单删线」的实测 |
| [`docs/router-v2.md`](docs/router-v2.md) | 评审 | 布线器 v2 的规则模型、与 v1 的差异表、6 层实测结果与未完成项 |
| [`docs/acceptance.md`](docs/acceptance.md) | 评审 | 干净克隆验收：自检 49/49、产物校验、内层走线 FAIL 说明与复现命令 |
| [`docs/validation-report.md`](docs/validation-report.md) | 评审 | 逐案例核对「产物可用」：层数↔Gerber 内层、钻孔、DRC、BOM 料号、铺铜（`python tools/validate_artifacts.py` 可复算） |
| [`docs/routing-quality.md`](docs/routing-quality.md) | 评审 | 布线质量四条量化指标（段数/过孔/总长/顶层占比）+ 内层平面被走线切碎的真问题 |
| [`docs/library-check.md`](docs/library-check.md) | 评审 | 每个器件的符号/封装来源：系统库器件、库封装、自画件；含换库件的实测结论 |
| [`docs/design-notes.md`](docs/design-notes.md) | 懂电路的评审 | 每个数值的来处：充电电流、555 频率、呼吸 RC、LED 限流、布局约束、刻意没做的事 |
| [`docs/submission-copy.md`](docs/submission-copy.md) | 参赛者（填提交页时） | 项目名、一句话介绍、280 字简介、5 条亮点，直接复制 |
| [`docs/submit-checklist.md`](docs/submit-checklist.md) | 参赛者（交卷自查） | 赛规逐条 → 证据 → 待办 |
| [`docs/video-script.md`](docs/video-script.md) | 录制者 | 3–5 分钟分镜、旁白、录制清单；含已渲染的图文版说明 |

> 成片结构：开场卡（赛事/标题）→ 15 页实录（旁白 + 章节卡 + xfade）→ 结束卡（仓库 / 展厅 / 复现命令）。 720p 部署版 `docs/demo/wish2board-demo-720p.mp4`（8.2 MB，站点 10 MB 单文件上限内）。
| [`docs/demo/wish2board-demo.mp4`](docs/demo/wish2board-demo.mp4) | 评审 / 参赛者（上传） | **成片（配音 + 字幕）**：1920×1080 / 4 分 24 秒 / 24.7 MB，旁白 Edge TTS `zh-CN-XiaoxiaoNeural`（晓晓）、字幕按旁白文本排，QC 五项全过；720p 版 8.2 MB 用于线上 |
| [`docs/demo/wish2board-demo-silent.mp4`](docs/demo/wish2board-demo-silent.mp4) | 评审（静音版） | 早期静帧版：2 分 56 秒 / 10.5 MB，无配音无字幕，留作对照 |
| [`docs/demo/vo/script.json`](docs/demo/vo/script.json) · [`docs/demo/vo/narration.srt`](docs/demo/vo/narration.srt) | 字幕维护者 | 13 段旁白原文与时间轴字幕，改文案后重跑一条命令即可 |
| [`docs/jianying-project.md`](docs/jianying-project.md) | 后期编辑者 | **剪映可编辑工程**：13 段画面 + 11 个原生转场 + 53 条字幕 + 旁白一条，`bash tools/make_jianying_draft.sh` 可重建 |
| [`docs/video-tooling.md`](docs/video-tooling.md) | 评审 / 二次开发者 | 视频工具调研：剪映四条自动化路线哪条能用、喵影 skill、素材库与配音字幕选型 |
| [`docs/demo-slides.html`](docs/demo-slides.html) | 录制者 | 13 页演示放映页：←/→ 翻页、A 自动播（16 秒/页，13 页约 3.5 分钟）、F 全屏，直接录屏 |
| [`docs/models.md`](docs/models.md) | 评审（兼容性加分） | 22 个模型实测表（9 API + 7 宿主 + 6 本地）与判定口径 |
| [`docs/trae-validation.md`](docs/trae-validation.md) | 评审（Agent 宿主） | 在 Trae 宿主内跑两个模型，同一套校验、原始输出 |
| [`docs/compliance-audit.md`](docs/compliance-audit.md) | 评审 / 参赛者（自查） | 赛规逐条 → 证据 → 状态，含明确缺口 |
| [`docs/positioning.md`](docs/positioning.md) | 评审 | 与群友作品（easyboard / eprj3-lens）的对照、这轮补了什么、四层板验收门槛 |
| [`docs/app.html`](docs/app.html) | 评审 / 参赛者 | **静态控制台**：案例卡片、产物链接、愿望→命令生成器（双击即开，不起服务） |
| [`docs/datasets.md`](docs/datasets.md) | 评审 | 多层板公开数据清单（PCBKit / PCB-Bench / pcb-layout-vlm / pcbworld）+ 本项目的证据链边界 |
| [`docs/datasets-downloaded.md`](docs/datasets-downloaded.md) | 评审 / 复现者 | 已下载到本机的公开数据集：来源、大小、SHA-256、内容与许可 |
| [`docs/overseas-peers.md`](docs/overseas-peers.md) | 评审 | 海外同类项目对照（KiCad/Altium/EasyEDA 的 Agent 方案）与结论 |
| [`docs/submission-fields.md`](docs/submission-fields.md) | 参赛者（填提交页时） | 逐字段可复制文案：仓库地址、目标完成情况、厂商写法、勾选前自检 |
| [`docs/setup.md`](docs/setup.md) | 复现的人 | 环境、跑法、6 个易错点、上云的三条 GUI 路径 |

## 长什么样

案例 A 生成后，客户端截出来的原理图与 PCB（脚本自动抓图，未人工修改）：

| 原理图（555 定时 + 充电 + LED 驱动） | PCB（2 层，2150×1250 mil，6/6 mil） |
| --- | --- |
| ![](docs/images/case-A-schematic.png) | ![](docs/images/case-A-pcb.png) |

板子的第二轮重做（2026-12-08）：布局按焊盘外框重排、客户端自动布线、补齐丝印，并加了 6 层版本。

| 2 层定稿（案例 A） | 6 层跑通（案例 E） |
| --- | --- |
| ![](cases/A/out/shots/pcb.png) | ![](cases/E/out/pcb.png) |

案例 B 是同一个工程改版后的样子（C5 换 10 µF、OUT 加 TP1），可以对照看「只改了该改的」：

| 原理图 | PCB |
| --- | --- |
| ![](docs/images/case-B-schematic.png) | ![](docs/images/case-B-pcb.png) |

改版到底动了多少？把两张 PCB 截图逐像素相减，**整块板只有 304 个像素不同**——新增 TP1 的丝印与焊盘；C5 是 0603 同封装换值，PCB 上看不出，体现在 BOM 与网表（4.7µF→10µF）。板框、走线、其余器件位置逐像素一致，这是「锁定项不许动」最直观的证据：

![案例 B 改版差异](docs/images/case-B-diff.png)

每个案例还会自动生成一份**可离线打开的体检报告**：`cases/A/out/report.html`、`cases/B/out/report.html`、`cases/C/out/report.html`。内容是闸门状态、愿望解析、改版差异、锁定项校验、检查明细、原理图与 PCB 截图、复现命令，数字与 `report.json` 一一对应，可以直接发给评审或在浏览器里打印成 PDF。

![案例 A 体检报告](docs/images/case-A-report.png)

## 六个案例的真实结果（2026-12-05 首跑 / 2026-12-08 板子重做后复跑）

| 案例 | 许愿 | 结果 | 关键证据 |
| --- | --- | --- | --- |
| A 合规愿望 | 锂电供电、Type-C 充电的 555 呼吸灯，1 Hz | ✅ 生成工程并导出 | 网表 `52 pins` 一致；本地 DRC（6 mil）**0 error**；客户端 DRC `JLCPCB Capability(Two Layers Board)` **passed=true**；Gerber 14 文件 23,032 B；BOM 7,228 B |
| B 增量改版 | 在 A 上把频率降到 0.5 Hz、OUT 加测试点，板框与器件位置不许动 | ✅ 改版并复验 | C5 `4.7uF→10uF`、新增 TP1 贴到已有 OUT 铜箔上；网表 `53 pins` 一致；本地/客户端 DRC 全过；Gerber 23,248 B；`lock` 三项校验 0 违规 |
| C 不可行愿望 | 5 元以内 4 层板 + USB PD 100W + 3.3V 降压 | ✅ 拒单并给替代 | 4 条理由（`NOT_IMPLEMENTED` / `INCOMPLETE_CHAIN` / `LAYERS` / `BUDGET`）+ 3 条改写建议；**不生成工程**，12.4 s 出结论 |
| E 六层愿望 | 同一块呼吸灯，改成 6 层板 | ✅ 叠层与内层平面跑通 | Inner1–4（id 15–18）全部 `use:true`；15/17 GND、16/18 VBAT 边界已写；131 tracks / 8 vias / 6 pours；本地 DRC（4 mil）0 error / 2 warn；24 个缝合孔、6 块铺铜；Gerber 40,068 B |
| D 四层愿望 | 同一块呼吸灯，改成 4 层板 | ✅ 生成通过、内层平面**已由脚本填出** | 铜层 `1/2/15/16` 启用；GND@15 = 116 块填充、VBAT@16 = 84 块（`tools/pour_fill.js` 生成，`FILL` 记录可复核）；本地 DRC 0 error / 2 warn；24 个缝合孔（异网避让后落位）、200 块铺铜；Gerber 42,580 B |
| K 16P 取电 | 同一块呼吸灯，J1 换成 16 pin USB-C（D+/D-、SBU、CC1/2、全部 VBUS/GND） | ✅ 16 针全连通 | 网表 `62 pins` 一致；壳孔 4 个接地并在板外扇出；`145 tracks / 7 vias`；铺铜后本地 DRC（4 mil）**0 error** / 6 warn；Gerber 48,368 B；BOM 7,279 B |

> 上表是 12-05 首跑 / 12-08 板子重做时的记录；**12-11 之后的当前数字**（12 块板、逐板 DRC、铜块/过孔/Gerber 字节）见 `docs/DELIVERY.md §2` 与 `docs/PROGRESS.md §3.7`。

各案例目录里有 `wish.md`（人写）、`contract.json`（解析结果+耗时）、`design.json`、`diff.json`、`report.json`、`out/`（工程、Gerber、BOM、截图、两份 DRC 原始输出）。C 没有 `out/`，这是设计意图。

![2 层 / 4 层 / 6 层：同一份 placement，只改叠层](docs/images/boards-8.png)

三块板是**同一份 placement、同一套丝印**，只改 `board.layers` 与内层平面分配——「换层数不改设计」的直接证据。
每个产物旁边都有 `out/finish-note.json`（tracks / vias / pours / DRC / 字节数），总清单见 [docs/DELIVERY.md](docs/DELIVERY.md)。

案例 D 是**边界证明**而不是第四个「已完成案例」：它证明了 4 层叠层能被生成、被客户端识别、被五道闸门逐项检查，也证明了当前版本焊死在哪一步（覆铜填充只能 GUI）。所以它没有进上面「3 个可复跑案例」徽章的计数。

## 数据集（`datasets/`，全部可复算）

| 文件 | 行数 | 里面是什么 | 怎么来的 |
|---|---|---|---|
| `datasets/rules.csv` | 38 | 判定规则：闸门 5 / 契约字段 6 / DRC 14（D001–D014，含级别与权重）/ 电源 9 / 拒单 4 | DRC 用 `node -e "require('<skill>/scripts/lib/drc.js').RULES"` 导出；契约字段取 `agent/contract.py: FIELDS`；电源九项对 `cases/A/design.json` 实跑 `power.check()` |
| `datasets/cases.csv` | 5 | 每案例：状态、耗时、引脚数、DRC 错/警、评分、Gerber/BOM 字节 | 读 `cases/<id>/report.json`；C 读 `cases/C/refusal.json` |
| `datasets/models.csv` | 16 | 9 API + 7 宿主：通过数、首答时延、tokens | `agent/matrix/matrix.csv` + Trae 宿主记录 |
| `datasets/local-models.csv` | 6 | 本地 Ollama：同愿望同校验，离线复跑 | `python agent/matrix_local.py --all` |

字段含义、来源与复现命令见 `datasets/README.md`。这些数字都能在 `cases/*/report.json` 与 `agent/matrix/matrix.csv` 里找到对应原始输出。

## 多模型兼容矩阵（同一愿望、同一解析器、只换模型）

| 厂商 | 模型（含版本） | 解析 | 首答时延 | tokens |
| --- | --- | --- | --- | --- |
| 阿里通义 | `Qwen3.8-Flash (0.52x)` | PASS | 4.4 s | 1,632 |
| 阿里通义 | `Qwen3.8-Max (4.80x)` | PASS | 11.5 s | 1,690 |
| 智谱 GLM | `GLM-5.3-Flash (0.32x)` | PASS | 4.9 s | 1,411 |
| 智谱 GLM | `GLM-5.3 (3.20x)` | PASS | 5.5 s | 1,552 |
| 月之暗面 Kimi | `Kimi-K2.7 (2.60x)` | PASS | 2.8 s | 1,382 |
| DeepSeek | `Deepseek-V4-Pro (3.60x)` | PASS | 7.7 s | 1,914 |
| MiniMax | `MiniMax-M3 (1.84x)` | PASS | 2.3 s | 1,497 |
| 小米 Mimo | `Mimo-V2.6-Pro (1.20x)` | PASS | 8.0 s | 1,343 |
| Prime | `Prime-Sol (2.00x)` | PASS | 4.0 s | 1,345 |

**API 侧 9 个模型 / 7 家厂商全部通过**（阿里 2、智谱 2、月之暗面、DeepSeek、MiniMax、小米、Prime），**宿主侧 7 个模型全部通过**（Trae CN 内切换），**本地侧 6 个 8B~9B Ollama 模型全部一次通过**（gemma3:4b 1.88 s → deepseek-r1:8b 64.42 s）。明细见 `agent/matrix/matrix.md` 与 `datasets/local-models.csv`。判定不是"模型说行"，而是它的输出必须通过 `agent/contract.py` 的字段与取值校验——同一愿望、同一校验、只换模型。

**Agent 宿主侧另有一份记录**：在 Trae（Agent 模式）里用 `GLM-5.3-Flash`（16 s）与 `DeepSeek-V4.1-Flash`（5 s）对同一句愿望各跑一次，产出的契约用同一条 `python agent/check_contract.py <文件> --case A` 校验，两条都是六项全 PASS，`blocks` 也都落在 `usb-c-sink / li-charger / timer-555 / led-driver`。文件在 `cases/trae/`，步骤在 [`docs/trae-validation.md`](docs/trae-validation.md)——换宿主不换判定。

## 为什么是「许愿」

硬件外包最贵的浪费不在画板，而在「说的和做的不是一件事」：需求口头描述、方案拍脑袋，做完才发现电源不够、封装买不到。许愿板把愿望**先编译成契约**——`wish.json` 里写清功能块、频率、尺寸、成本上限、锁定项和验收项，后面每一步都对着这份契约验收。契约过不了的愿望（5 元做 4 层 PD 板），Agent 直接拒绝并给三条可行改写，而不是硬做一版废板。

## 对齐官方挑战目标

| 官方挑战目标 | 本项目的实现 | 在哪看 |
| --- | --- | --- |
| 拆解功能指标、器件选型、成本与结构约束 | 自然语言 → `wish.json`（白名单字段 + 范围校验，不合格回传模型重试） | `agent/parse.py`、`agent/contract.py`、`cases/*/contract.json` |
| 端到端生成可编辑的原理图、PCB、BOM 与制造文件 | 功能块库 → 组合 → 确定性脚本生成 `.eprj3` → 导出 Gerber/BOM | `agent/library.py`、`agent/compose.py`、`cases/A/out/` |
| 追加/变更需求后做增量改版 | 契约里的 `changes`（set / add_part）只改受影响器件与网络 | `agent/compose.py`、`cases/B/diff.json` |
| 完整保留已锁定的设计约束 | `lock`（板框/安装孔/引脚映射/器件位置）逐项比对，违规即失败 | `lock` 校验输出在 `cases/B/report.json` |
| 闭环复验电气规则、可制造性与受影响指标 | 每次改动重跑：网表一致性 → 本地 6 mil DRC → 嘉立创客户端 DRC → 重新导出 | `agent/verify.py`、两份 DRC 原始 JSON |

## 架构

```
agent/
  contract.py   契约字段白名单 + 校验（模型输出不合格就指出哪一条）
  parse.py      愿望 → 契约（失败回传错误重试一次，成功率可测）
  library.py    功能块库（6 块，proven / draft / planned 三档可信度）
  compose.py    可行性判定（拒单） + 契约 → design.json（改频率/改封装/加块）
  verify.py     生成工程 → 本地 DRC → 客户端 DRC → 导出 → 截图
  pipeline.py   一条命令跑完案例，产物落在 cases/<id>/
  matrix.py     同一愿望跑多家模型，出兼容矩阵
  tools/        编辑器内执行的两段代码：drc.js（嘉立创口径）、export.js（Gerber/BOM）
```

判定与解释分离：**模型只负责把愿望翻成契约**，能不能做、做得对不对，全由规则和检查器说话。这样同一份愿望换模型跑，结论一致。

## 已知限制（不吹）

1. **功能块库只跑通了一条链路**：`usb-c-sink + li-charger + timer-555 + led-driver`（= 555 呼吸灯，18 器件）是 `proven`；`test-point` 是 `draft`（案例 B 已验证加装）；`pd-sink`、`dc-dc` 只登记为 `planned`，被请求时会拒单。
2. **不做自动布线**：铜来自已通过 DRC 的参考布局或客户端布线器；改版时只动受影响部分。布线器按 10 mil 栅格取障碍、净空按 6 mil 预留；本地 6 mil 规则复核 **11/12 板 0 error**（E 1 条），客户端规则 **9/12 零违例**（E 5、K 2、N 2）。见 [docs/pcb-layout.md](docs/pcb-layout.md) 与 [docs/KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md)。
3. **铺铜用 Fill 矩形填充，不是 pour 重建**：`rebuildCopperRegion()` 在 4.1.126 返回 `undefined`，改为按 10 mil 栅格生成 `pcb_PrimitiveFill` 矩形（`POUR_CLEAR=16` mil、只保留与同网铜几何相交的连通块，热焊盘 10 mil 环 / 4×8 mil 辐条）。12 板合计 **4,765 条 FILL 记录 / 4,276 个矩形块**（已清掉零几何墓碑），Gerber 的 `Gerber_InnerLayer*.G1–G4` 非空。见 [docs/pcb-layout.md](docs/pcb-layout.md) 第 4 节与 [docs/PROGRESS.md](docs/PROGRESS.md) §3.19。
4. **线宽按用户板规格分档**：电源网络 24 mil、信号 8–10 mil（用户板实测 电源 24–40 / 信号 8–12 mil）；30 mil 试过会把两条线压到 6 mil 触发 D002，取规格下沿。见 [docs/PROGRESS.md](docs/PROGRESS.md) §3.17。
5. **3 层仍直接拒单**，只支持 2/4/6 层；4/6 层的内层铜由 `tools/pour_fill.js` 生成，不依赖客户端。
6. **内层平面上的走线还在**：客户端布线器会把 6 段（E）/14 段（D）走到内层。我用 `tools/experimental/patch_inner.py` 试过「删内层 + 外层重连」，能把内层清零，但重连后的过孔占位不合格（D001×9）且 VBAT 未全连通（D004），所以**没有并入案例**——宁可留内层线，也不交 DRC 红的板。内层线不影响缝合：`pour_fill.js` 的缝合孔会逐层避让异网铜皮，D/E 均已 0 error。详见 [docs/plane-cuts.md](docs/plane-cuts.md)。
7. **用 API `delete` 删图元会留墓碑**：`.epcb2` 会出现 body 为空的 `LINE||` 记录，DRC 把它当「没有几何的 track」报 `D003 track crosses the board outline`、`at` 为 `[null,null]`。删完必须清理这些行（`tools/experimental/patch_inner.py::clean_tombstones()`）。
8. **不能建"账号云工程"**：`SYS_Project`/`EDA_Project`/`SYS_Cloud` 在 CLI 里查不到，且 CLI 会话是半离线；要传到账号得在客户端「文件 → 另存为/保存到云端」或网页端导入。步骤见 [docs/setup.md](docs/setup.md)。
9. **原理图 lint 只有 50–52/100**：用「每个引脚一根短桩 + 网络标签」的画法，`L010 endpoint touches nothing` 是这种画法的固有告警，网表不受影响。
10. **客户端规则集：9/12 板零违例**：用客户端自己的 `JLCPCB Capability(Two Layers Board)`（铜厚 1oz、安全间距 6 mil）复核，A/B/D/L/M/P/Q/R/T 全过；残留 **E 5 条、K 2 条、N 2 条**。K/N 是 GND 铺铜与**同网络** USB-C 壳脚槽孔的接触（钻孔会钻掉、无短路/爬电风险，属客户端口径差异）；E 是 1 条 5.2/6.0 mil 的 pad-via 与 4 条 `ConnectError`（J1 两枚 GND 电源脚未接铜，但同板 4 个壳脚已接 GND，整板 GND 连通）。两类都要换封装/重画板才能消掉，**判为接受不修**，依据与打样检查项见 [docs/KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md)，决策记录见 [docs/PROGRESS.md](docs/PROGRESS.md) §3.45。

- **铺铜是网格 FILL，不是引擎算出来的整片铜**：本机 CLI/headless 下 `rebuildCopperRegion()` 返回 undefined、POUR 不出铜，多环 FILL 的 API 入参也不可用；原因、复现与两条出路见 `docs/pour-native.md`。

## 没有装 EDA 客户端时能跑到哪一步

生成链路要调用嘉立创 EDA 专业版内置 CLI（4.1.70+，本机实测 4.1.126）。没有客户端或没启动时，`pipeline` 会在开跑前探一次 `doctor`，直接返回 `status: no-client` 并写一份对应报告，不会跑到一半抛栈。

这种机器上仍然能跑的是：`python agent/selftest.py`（49 项判定逻辑）、`python agent/pipeline.py --case cases/C --skip-llm`（拒单判定，不碰客户端）、以及阅读已有的 `cases/*/out/`（工程、Gerber、BOM、截图、DRC 原始输出）。

## 安装步骤（干净机器照这个走）

```bash
# 1) 取代码
git clone https://github.com/dreamnotenough/wish2board.git
cd wish2board

# 2) Python：只用标准库，不需要 pip 装包（3.10+）
python -c "import sys; print(sys.version)"

# 3) 嘉立创EDA 专业版 4.1.70+（实测 4.1.126），确认 CLI 通
"$LCEDA_PRO_CLI" doctor          # 需要 connected:true、versionMatch:true

# 4) 四个官方 Skill（生成/校验 .eprj3 用；详见 docs/setup.md）
git clone https://github.com/easyeda/easyeda-eprj3-skill        ~/.claude/skills/easyeda-eprj3
git clone https://github.com/easyeda/easyeda-cli-skill          ~/.claude/skills/easyeda-cli
git clone https://github.com/easyeda/easyeda-format-skill       ~/.claude/skills/easyeda-format
git clone https://github.com/easyeda/easyeda-enhanced-schematic-skill ~/.claude/skills/easyeda-schematic-net-fanout

# 5) 环境变量（CLI 路径与 skill 目录）
export LCEDA_PRO_CLI="$LCEDA_PRO_CLI"
export EASYEDA_SKILL="$HOME/.claude/skills/easyeda-eprj3"

# 6) 不碰客户端的自检（先确认判定逻辑没问题）
python agent/selftest.py                      # 期望：49/49 通过
```

模型 key 只在跑真实解析时需要：`BAOMIAO_API_KEY`（或 `DSH_CREDENTIALS` 指向 `.credentials.yaml`），也可换任意 OpenAI 兼容端点（`WISHBOARD_BASE_URL`）。仓库里只有 `.env.example`，不含任何密钥。

## 三个案例的预期结果

| 案例 | 一条命令 | 预期结果（少一项就算失败） |
| --- | --- | --- |
| A 合规愿望 | `python agent/pipeline.py --case cases/A
python tools/reproduce_case.py A --widen   # 一键复现该板全部交付物（含铺铜/丝印/客户端 DRC） --model "<模型>"` | 契约 4 块 / `frequency_hz=1.0`；`netcheck` **52 pins** 一致；本地 6 mil **0 error**；客户端 DRC **passed=true**；导出 **14 个 Gerber + BOM**；总耗时约 3 分钟 |
| B 增量改版 | `python agent/pipeline.py --case cases/B --model "<模型>"` | `diff.json` 只有两项（`C5 4.7uF→10uF`、新增 `TP1`）；**53 pins**；本地 0 error；客户端 passed；`lock` 三项 **0 违规** |
| C 不可行愿望 | `python agent/pipeline.py --case cases/C --model "<模型>"` | 12 秒左右返回**拒单**：4 条理由（`NOT_IMPLEMENTED`/`INCOMPLETE_CHAIN`/`LAYERS`/`BUDGET`）+ 3 条替代；**不生成工程**；写 `refusal.json` |
| D 四层愿望 | `python agent/pipeline.py --case cases/D --model "<模型>"` | `board.layers=4`；铜层 1/2/15/16 启用；**52 pins**、本地 0 error、客户端 passed、导出 Gerber；`out/pour-fill.json` 记录内层填充块数与 `createdFills` |

没有 EDA 客户端时，A/B 会返回 `status: no-client`（不是崩溃），C 与 `selftest.py` 仍可跑。

## 安装与依赖

- 嘉立创EDA 专业版 **4.1.70+**（实测 4.1.126，`lceda-pro doctor` 需 `connected:true`）；CLI 的输出**只能用 Git Bash/WSL 捕获**，PowerShell 拿不到。
- Node.js 18+（实测 24.14.1）、Python 3.10+（实测 3.14.5）。
- Skill 包：`easyeda-cli`、`easyeda-eprj3`、`easyeda-format`、`easyeda-schematic-net-fanout`（安装见 `docs/setup.md`）。
- 模型：任意 OpenAI 兼容通道；本项目用 DSH 内置通道，一个 key 覆盖 16 个模型，不绑定厂商。
- 网络：`github.com` 直连不通时按 `docs/setup.md` 第 5 节配代理。

## 目录

```
agent/         Agent 本体（判可行、组合、验收、矩阵）
cases/         A 合规 / B 改版 / C 拒单，各含需求、契约、设计、报告、产物
examples/      官方练习提示词实跑的 555 呼吸灯工程（含 Gerber/BOM/截图）
docs/          架构、环境与网络、模型矩阵、演示视频脚本
```

## 目标验收表

| 维度 | 验收标准 | 实测证据 |
| --- | --- | --- |
| 自动化 | 一个案例一条命令产出 `.eprj3` + Gerber + BOM | `python agent/pipeline.py --case cases/A
python tools/reproduce_case.py A --widen   # 一键复现该板全部交付物（含铺铜/丝印/客户端 DRC）`，约 3 分钟 |
| 正确性 | 网表一致、本地 6 mil DRC 0 error、客户端 DRC passed | A：54 焊盘 / 0 error / 客户端 0 违例；B：53 焊盘 / 0 error / 客户端 0 违例 |
| 增量改版 | 改完只有目标器件与受影响的网络变化 | B：`C5 4.7uF→10uF` + `TP1(OUT)`，板框未动 |
| 锁定约束 | `lock` 项逐条不变，违反即失败 | B：`board_outline`、`part_placement` 校验通过（`mount_holes` 本设计无孔，标注跳过） |
| 闭环复验 | 每次改动自动重跑四项检查并留存原始输出 | 每案例 `out/build.log`、`drc-local.json`、`drc-client.json` |
| 鲁棒性 | 不可行愿望被拒绝并给出替代 | C：4 条理由 + 3 条替代，未生成工程 |
| 多模型 | ≥3 家厂商同一套样例实测 | **9 家厂商 / 22 个模型全部通过**（9 API + 7 宿主 + 6 本地；`agent/matrix/matrix.md`、`docs/models.md`、`datasets/local-models.csv`） |
| 可复现 | 干净机器按 README 跑出同样结果 | 依赖与命令见 `docs/setup.md` |

## 公网展厅（可选的 2 次点击）

仓库根目录已有 `index.html`（21 KB 单文件，无外部依赖）。在 GitHub 网页上：

2. `Settings → Pages`；
3. `Source` 选 **Deploy from a branch**，分支 `main`，目录 `/ (root)`，保存。

约 1 分钟后访问 `https://dreamnotenough.github.io/wish2board/`。在此之前，直接双击本地 `index.html` 也能看到同样的页面。

## 许可

MIT，见 [LICENSE](LICENSE)。

## 复现性验证（干净克隆跑过）

2026-12-05 把仓库 clone 到空目录、不带任何本地状态，按 README 走了一遍：

| 动作 | 结果 |
| --- | --- |
| `python agent/selftest.py` | 49/49 通过（不需要客户端、不联网） |
| `python agent/pipeline.py --case cases/C --skip-llm` | 12.4 s 返回 4 条拒单理由，写 `cases/C/replay/` |
| `python tools/make_slides.py` | 重新生成 `docs/demo-slides.html`，与仓库里的字节数一致 |
| `cases/A/out/manufacture/` | Gerber 23,032 B、BOM 7,228 B 都在仓库里，可直接下载 |

生成案例 A/B 需要本机装嘉立创 EDA 专业版（4.1.70+）；没有客户端时会返回 `status: no-client` 并说明原因。

## 自检与提交

- 判定逻辑回归：`python agent/selftest.py` → **49/49 通过**（契约校验、拒单规则、频率换算、lock 比对、电源核算、证据完整性 7 条、换件判定 3 条）
- 提交对照表：`docs/submit-checklist.md`（赛规逐条 → 证据 → 待办）
- 演示脚本：`docs/video-script.md`；放映页：`docs/demo-slides.html`（`python tools/make_slides.py` 从真实 report.json 重新生成）
- 演示视频：`docs/demo/wish2board-demo.mp4`（1920×1080，**4 分 23.8 秒 / 24.73 MB**，Edge TTS `zh-CN-XiaoxiaoNeural` 配音 + 硬字幕；画面为控制台 HUD 风格，页间 xfade 转场、底部实时进度条），重建命令 `EDGE_VOICE=zh-CN-XiaoxiaoNeural python tools/make_voiced_video.py`（无头 Edge 逐页截图 → edge-tts 配音 → 按旁白排字幕 → ffmpeg 合成），质检 `python tools/qc_video.py` 输出 `docs/demo/qc-report.json` 与接触表；720p 版 `docs/demo/wish2board-demo-720p.mp4`（8.22 MB，专题页用），静帧无配音版另存 `docs/demo/wish2board-demo-silent.mp4`；Kokoro / Edge 音色样音在 `docs/demo/voice-samples/`；画面里的每个数字都来自 `cases/*/report.json`
- 视频怎么发：直接把上面这个 MP4 传到 B 站 / 小红书 / 视频号，**发布信息里原样带上 `#嘉立创EDA AI生态热身赛 #嘉立创EDA CLI API AI硬件开发工具生态热身赛`**，把链接填回提交页即可
| `docs/official-checklist.md` | 评审 | 对照官方四层板教程的验收清单：DRC/叠层/外形/BOM/导出三件套逐项打勾 |
| `docs/scope-v2.md` | 评审 | 选题收敛：从「任意板」到「MCU + 工业接口子板」，含参考工程分析与边界声明 |

## 已知问题清单

12 块板的客户端 DRC 剩余违例逐条见 [`docs/KNOWN_ISSUES.md`](docs/KNOWN_ISSUES.md)（当前 9 条：E 5 / K 2 / N 2，均为转换封装内部几何或孤岛铜；9/12 块零违例）。
