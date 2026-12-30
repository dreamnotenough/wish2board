> **历史资料。** 下方的数字、视频地址和发布步骤仅适用于早期版本。当前请使用[参赛演示](https://dreamnotenough.github.io/wish2board/)、[提交前核对](submit-checklist.md)和[视频简介](demo/upload-copy.md)。正式话题为 `#嘉立创EDA AI生态热身赛`。

# DreamEDA 许愿台 · WishBoard —— 项目全历史与内容总览

> 生成日期：2026-12-17　｜　汇总范围：`F:\嘉立创比赛` 工作区 + GitHub 仓库 `dreamnotenough/wish2board`（540 次提交，2026-12-05 → 2026-12-17）
> 本文档只做“汇总与索引”，数字以仓库内 `cases/*/out/finish-note.json`、`docs/fab/boards.csv`、`docs/review40.md`、`docs/models-full-names.md` 为准。

---

## 0. 一句话

**输入一句硬件需求（“做一块锂电供电、Type-C 充电的 555 呼吸灯板，1 Hz，预算 15 元”），Agent 给出能在嘉立创 EDA 专业版里打开、继续手工改的 `.eprj3` 工程，外加 Gerber / BOM / 坐标文件和一份逐条写清检查项的体检报告。**

- 赛事：2026 嘉立创 EDA AI 生态热身赛 · AI AGENT 赛道（`#嘉立创EDAAI生态热身赛`）
- 仓库：https://github.com/dreamnotenough/wish2board （MIT）
- 在线展厅（Trae 站点）：https://37ogpuyyp8kixvzb7ga.traesite.cn/
- 活动页：https://oshwhub.com/activities/ai-hardware-tool-ecosystem
- 当前状态：**40 份可编辑工程**（2 层 32、4 层 4、6 层 4），40 板 6 mil 本地检查 **0 error**；主案例 12 板客户端（JLCPCB 规则）DRC **12/12 零违例**；`agent/selftest.py` 58/58 通过。
- 一句话边界：全部仍属“设计验证”阶段，**未打样、未上电、未做实物测试**（详见 §11）。

---

## 1. 关键数字速览

| 指标 | 数值 |
|---|---|
| GitHub 提交 | 540 次（12-05 起：12-08 82、12-09 55、12-10 133、12-11 67、12-12 117、12-13 30、12-14 2、12-17 2） |
| 可编辑工程 | 40 份（基础集 30 + 九款 STM32 9 + 环境终端 AF 1） |
| 板层分布 | 2 层 32 块、4 层 4 块、6 层 4 块 |
| 全板复核 | 919 个器件、15,639 对二维包络、6 mil 0 error、112 条本地提示、324 条原理图提示（保留可复核） |
| 主案例 12 板现状 | 走线 1,803 段、过孔 707 个；本地 6 mil 全 0 error；客户端 DRC 12/12 passed |
| 多模型实测 | 22 个模型 / 9 家厂商全部通过（API 9 模型 7 家 + Trae 宿主 7 模型 + 本地 Ollama 6 模型 5 家） |
| 自检 | `python agent/selftest.py` → 58/58 |
| 视频 | 8 个版本/规格，最新完整版 4 分 05 秒（`wishboard-full.mp4`，25.7 MB） |
| 参考视频 | 抖音 19 条（群/用户分享 10 + 技能参考 3 + 流程参考 2 + STM32 专题 4） |

---

## 2. 项目历史时间线（按仓库提交 / 文档）

### 2.1 起源与骨架（2026-12-05 → 12-07，52 次提交）
- 12-05：仓库初始化 `WishBoard 许愿板骨架与最小闭环实测`；对齐官方挑战五步；跑通 555 呼吸灯示例（Gerber/BOM/DRC 实测）；实现 `agent/` 许愿式生成 Agent 与三案例（A 合规、B 改版、C 拒单）。
- 12-07：加入电源核算 `agent/power.py`（LED 电流/功耗、555 频率、TP4056 充电电流、去耦），成为“第四道闸门”；与群友项目做公开对照（`docs/positioning.md`）；四层板实测（D）。

### 2.2 主案例 12 板体系（12-08 → 12-12，454 次提交，本次会话主战场）
- 以用户真实工程 `电源.Schematic1 / PCB1`（100×100 mm、线宽 8/10/12 mil、过孔 0.305 mm、四层叠层）为参考，建立并优化 **12 块板**：
  A 合规愿望 · B 带改动愿望（改 0.5 Hz + OUT 测试点）· D 四层 · E 六层 · K 16P 真座 · L 3 通道 · M 4 通道 · N 16P 从零布 · P TB6612 双路电机驱动 · Q STM32 最小系统 · R 双路电源 · T 呼吸灯 V2（热敏电桥）。
- 核心工程工作：
  1. **铺铜**：`tools/pour_fill.js` 从“铺不满”演化到热焊盘（TH 环+辐条）、孤岛修剪、缝合过孔（200→100 mil）、每板 clear/stitch 配方（`pour_profiles`）、顶层/底层/内层；内层平面 D/E 95% 覆盖率。
  2. **DRC 收敛**：本地 6 mil 检查 + 客户端 JLCPCB 规则（两层/多层两套）；残余从 27 → 19 → 9 → 2（K/N）→ 当前 12 板客户端全 0。
  3. **原理图**：L/M 整页紧凑重排（A0→A2）、12 板页名 `01_功能名`、页脚「PCB 布线红线」注释块、块框按扇出重算并避让标题栏、丝印板名自动避让、密脚芯片 comb 扇出。
  4. **交付**：`tools/sync_delivery.py`、`clean_delivery.py`、`check_delivery.py`（12/12 哈希一致）、`refresh_stats.py`、`finalize_case.sh`、`reproduce_case.py`、`make_case_report.py`（HTML）+ `make_reports_pdf.py`（37 页 PDF 合集）。
  5. **网站与数据**：`tools/make_dataset.py` → `datasets/cases.csv`；`tools/make_dashboard.py` → `index.html`（单文件内联模式）；Trae 站点部署（`dep_6b1ccbfc4dac325a820b9916`、根页面 3,933,579 B 等多次部署记录，见 `docs/DEPLOY-TRAE.md`）。
  6. **模型矩阵**：API 9 模型 / 7 家（`docs/models-full-names.md`）、Trae 宿主 7 模型（`cases/trae/` + `docs/trae-validation.md`）、本地 Ollama 6 模型（`docs/recheck.md`，含第二轮新题 6 模型 4/6 全符合）→ 合计 22 模型 9 家。
  7. **视频与封面**：早期 58 MB 长版 → 12-12 定稿（4 分 23 秒，Xiaoxiao 音色，24.7 MB；720p 8.6 MB；竖屏 12.9 MB；静音 10.0 MB）；12-13 用实际操作录屏重制；12-17 4 分 05 秒完整版（`wishboard-full.mp4`）。
  8. **文档**：`docs/PROGRESS.md`（§1–§3.60+ 逐轮记录）、`docs/HANDOFF*.md`、`docs/KNOWN_ISSUES.md`、`docs/DELIVERY.md`、`docs/models*.md`、`docs/pcb-layout.md`、`docs/recheck.md`、`docs/WishBoard.docx` 等。

### 2.3 扩到 30 板与装配版（12-13，30 次提交）
- `2ec3b28` 扩展至三十份可编辑工程（基础集 30）。
- `63e550f` 按韩荣与 JST 图纸改正 212 个连接器孔，增加逐孔装配检查；`b49a734` 加宽固定槽焊环、应用多层规则。
- `978c82f` 88 个两针座改 PH 贴片 C160352（取消 176 个插件孔），新增 STM32 采集终端（AF），新版演示。
- 产出 `WishBoard_参赛复现包_30板_装配版_2026-12-13.zip` 等归档。

### 2.4 九款 STM32 实验板 → 40 板（12-14，2 次提交）
- `3a82d96` 新增 9 款分层 STM32 实验板：B21/B22/B23（2 层）、B41/B42/B43（4 层）、B61/B62/B63（6 层）；电源端子改直插；复验四十板（919 器件、15,639 对包络、6 mil 0 error）。
- `80f3453` 优化两款功率监测板（B41/B62）取样布局；更新视频、模型验证和部署手册（`WishBoard_查看与部署指南.docx/pdf`）。
- 归档：`WishBoard_40板_直插供电与STM32_2026-12-14.zip`。

### 2.5 装配空间与总线布线修订 + 4 分钟完整演示（12-17，2 次提交）
- `1368e9c`：F/G/H/I/J 五块双层板输入阻容 390→440 mil（最小包络间距 0.156/0.213 → 0.4108 mm）；B42/B43/B62 CAN 节点重排（CAN_H 15.14→14.46 mm，长度差 1.97→1.24 mm；B43 过孔 78→70，B62 90→84）。
- `601df97`：扩充 4 分 05 秒完整演示（23 段，含接线/制造复核/本地部署章节）；`tools/review_film.py` 可复现渲染。
- 产出：`WishBoard_40板_装配与布线版_2026-12-17.zip`（288 MB）、`WishBoard_完整版_2026-12-17.mp4`（26.9 MB）。

---

## 3. 40 块板清单（`docs/fab/boards.csv`）

### 3.1 原始 12 板（本次主链路，当前实测）

| 板 | 名称 | 层 | 走线 | 过孔 | 本地 DRC | 客户端 DRC |
|---|---|---:|---:|---:|---|---|
| A | 锂电呼吸灯-布局A | 2 | 131 | 63 | 0 / 5 | 0 违例 ✅ |
| B | 呼吸灯改版（0.5 Hz + TP1） | 2 | 134 | 63 | 0 / 5 | 0 ✅ |
| D | 锂电呼吸灯-4层 | 4 | 131 | 63 | 0 / 5 | 0 ✅ |
| E | 锂电呼吸灯-6层 | 6 | 131 | 63 | 0 / 5 | 0 ✅ |
| K | 锂电呼吸灯-16P-v2 | 2 | 140 | 63 | 0 / 5 | 0 ✅ |
| L | 3通道调光 | 2 | 238 | 28 | 0 / 5 | 0 ✅ |
| M | 4通道调光 | 2 | 306 | 36 | 0 / 5 | 0 ✅ |
| N | 锂电呼吸灯-16P-N | 2 | 140 | 63 | 0 / 5 | 0 ✅ |
| P | TB6612 双路电机驱动模块 | 2 | 185 | 92 | 0 / 1 | 0 ✅ |
| Q | STM32 最小系统板（LQFP-48 + 8MHz + LDO） | 2 | 173 | 154 | 0 / 1 | 0 ✅ |
| R | 双路电源与压降测量 | 2 | 66 | 7 | 0 / 5 | 0 ✅ |
| T | 呼吸灯 V2（热敏电阻电桥） | 2 | 28 | 12 | 0 / 1 | 0 ✅ |

> 合计：走线 1,803 段、过孔 707 个。每块板在 `cases/<ID>/out/` 内有 `.eprj3`、`sch/`、`pcb/`、`manufacture/`、`report.html`、`drc.json`、`drc-client.json`、`finish-note.json`。

### 3.2 基础集其余 18 块（30 板 = 12 + 18）

| 板 | 名称 | 层 | 说明 |
|---|---|---:|---|
| F | WB-F 双级脉宽平滑 | 2 | 电源滤波教学板 |
| G | WB-G 交流耦合与隔直 | 2 | |
| H | WB-H 语音频带无源滤波 | 2 | |
| I | WB-I 低压 ADC 分压前端 | 2 | |
| J | WB-J 双级高通实验 | 2 | |
| O | WB-O 双路音频无源混合 | 2 | |
| S | WB-S 四位加权电阻数模转换 | 2 | 换型助手形态对照案例 |
| U | WB-U 三色逻辑电平指示 | 2 | |
| V | WB-V 双通道差分采样滤波 | 2 | |
| W | WB-W 双路串口交叉适配 | 2 | |
| X | WB-X 电阻编码按键采样 | 2 | |
| Y | WB-Y 双通道开漏接口 | 2 | |
| Z | WB-Z 电流环采样转电压 | 2 | |
| AA | WB-AA 双输入或非门 | 2 | |
| AB | WB-AB 双输入与非门 | 2 | |
| AC | WB-AC 微电流输入指示灯 | 2 | |
| AD | WB-AD 慢沿延时反相 | 2 | |
| AE | WB-AE 五伏逻辑转三伏三反相 | 2 | |

### 3.3 九款 STM32 实验板 + 环境终端

| 板 | 名称 | 层 | 器件数 |
|---|---|---:|---:|
| B21 | 双点温差与四路状态面板 | 2 | 45 |
| B22 | 四路采集与可编程参考输出 | 2 | 41 |
| B23 | 双串口温度遥测终端 | 2 | 37 |
| B41 | 低压功耗与温漂记录仪 | 4 | 45 |
| B42 | CAN 采样与远程数字接口 | 4 | 55 |
| B43 | 双路串行与 CAN 协议网关 | 4 | 41 |
| B61 | 八路测量与双路电压激励 | 6 | 57 |
| B62 | CAN 远端功率与温度监测 | 6 | 49 |
| B63 | 串口控制混合信号实验台 | 6 | 63 |
| AF | STM32 环境采集与显示终端（独立于 30 基础集） | 2 | 22 |

---

## 4. 产出与文件索引

### 4.1 工作区根目录 `F:\嘉立创比赛\`

| 文件/目录 | 说明 |
|---|---|
| `wish2board/` | Git 仓库（540 次提交），含全部源码/文档/案例 |
| `PCB工程/` | 40 板交付目录（每板含 `.eprj3`、`PCB.png`、`原理图.png`、`制造/产物`、`数据.json`）+ `40板导航.html` + `40板复核表.csv` + `全部原理图_12块.png` + `全部PCB_12块.png` + `全部体检报告_12块.pdf` + `本轮复核及视频参考.md` 等 |
| `WishBoard_40板_装配与布线版_2026-12-17.zip` | 交付压缩包（288 MB）+ `.sha256` |
| `WishBoard_完整版_2026-12-17.mp4` | 4:05 完整演示（26.9 MB） |
| `WishBoard_查看与部署指南.docx / .pdf` | 查看与部署手册 |
| `studio/` | 公开参考工程（Adafruit BME280/INA219/MCP4725、SparkFun Qwiic Button/LED Stick、ESP32-DevKit-LiPo）与抖音参考页存档（`*.html`） |
| `归档/` | 历史版本与过程记录：`20261214_九款主控与供电修订过程`、`20261217_历史版本与过程`、`PH贴片与视频过程记录`、`装配版过程记录`、30 板复现包 zip |
| `参考/`、`参考资料/`、`备份/` | 用户提供的参考资料与备份 |
| `打开看板.html` | 看板入口（指向 `wish2board/index.html`） |
| `GitHub仓库.url` | 仓库快捷方式 |

### 4.2 仓库内主要位置

- `agent/`：`pipeline.py`（完整链路：契约→生成→电源核算→构建→本地 DRC→客户端 DRC→导出）、`contract.py`、`compose.py`、`power.py`、`selftest.py`、`matrix*.py`、`recheck_unseen.py`、`workbench.py`（本地许愿台 :8765）。
- `cases/<ID>/`：每板 `design.json`、`wish.md`、`out/`（工程、制造、截图、报告）。
- `tools/`：`pour_fill.js`（铺铜/缝合/热焊盘/禁区/泪滴）、`router*.py`、`widen_traces.py`、`sch_relayout.py`、`sch_comb_fan.py`、`sch_fit_page.py`、`add_board_silk.js`、`add_sch_notes.py`、`client_drc.py`、`refresh_stats.py`、`sync_delivery.py`、`clean_delivery.py`、`check_delivery.py`、`make_case_report.py`、`make_reports_pdf.py`、`make_dataset.py`、`make_dashboard.py`、`reproduce_case.py`、`finalize_case.sh`、`review_film.py`、`pro9/*` 等。
- `docs/`：`PROGRESS.md`、`HANDOFF*.md`、`KNOWN_ISSUES.md`、`DELIVERY.md`、`dec17.md`、`review40.md`、`lab.md`、`recheck.md`、`models*.md`、`sources-v3.md`、`positioning.md`、`fab/`（40 板复核表/装配/引脚/连接器）、`demo/`（成片、封面、解说、声音样本、`review-audio/`）。
- `advanced/`：九款 STM32 说明、`power.md`、`revision.json`、`AF/`。
- `datasets/`：契约样例、模型矩阵原始结果（`models40.csv`、`unseen/`、`local-recheck.csv`、`codex-case-a.json`）、公开数据说明。
- `blog/`、`site/`、`index.html`、`docs/boards.pdf`、`docs/wish2board-reports.pdf` 等为站点/报告材料。

---

## 5. 参考视频链接汇总（19 条）

> 说明：以下链接是仓库 `docs/dec17.md`、`docs/sources-v3.md`、`docs/review40.md`、`advanced/README.md` 中记录的全部抖音参考链接；“群/用户分享的 10 条”见 `docs/dec17.md`（原文记为「用户发送 11 条分享，其中一条重复」，在抖音网页播放器播放至结尾附近、按时间轴抽帧核对，未逐句听写）。

### 5.1 群/用户分享的 10 条（`docs/dec17.md`）

| # | 标题 | 时长 | 链接 | 结合本项目的做法 |
|---:|---|---:|---|---|
| 1 | 电气工程技能 | 79 秒 | https://v.douyin.com/RAu6Cf2Bj6I/ | 单独检查封装、引脚与物料 |
| 2 | 任务与额度管理 | 342 秒 | https://v.douyin.com/3l_MvNIL_KE/ | 在工程副本中逐步复验 |
| 3 | 单片机固件流程 | 102 秒 | https://v.douyin.com/cHBx0qeREfE/ | 用交叉编译结果检查受影响的三块主控板 |
| 4 | 立创 CLI 自动绘板 | 126 秒 | https://v.douyin.com/Wa2vzdKY8N8/ | 原理图、布局与客户端检查分开进行 |
| 5 | 打样前的准备 | 182 秒 | https://v.douyin.com/cJFCQu5f3LY/ | 保留制造数据和未验证项目 |
| 6 | 布局与布线演示 | 143 秒 | https://v.douyin.com/fnyHtk-h2AY/ | 重点核对连接器和走线起止位置 |
| 7 | 工科画板演示 | 22 秒 | https://v.douyin.com/OKwvszdiUks/ | 原理图到 PCB 的短镜头切换 |
| 8 | 短视频工具 | 61 秒 | https://v.douyin.com/JKRx4cT68NE/ | 按旁白片段分镜和拆分字幕 |
| 9 | 水墨动画示例 | 33 秒 | https://v.douyin.com/BfHd_fHLcuk/ | 通过留白和缓慢移动引导视线 |
| 10 | 三种动画工具 | 67 秒 | https://v.douyin.com/nEaKBqoD5wQ/ | 按帧控制运镜、数字和路径动画 |

### 5.2 技能与流程参考（`docs/sources-v3.md`）

| 标题 | 链接 | 用途 |
|---|---|---|
| 嵌入式项目技能 | https://v.douyin.com/G_hqjG9fgHM/ | 硬件/固件/调试工具；参考 `embedded-engineering-skill` 的检查思路 |
| 动画视频三个技能 | https://v.douyin.com/RZpRXtQ52Vw/ | HyperFrames / video-shotcraft / Remotion；阻尼停稳、单镜头单主题、按帧时间线 |
| 剪辑配音与字幕 | https://v.douyin.com/Lvq3t-gMi44/ | 本地 Qwen3-TTS 预设音色、按短句分配字幕 |

### 5.3 原理图与流程参考（`docs/review40.md`）

| 标题 | 链接 | 用途 |
|---|---|---|
| 原理图优先演示 | https://v.douyin.com/XCALOk1gsEQ/ | 先确认网络关系，再重布/铺铜/读回制造文件 |
| 双平台检查流程 | https://v.douyin.com/5-IBZgHj46Y/ | 本地 + 客户端双平台 DRC 检查 |

### 5.4 STM32 / CLI / 任务组织（`advanced/README.md`）

| 标题 | 链接 | 用途 |
|---|---|---|
| 任务组织 | https://v.douyin.com/Vgdz09IoFoo/ | 任务拆分与组织 |
| 固件流程 | https://v.douyin.com/k_cDgLsocUw/ | 固件流程参考（配套仓库 `Soul454/mcu-firmware-skill`） |
| RK3588 图文 | https://v.douyin.com/TXqkH7SXB1I/ | 硬件图文参考 |
| 立创 CLI | https://v.douyin.com/QwW2XOOoiZ4/ | 立创 CLI 用法参考 |

> 参考页存档在 `studio/G_hqjG9fgHM.html`、`studio/Lvq3t-gMi44.html`、`studio/RZpRXtQ52Vw.html`、`studio/cn-fab.html`；上述视频仅用于启发设计/演示方式，**成片未嵌入任何创作者的画面或音轨**。

---

## 6. 群友视频与公开作品的对照（`docs/positioning.md`、`docs/review/README.md`、`cases/S/README.md`）

### 6.1 公开项目对照（2026-12-07 读取）

| 项目 | 一句话 | 对项目的意义 |
|---|---|---|
| [easyboard](https://github.com/gjjjjjjjjjy/easyboard) | 许愿式 agent 做 EDA：模型写 `spec.json`，程序执行与核对（选型→原理图→电源 ngspice→PCB→导出） | 思路同源：**模型只写结构化输入，判定交给程序**；对方强在广度（选型/仿真/固件），本项目只做“可验证的深度” |
| [eprj3-lens](https://github.com/Kananosa/eprj3-lens) | 解析两版工程，出器件/BOM/网络/位置变化 Diff 与 DRC/网表交叉复核 | 学到“把差异做成可执行的一步”；本项目对应 `tools/pcb_review.py` / `pcb_audit.py` |
| [agent-browser-bridge](https://github.com/linxi27667/agent-browser-bridge) | CDP + UIA 桌面自动化底座 | 方向不同：本项目走 CLI + 源码层 |
| SmartRec（gitcode） | 硬件相关工程 | 方向不重叠 |

### 6.2 群友的工具与做法

- `docs/review/README.md`：群友那套 MCP 评审工具输出“改了什么、动了多少”，本项目拆成 `tools/pcb_review.py`（两版差异：新增/删除/移动/旋转，器件/焊盘/走线/铺铜计数）与 `tools/pcb_audit.py`（单版审计：焊盘网络/板内/丝印/布线/铺铜/位号对账）；A/D/E 三块板全项 PASS。
- `docs/positioning.md`：群友路线是把事情做全（选型、仿真、固件），本项目判断为不追广度、补“可验证的深度”（电源核算九项带公式与限值，49→58 项自检）。
- `cases/S/README.md`：对应群友“换型助手”的形态（选工程、选器件、说一句话“换成 X”，先给能不能换，再给引脚级对照）。
- 群友分享的视频：见 §5.1 的 10 条（`docs/dec17.md`），以及 §5.4 STM32 专题 4 条（`advanced/README.md`）。
- 公开参考资料：`docs/sources-v3.md` 的 Adafruit BME280/INA219/MCP4725、SparkFun Qwiic、ESP32-DevKit-LiPo；`studio/` 保存了对应 KiCad/Brd 工程与抖音参考页；`review40.md` 参考了 `easyeda-agent` 流程、`agent-motion-video` 的逐句旁白/镜头同步方法；`docs/models-full-names.md` 记录了各模型的完整名称与版本。

---

## 7. 我（本次 DSH 会话）做的东西

1. **12 板生成与迭代**：A/B/D/E/K/L/M/N/P/Q/R/T 的 `.eprj3`、`design.json`、制造文件与逐板报告；主案例 A→B 的改版与锁定校验；C 拒单原因与替代。
2. **铺铜与 DRC 收敛**（`tools/pour_fill.js` 等）：热焊盘（环 + 4 辐条）、孤岛修剪、缝合过孔密度 200→100 mil、每板配方（clear/stitch/padExtra/keepout）、内层平面填充；本地 6 mil DRC 与客户端 JLCPCB 规则双检；修复 `client_drc` 计数口径、D006 豁免、D011 丝印压焊盘等。
3. **原理图**：L/M 整页重排（A0→A2，扇出 + 电源符号 + 地符号 + 页名）；12 板页脚「PCB 布线红线」注释；块框重算与避让标题栏；板名丝印；密脚 comb 扇出；标题栏字段只读结论。
4. **交付与报告**：交付目录同步（`.eprj3 + pcb/ + sch/`，哈希验收）、`数据.json` 现算、12 板体检报告 HTML 与 37 页 PDF 合集、`datasets/cases.csv`、`docs/boards.pdf`、`docs/DELIVERY.md`。
5. **展厅与部署**：单文件内联 `index.html`（12 板卡片、原理图重排对照、模型表、DSH 实测），通过 Trae CN 的 CDP 调试口自动部署到 `https://37ogpuyyp8kixvzb7ga.traesite.cn/`（多次部署 ID 与字节核对记录在 `docs/DEPLOY-TRAE.md`）。
6. **模型实测**：Trae 宿主 5+ 模型（豆包/通义/MiniMax/Kimi/GLM 等）全过契约；本地 Ollama 6 模型矩阵；输出 `docs/models.md`、`docs/models-full-names.md`、`docs/recheck.md`。
7. **视频与文档**：多版演示（含 4:23 定稿、720p/竖屏/静音、4:05 完整版）、封面与投稿文案 `docs/demo/upload-copy.md`、`CHANGELOG`、`README` 刷新、`docs/HANDOFF-2026-12-13.md` 与 `F:\嘉立创比赛\交接_给下一个Agent_2026-12-13.md`（569 行）等。
8. **记录与约束**：`docs/PROGRESS.md` 逐轮记录（§3.x，含失败实验与根因）；`docs/KNOWN_ISSUES.md`（NE555→TLC555、TP4056、USB-C、旧 T 板撤下等）；`docs/SCHEMATIC-STYLE.md`。

---

## 8. 多模型验证一览

| 通道 | 模型/厂商 | 结论 | 证据 |
|---|---|---|---|
| OpenAI 兼容 API（宝猫聚合口） | 9 模型 / 7 家（MiniMax-M3、Kimi-K2.7、Prime-Sol、Qwen3.8-Flash/Max、GLM-5.3/5.3-Flash、Deepseek-V4-Pro、MiMo-V2.6-Pro） | 全部 PASS（契约解析） | `agent/matrix/matrix.csv`、`docs/models-full-names.md` |
| Trae CN 宿主（内置模型） | 7 模型（GLM-5.3-Flash、DeepSeek-V4.1-Flash、Seed-2.1-Pro、Qwen3.8-Max、MiniMax-M3、Kimi-K3、GLM-5.3） | 全部 PASS | `cases/trae/*.json`、`docs/trae-validation.md` |
| 本地 Ollama | 6 模型 / 5 家（ministral-3:8b、qwen3.5:9b、deepseek-r1:8b、glm4:9b、qwen3:8b、gemma3:4b） | 首轮 6/6 通过；新题 4 个 6/6、2 个 5/6 | `docs/recheck.md`、`datasets/local-recheck.csv` |
| Codex CLI | 当前工作区生成契约并修改六层板 | 不计入盲测（可见历史上下文） | `datasets/codex-case-a.json` |
| WorkBuddy CLI | 要求登录 | 未计入 | `docs/review40.md` |

合计 **22 个模型 / 9 家厂商**；模型只负责把中文需求解析成契约，组合、放置、布线、复查与导出由脚本与 EDA 客户端完成。

---

## 9. 视频与成片清单

| 文件 | 说明 |
|---|---|
| `docs/demo/wishboard-full.mp4` | **4 分 05 秒完整版（23 段）**，2026-12-17；根目录同名 `WishBoard_完整版_2026-12-17.mp4`（26.9 MB） |
| `docs/demo/wishboard-review.mp4` | 精简版（17.7 MB） |
| `docs/demo/wishboard-40.mp4` | 40 板版（38.2 MB） |
| `docs/demo/wish2board-demo.mp4` | 12 板定稿长版（58.1 MB，4 分 23 秒，Xiaoxiao 音色） |
| `docs/demo/wish2board-demo-720p.mp4` | 720p 站内版（13.7 MB） |
| `docs/demo/wish2board-demo-vertical.mp4` | 竖屏 1080×1920（12.9 MB，抖音版） |
| `docs/demo/wish2board-demo-silent.mp4` | 静音版（10.0 MB） |
| `blog/contest/wish2board-demo.mp4` | 竞赛页视频（8.2 MB） |
| `归档/.../WishBoard_演示视频_无配乐.mp4` | 无配乐版（57.7 MB） |
| `归档/装配版过程记录/WishBoard_动效样片30s.mp4` | 30 秒动效样片 |
| `docs/demo/covers/bili-1146x717.png`、`douyin-1080x1440.png` | 平台封面 |

复现：`python tools/review_film.py preview` / `render`（依赖 Pillow、numpy、moderngl、imageio-ffmpeg；需微软雅黑与 OpenGL），详见 `docs/dec17.md §复现视频`。

---

## 10. 复跑命令速查

```powershell
# 环境（Windows PowerShell）
$env:LCEDA_PRO_CLI = "D:/lceda-pro/lceda-pro.exe"
$env:EASYEDA_SKILL  = "$HOME/easyeda-eprj3"

# 自检 & 本地许愿台
python agent/selftest.py          # 预期 58/58
python agent/workbench.py         # http://127.0.0.1:8765

# 主案例回放（A/B/D/E，各约 3 分钟）
python agent/pipeline.py --case cases/A --skip-llm
python agent/pipeline.py --case cases/B --skip-llm
python agent/pipeline.py --case cases/D --skip-llm
python agent/pipeline.py --case cases/E --skip-llm

# 内层平面 & 发布检查
python tools/check_inner_planes.py D E
python tools/check_release.py

# 单板全链路复现 / 交付验收
python tools/reproduce_case.py --case A
python tools/check_delivery.py
python tools/refresh_stats.py
```

---

## 11. 已知限制与未验证项（摘要，详见 `docs/KNOWN_ISSUES.md`）

- **未打样、未上电、未实测**：充电/保护/温升/灯效/晶振/信号完整性/EMC/阻抗/层压与回流均未验证。
- **器件选型**：BOM 中阻容、LED 等部分项目只有规格，库编号不保证可直接下单；需核对料号、极性、有效电容、封装、贴片旋转和库存。JST PH 贴片座 C160352 配套线端 PHR-2。
- **电路**：主板用 TI TLC555CDR（旧 NE555 供电下限问题已弃用）；USB-C 受电端 CC 各 5.1 kΩ 下拉，不协商 PD；TP4056 充电标称约 600 mA（R3=2 kΩ），未实现按接口自动调流；TEMP 接地未接电池温度探头；Q1 栅极 RC 驱动；Q 板未接低速晶振等空脚已列清单；旧 MP1584 T 板已撤下，新 T 为热敏电阻电桥，J2 仅用于测量、禁止重复供电。
- **DRC 口径**：本地 6 mil 检查与客户端 JLCPCB 规则（两层/多层两套）是两回事；历史提示（D006 无铺铜、D007 空脚、D010 槽长等）已在 `docs/fab/README.md` 逐项复核与说明；板厂 DFM、装配公差仍需实物/工厂确认。
- **历史文档**：`docs/boards.pdf`、`docs/WishBoard.docx`、`index.html` 等包含当版数字，可能早于最新复核；**`docs/KNOWN_ISSUES.md` 与 `docs/fab/` 的逐板数据优先于历史展厅与旧文章**。

---

## 12. 资料索引（按用途）

| 想知道 | 看哪里 |
|---|---|
| 每轮做了什么/踩了什么坑 | `wish2board/docs/PROGRESS.md`（§3.x） |
| 当前 40 板复核与逐孔/引脚 | `wish2board/docs/fab/`（`boards.csv`、`warnings.csv`、`schematic.csv`、`placement.csv`、`connectors.csv`、`assembly.md`） |
| 装配空间与 CAN 修订 | `wish2board/docs/dec17.md` |
| 电流检测与模型复验 | `wish2board/docs/review40.md`、`docs/recheck.md`、`docs/models-full-names.md` |
| 30 板选型与测量 | `wish2board/docs/lab.md` |
| 视频解说与声音 | `wish2board/docs/demo/review-audio/`、`docs/demo/README.md`、`docs/dec17.md` |
| 已知硬件问题与边界 | `wish2board/docs/KNOWN_ISSUES.md` |
| 历史交接（2026-12-13） | `F:\嘉立创比赛\交接_给下一个Agent_2026-12-13.md`、`wish2board/docs/HANDOFF-2026-12-13.md` |
| 部署与站点 | `wish2board/docs/DEPLOY-TRAE.md`、`docs/GITHUB.md`、`docs/DELIVERY.md` |
| 仓库主页 | `wish2board/README.md` |

---

*本文档由本次会话按工作区与仓库现状整理（2026-12-17）；如后续提交更新，以仓库最新 `README.md`、`docs/PROGRESS.md`、`docs/fab/boards.csv` 为准。*
