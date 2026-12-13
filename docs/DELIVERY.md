> **历史记录，已由第二版替代。** 当前安装、参赛、视频和安全限制请以[项目首页](../README.md)、[实测数据](../docs/replay.md)和[硬件复查](../docs/KNOWN_ISSUES.md)为准。下文旧版参数、发布状态与下单结论均不再适用。

# 交付清单：每个产物在哪、怎么验

> 一句话：**12 块板 + 一条命令复现 + 4 分 23.8 秒演示片 + 在线展厅**都在仓库里；
> 只剩「在 Trae 里把站点重新部署一次」这个人点一步（原因见第 5 节）。

## 1. 演示视频（可直接上传）

| 项 | 值 |
| --- | --- |
| 1080p 成片 | `docs/demo/wish2board-demo.mp4` — 1920×1080 / 30 fps / **4 分 23.8 秒** / 24.7 MB |
| 720p 部署版 | `docs/demo/wish2board-demo-720p.mp4` — 8.2 MB（站点单文件上限 10 MB） |
| 音色 | **`zh-CN-XiaoxiaoNeural`（Edge TTS 晓晓，按用户选定）**；候选样音在 `docs/demo/voice-samples/`（Kokoro 5 + Edge 3） |
| 结构 | 2.6 s 开场卡 + 15 页主片（18 种 xfade、章节角标、落版提亮、漂浮运镜）+ 3.2 s 结束卡 |
| 读音 | 旁白里的 8 个拉丁词全部走 `TTS_FIX` 映射（USB-C / DRC / BOM / EDA / Gerber / PD / datasets / Agent） |
| 质检 | `python tools/qc_video.py --video docs/demo/wish2board-demo.mp4` → 五项全过，报告 `docs/demo/qc-report.json` |
| 重建 | `python tools/make_voiced_video.py --voice edge:zh-CN-XiaoxiaoNeural`（约 6 分钟；出 1080p 后再压 720p，须 <10 MB） |
| 静音版 | `docs/demo/wish2board-demo-silent.mp4`（给需要后期配音的场合） |

## 2. 十二块板（仓库内工程与交付目录一致，DRC 见 PER 板）

| 板 | 层 | 器件 | 布线 | 过孔 | 铜块 | Gerber 字节 |
|---|---|---|---|---|---|---|
| A | 2 | 18 | 150 | 139 | 327 | 50,289 |
| B | 2 | 19 | 154 | 160 | 340 | 44,983 |
| D | 4 | 18 | 140 | 163 | 442 | 56,866 |
| E | 6 | 18 | 163 | 184 | 476 | 61,136 |
| K | 2 | 18 | 177 | 141 | 475 | 71,378 |
| L | 2 | 36 | 345 | 691 | 312 | 64,316 |
| M | 2 | 47 | 456 | 590 | 429 | 66,774 |
| N | 2 | 18 | 163 | 136 | 470 | 69,974 |
| P | 2 | 13 | 158 | 232 | 949 | 70,081 |
| Q | 2 | 18 | 168 | 160 | 359 | 66,630 |
| R | 2 | 14 | 71 | 163 | 274 | 51,685 |
| T | 2 | 13 | 73 | 320 | 400 | 55,046 |

> 本表由 `cases/<id>/out/pcb/PCB1.epcb2` 直接统计（LINE/VIA/FILL 记录数），2026-12-12 最后一次
> 「收窄达标 + clear=16 重铺 + 重导 Gerber」之后复核，生成脚本 `tools/update_delivery_table.py`（数据源 `finish-note.json`）。
> 计数口径：上表按 `.epcb2` 里**有 body 的 LINE/VIA/FILL 记录**数（含并到内层平面上的缝合孔）；
> `drc.js` 打印的 `vias` 只数它参与检查的外层铜对象，两者会差几十个（L：记录 286 / DRC 213），都以记录数为准。
> 铺铜/收线口径：电源网络 24 mil（用户板规格 24–40 mil 的下沿）、信号 8–10 mil；`POUR_CLEAR=16`（栅格 10 mil 时最坏边距 = C−7.07−1 ≥ 6）；冲突走线按客户端 DRC 逐条收窄（`tools/client_drc_fix.py`）。逐板当前值见下表与 `cases/<id>/out/drc-client.json`。
> 客户端规则集 `JLCPCB Capability(Two Layers Board)`（铜厚 1oz、安全间距 6 mil）现跑：
> **A/B/D/K/L/M/N/P/Q/R/T 通过（0 条）**；其余 E 5（合计 5 条），
> 均为封装配图或布线器选孔类，根因与下一步见 `docs/KNOWN_ISSUES.md`。
> 本地 6 mil 引擎（`drc.js --clearance 4`）：**11/12 板 0 error**
> （E 非零；E 为 J1 两个同网络焊盘的短桩）。

- 每块板一个案例目录：`cases/<id>/out/` = 工程（`.eprj3` + `pcb/` + `sch/`）+ Gerber/BOM/CPL + 截图 + `drc-client.json`。
- 原理图画法：A/B/D/E 统一「三团块 + 每脚 NET 标签 + 模块外框」；K/N 为 16P 连接器（连接器旁标签挤，见 `docs/sch-guidelines.md`）；
  L/M 为「电源入口 + 每通道一块」，**2026-12-11 已把 A0 压到 A2（L 10 页→1 页，M 同）**，见 `docs/PROGRESS.md §3.8`。
