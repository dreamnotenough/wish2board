# 和群友作品对照：本项目补了什么、不抄什么

这一页写给评审，也写给提改进意见的人。所有「对方做了什么」都来自公开 README 或仓库说明，读于 2026-12-07；同日的检索结果见第 5.5 节；
本项目没有复制任何一方的代码，只把他们的**工程做法**当成镜子，回头补自己缺的那一块。

## 一、读到的四个公开项目

| 项目 | 一句话 | 对许愿台的意义 |
| --- | --- | --- |
| [easyboard](https://github.com/gjjjjjjjjjy/easyboard)（许愿式 agent 做 EDA） | 模型写 `spec.json`，程序负责执行与核对；覆盖选型 → 原理图 → 电源（ngspice 仿真）→ PCB → 导出，另有数据手册本地解析与固件烧录（开发中） | 思路同源：**模型只写结构化输入，判定交给程序**。对方强在广度（选型/仿真/固件），当前重点验证双层板，四层六层在路线图 |
| [eprj3-lens](https://github.com/Kananosa/eprj3-lens) | 解析两版工程，出器件参数、封装、BOM、网络改名/改接、PCB 位置变化的可读 Diff，并跑 DRC/网表/BOM 交叉复核 | 本项目已有「改版差异 + lock 校验」，但没有独立 Diff 工具形态；学到的是**把差异做成可执行的一步**，不是写进报告让人肉看 |
| [agent-browser-bridge](https://github.com/linxi27667/agent-browser-bridge) | CDP + UIA 的桌面自动化底座 | 与本项目无关，走的是「操作界面」，本项目走的是 CLI + 源码层 |
| SmartRec（gitcode） | 硬件相关工程 | 与本项目方向不重叠 |

## 二、本项目这轮的判断：不追广度，补「可验证的深度」

群友的路线是**把事情做全**：选型、仿真、固件都在里面。本项目如果跟着扩，会把三条案例全部稀释成 demo。
所以这轮只做一件事：把「这个愿望在电气上成立吗」从**一句话判定**变成**带算式的核算**，并让它成为第四道闸门。

具体改动（`agent/power.py`，确定性公式，不调模型、不开客户端）：

| 核算项 | 公式 | 案例 A 的结果 | 限值 |
| --- | --- | --- | --- |
| LED 工作电流 | I = (Vbat − Vf − Vds) / R8 | 5.7 mA | 3–15 mA |
| R8 功耗 | P = I²R | 7.1 mW | ≤50 mW（0603 0.1 W 的 50% 降额） |
| 555 振荡频率 | f = 1.44 / ((R5 + 2R6)·C5) | 1.021 Hz | 契约 ±8% |
| 充电电流 | Ibat = 1200 / (Rprog[kΩ]) | 600 mA | 100–1000 mA |
| 去耦 | VBUS / VBAT / CTRL | 10 µF / 10 µF / 100 nF | 至少 1 µF / 100 nF |

跑法：`python agent/power.py --case cases/A`；不通过时 `pipeline.py` 直接返回 `power-failed`，**不生成、不导出**，
报告里仍然是逐项算式 + 结论（`cases/A/out/report.html` 的「电源与偏置核算」一节）。

## 三、明确不抄、也不轻易承诺的东西

- **不复制对方代码**，也没有把别人的算法搬进来；对照只在「做什么、怎么证明」这一层。
- **不做选型商城、不做固件烧录、不做 ngspice 仿真**：这些是 easyboard 已经做厚的部分，本项目做了也追不上，
  而且会把「一条命令复跑三条案例」这条最硬的优势稀释掉。本项目的电源核算是**代数级**（分压、限流、RC 频率、功耗降额），
  明确不叫「电路仿真」，两者不混淆。
- **四层放行、六层不写「已支持」**：`compose.py` 现在放行 1/2/4 层，3 层与 6 层仍命中 `LAYERS` 拒单。
  4 层的实测结果是：叠层能生成、客户端能识别（1/2/15/16 启用）、DRC 能过，但内层铜皮只能建边界，
  `rebuildCopperRegion()` 在当前版本返回 `undefined`，但本项目不用它——内层铜由 `tools/pour_fill.js` 直接生成 `FILL` 几何。所以案例 D 现在是「内层已填」。
  README 的徽章计数仍是「3 个可复跑案例」。判据与实测见第 5 节。

## 四、这轮之后，评审能多看到什么

1. 报告多一节「电源与偏置核算」，九项全带公式与限值，结论可手算复核；
2. 自检从 31 项涨到 49 项，多出的 15 项锁「电源核算 + 层数判定」（含「把 R8 改成 22 Ω 必须超限」「4 层可行、3 层拒单」这种反例）；
3. 演示视频与幻灯片同步改成「四道闸门」，不留下旧口径；
4. 边界更诚实：能算的写进闸门，算不了的（内层铺铜填充、PD/DCDC、自动布线）继续写「做不了」；
5. 多两个可点开的东西：静态控制台 `docs/app.html`（案例卡片 + 产物链接 + 愿望→命令）与《多层板公开数据清单》`docs/datasets.md`。

## 五、四层板：跑到哪一步、还差什么（2026-12-07 实测）

- 格式层：官方 [easyeda-eprj3-format](https://github.com/easyeda/easyeda-eprj3-format) 与
  [格式文档](https://prodocs.lceda.cn/cn/format/index/) 里，层由 `multiline`/层 id 决定，内层从 15 起；
  `easyeda-eprj3` skill 的 `build.js` 支持 `board.layers=4`，能写出四层叠层。
- 本轮实测（客户端 4.1.126 在跑，`connected:true`）：案例 D 一条命令跑完——`board.layers=4`，
  `pcb_Layer.getAllLayers()` 复核 1/2/15/16 为启用、17/18 关闭；netcheck `52 pins` 一致、lint 52、drc 96、
  本地 6 mil **0 error / 1 warning**（评分 98）、客户端 DRC `passed=true`、导出 Gerber 24,459 B + BOM 7,229 B。
- 卡点（已定位到 API 级）：`eda.js pour --layers 15/16` 能建出覆铜区域并落盘（`pour-L15.json` / `pour-L16.json`，`saved:true`），
  但 `rebuildCopperRegion()` 返回 `undefined`、`pcb_PrimitivePoured.getAll()` 为空；官方 API 文档
  `easyeda-api/references/classes/IPCB_PrimitivePour.md:1022` 也写明「纯 API 创建的覆铜，当前版本重建会报内部错误」。
  所以内层平面只有边界、没有填充。
- 验收门槛（写死，避免自欺）：四层案例必须同时满足
  ① 叠层落进工程（✅）；② 内层平面填充后 `netcheck` 一致（✅ D：116+84 块，E：96 块）；
  ③ 客户端 DRC 0 error（✅ 本轮 `passed=true`）；④ 报告给出层数与平面填充证据（⚠️ 层数有、填充证据没有）。
  四条里剩 ③④（自动布线质量、制造级 DFM 复核），现状 **3/4**，内层不再记 `planes-unfilled`。

## 五点五、多层的公开数据与基准（2026-12-07 检索）

做四层之前先看别人怎么定义「多层板数据」，避免自己拍脑袋造样本：

| 来源 | 有什么 | 本项目怎么用 |
| --- | --- | --- |
| [PCBKit](https://pcbkit.io/boards) | 开源 KiCad 工程索引，按层数/器件筛选（4 层、6 层、8 层都有，如 Glasgow 6 层、meshSat 6 层 957 器件） | 拿一两块 4 层板当**参考拓扑**（叠层、平面划分），只读结构，不搬图纸 |
| [PCB-Bench](https://github.com/digailab/PCB-Bench)（ICLR 2026） | LLM 做布局布线的基准：约 3,700 条专家标注文本题 + 约 500 道图文题 + 真实工程产物 | 借它的**任务切分方式**（放置/布线/规则合规分开评），不借数据 |
| [pcb-layout-vlm](https://github.com/Ssbullock/pcb-layout-vlm) | 1,000+ 块开源 KiCad 板（2L–16L）训练出的布局模型与 100 块盲测集 | 说明「多层 ≠ 更难评」，他们的盲测集思路可以借 |
| [pcbworld](https://github.com/lgai-research/pcbworld) | 合成 PCB 数据集生成器（网格/多引脚，2 层为主） | 若要扩充测试样本，可生成合成板，但必须标注「合成」，不能混进真实案例 |

结论：公开数据足够支撑「四层板生成 + 校验」的对照，但**没有任何一份能用在本项目这三条案例的判定链上**——
本项目的证据必须是本机跑出来的 `.eprj3` + DRC 原始输出，这一点不因为外部数据集而改变。

## 六、待办（按优先级）

1. 在客户端在跑的时候，重跑 A/B，把 `report.json` 的 build/DRC 数字刷新到四闸门版本；
2. 按第 5 节门槛做一块四层样板（同一句愿望 + `layers: 4`），过了就升级 4 层为 proven，不过就继续拒单；
3. 把 `eprj3-lens` 式的「差异一步出结果」接进 `--revise` 流程（现在差异是报告里的一节，可以做成命令）。
