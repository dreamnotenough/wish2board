# 交付清单：每个产物在哪、怎么验、还差什么

> 一句话：视频、2/4/6 三块板、五个案例、数据集、展厅都已就位；
> **只有一件事需要人点**——在客户端里对覆铜点一次「重建覆铜」。原因写在最后一节。

## 1. 视频（可直接上传）

| 项 | 值 |
| --- | --- |
| 文件 | `docs/demo/wish2board-demo.mp4`（本地副本：`$WORKSPACE\WishBoard_演示视频.mp4`） |
| 规格 | 1920×1080 / 30 fps / **4 分 33 秒** / 20.7 MB / AAC 单声道 48 kHz |
| 响度 | −17.3 LUFS（QC 判据 −16 ± 2 内） |
| 内容 | 11 段控制台卡片 + 2 段补充（数据集、怎么看），页间 xfade 0.55 s，逐页旁白 + 烧字幕 |
| 质检 | `python tools/qc_video.py --video docs/demo/wish2board-demo.mp4` → 五项全过，报告 `docs/demo/qc-report.json` |
| 重建 | `python tools/make_voiced_video.py`（约 2 分钟；旁白文案在 `docs/demo/vo/script.json`，改词只动这一个文件） |
| 静音版 | `docs/demo/wish2board-demo-silent.mp4`（10.5 MB，给需要后期配音的场合） |

## 2. 板子（2 / 4 / 6 层，同一份设计）

| 案例 | 层数 | 工程 | Gerber | BOM | 本地 DRC（4 mil） | 客户端 DRC |
| --- | --- | --- | --- | --- | --- | --- |
| A | 2 | `cases/A/out/*.eprj3` | 23,881 B | 7,228 B | 0 error / 1 warn（98 分） | passed |
| D | 4 | `cases/D/out/*.eprj3` | 25,112 B | 7,228 B | 0 / 1（98） | passed |
| E | 6 | `cases/E/out/*.eprj3` | 26,598 B | 7,228 B | 0 / 1（98） | passed |

- 三块板**同一份 placement、同一套丝印**，只改 `board.layers` 与内层平面分配；对照图 `docs/images/layers-2-4-6.png`。
- 唯一 warning 是 `D007 U2.6/U2.7 无网络`：TP4056 的 STDBY/CHRG 开漏脚，设计上就是 NC。
- 丝印五条：`555 BLINKER`（70 mil 高）、`USB-C 5V`、`BAT 3.7V`、`LED`、`GND`；位号由封装自动渲染，未压焊盘。
- 板框核对：`Gerber_BoardOutlineLayer.GKO` 只有一段闭合矩形 `(0,0)→(54.61,31.75) mm`，与 2150×1250 mil 一致。
- 每个产物旁有 `out/finish-note.json`：tracks / vias / pours / DRC / 字节数 / 备注。
- 复现：`bash tools/pcb_finish.sh <工程目录> PCB1`（build → 自动布线 → 丝印 → 铺铜边界 + GND 填充 → 导出 → 截图 → 本地 DRC）。

## 3. 五个案例（一条命令一个）

| 案例 | 内容 | 命令 |
| --- | --- | --- |
| A | 合规愿望：锂电池 + Type-C + 555 呼吸灯 | `python agent/pipeline.py --case cases/A` |
| B | 改版愿望：0.5 Hz、OUT 加测试点、锁定量不动 | `python agent/pipeline.py --case cases/B` |
| C | 不可行愿望：5 元 4 层带 PD 100W → 拒单 | `python agent/pipeline.py --case cases/C` |
| D | 四层愿望：内层 15 GND / 16 VBAT | `bash tools/pcb_finish.sh cases/D PCB1` |
| E | 六层愿望：Inner1–4 全启用 | `bash tools/pcb_finish.sh cases/E PCB1` |

离线也能跑：`python agent/selftest.py` → **49/49**。

## 4. 数据集与展厅

- 登记表：`datasets/rules.csv`（38）、`cases.csv`（5）、`models.csv`（11）；由 `python tools/make_dataset.py` 从仓库产物重算。
- 海外数据：`$WORKSPACE\datasets\`（约 125 MB，6 个包，SHA-256 校验通过），说明见 `docs/datasets-downloaded.md`。
- 展厅：仓库根 `index.html`（单文件、离线可开）；本地入口页 `$WORKSPACE\打开看板.html`。

## 5. 还差的那一步：重建覆铜

API 到不了——这是实测结论，不是没试：

| 尝试 | 结果 |
| --- | --- |
| `pcb_PrimitivePour.create(...,'solid',...)` | 只建边界，`filled:false` |
| `pour.rebuildCopperRegion()` | 返回 `undefined`（官方文档亦注明纯 API 覆铜重建会报内部错误） |
| `pcb_PrimitivePoured.convertToFill()` | 抛 `Cannot read properties of null (reading 'map')` |
| `pcb_PrimitiveFill.create` 四种签名 | 全部报 `getSource` / `primitiveId` 类错误（beta，无签名文档） |
| 关掉用 GUI 重开工程 | 覆铜仍不自动填充 |
| 合成点击菜单 / UIAutomation / Alt+T | 菜单不展开，UIA 查不到菜单项 |


### 2026-12-08 补测：走网桥拿页面 DOM 也不行

| 尝试 | 结果 |
| --- | --- |
| 起 `easyeda-api` 网桥（49620）→ `/execute` 拿到页面 `document` | 可以拿到 `document`（`title = 嘉立创EDA(专业版)`），但该窗口停在**开始页**，顶层菜单只有 文件/视图/工具/高级/设置/帮助 |
| 在开始页点「工具」 | 菜单项只有 日志… / 网表对比… / PCB对比…，没有重建覆铜 |
| 用网桥 `dmt_Project.openProject(path)` | 返回 `false`（该入口只对已登记的工程目录生效） |
| 改用 CLI `lceda-pro open` 打开工程 | 工程确实打开了（`sessionId 9dce6d4b…`），但网桥窗口仍是开始页，PCB 编辑器的菜单抓不到 |
| 在开始页调 `pcb_PrimitiveComponent.getAll()` | 抛 `Cannot read properties of null` —— 这是**窗口上下文不对**，不是工程损坏：同两个工程用 CLI 会话调，B 返回 19 个器件、A 返回 18 个，一切正常 |

结论不变：填充那一下只能人在 GUI 里点。

**人要做的一次点击**：打开 `cases/A/out/锂电呼吸灯-布局A.eprj3` → 右键任意覆铜 →「重建覆铜」（或菜单 工具 → 重建覆铜），保存。
填完之后告诉本项目，本项目重跑 `export` 并把三块板的 Gerber/BOM/截图与 `finish-note.json` 一起更新。

现在内层由 `tools/pour_fill.js` 填出，`Copper Areas` 不再是 0；报告不再写 `planes-unfilled`。

## 公网展厅

https://37ogpuyyp8kixvzb7ga.traesite.cn/（Trae「我的站点」部署，所有人可见，2026-12-08 15:47）