- 铺铜：脚本生成的 FILL 矩形（10 mil 栅格、12 mil 净空）+ **焊盘热隔离**（10 mil 环 / 4×8 mil 辐条）+ 缝合过孔；
  多层板外层与内层平面分两遍铺。API 没有「重建覆铜」入口，这是替代方案，不是没试。
- 复现：`bash tools/pcb_finish.sh <工程目录> PCB1`；批量重铺 `DIRS=... bash tools/repour_all.sh`。

## 3. 案例与命令（八板 + 拒单）

| 案例 | 内容 | 命令 |
| --- | --- | --- |
| A | 合规愿望：锂电池 + Type-C + 555 呼吸灯，2 层 | `python agent/pipeline.py --case cases/A` |
| B | 改版愿望：0.5 Hz、OUT 加测试点、锁定项不动 | `python agent/pipeline.py --case cases/B` |
| C | 不可行愿望：5 元 4 层带 PD 100W → 拒单 | `python agent/pipeline.py --case cases/C --skip-llm` |
| D | 四层愿望：内层 15 GND / 16 VBAT | `bash tools/pcb_finish.sh cases/D PCB1` |
| E | 六层愿望：Inner1–4 全启用 | `bash tools/pcb_finish.sh cases/E PCB1` |
| K / N | 16P USB-C 全引脚（D+/D-/SBU/全部 VBUS/GND） | `python agent/pipeline.py --case cases/K` |
| L / M | 3 通道 / 4 通道 555 调光 | `python agent/pipeline.py --case cases/L` |

离线自检：`python agent/selftest.py` → **49/49**。

## 4. 覆铜为什么是脚本铺而不是原生覆铜

| 尝试 | 结果 |
| --- | --- |
| `pcb_PrimitivePour.create(...,'solid',...)` | 只建边界，`filled:false` |
| `pour.rebuildCopperRegion()` | 返回 `undefined`（4.1.126 实测） |
| `pcb_PrimitivePoured.convertToFill()` | 抛 `Cannot read properties of null (reading 'map')` |

所以用 `tools/pour_fill.js` 按栅格写 `pcb_PrimitiveFill`：电气上等同整面地、Gerber 里是真实铜；代价是没有圆弧倒角（10 mil 栅格边缘是阶梯状）。

## 5. 只剩这个人点一步：站点部署

- 线上 `/contest/` 最后一次验证是 12-10 10:29（页面 1,339,622 B、视频 8,630,985 B，逐字节一致）。
- 之后又重铺了铜、重出了专题页（`blog/contest/index.html` 1.16 MB），需要再部署一次；根页面 `site/index.html` 也是新版未部署。
- 在 Trae：「我的站点」→ wish2board → 发：
  `把 F:\嘉立创比赛\wish2board\blog\contest 重新部署到 /contest/；把 F:\嘉立创比赛\wish2board\site 部署为站点根页面。`
- 部署后用 `curl -o /dev/null -w "%{http_code} %{size_download}"` 复核即可。

## 6. 目录导航

| 位置 | 内容 |
| --- | --- |
| `agent/` | 契约校验、愿望解析、组合与拒单、双 DRC、电源核算、导出、模型矩阵、自检 49 项 |
| `cases/<id>/` | 十块板的 design.json / 产物 / 体检报告 |
| `tools/` | 布线与铺铜、视频流水线、专题页/看板/评审台生成 |
| `docs/` | 设计依据、规范（`reference-norms.md`）、铺铜（`pcb-layout.md`）、原理图纪律（`sch-guidelines.md`）、目标对照（`objective-audit.md`） |
| `docs/images/` | 现行渲染：`boards-8.png`、`sch-A/D/E.png`、`case-B-schematic.png` |
| `docs/archive/` | 过程图（不代表现状） |

- 本地成品目录：`F:\嘉立创比赛\PCB工程\`（八个工程文件夹，每个含 .eprj3 / PCB截图 / 原理图截图 / 产物 Gerber+BOM / 数据.json；先看 `全部板_8块.png` 与 `README.md`）。旧版已挪到 `F:\嘉立创比赛\备份\PCB工程_旧版_20261210_1153\`。

## 加练题型（超出 555 板）

- `cases/P`：TB6612FNG 双路电机驱动模块（13 件，0 error，`docs/images/case-P-pcb.png`）。
- `cases/Q`：STM32F103C8T6 最小系统板（LQFP-48 + 8MHz + AMS1117-3.3，0 error，`cases/Q/out/pcb.png`）。

## 已知问题

各板剩余违例（客户端 DRC）逐条列在 [`docs/KNOWN_ISSUES.md`](#docs/KNOWN_ISSUES.md)，
由 `python tools/gen_known_issues.py` 从 `cases/<id>/out/drc-client.json` 生成，
与交付目录每块板的 `数据.json` 同源。当前合计 **8 条**（E 5 / K 3），全部是转换封装的内部几何；12 块里 10 块客户端零违例。


> 12 块板体检报告合集：`docs/wish2board-reports.pdf`（37 页）。
