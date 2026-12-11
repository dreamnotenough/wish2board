# 交付清单：每个产物在哪、怎么验

> 一句话：**8 块板 + 一条命令复现 + 4 分 32.9 秒演示片 + 在线展厅**都在仓库里；
> 只剩「在 Trae 里把站点重新部署一次」这个人点一步（原因见第 5 节）。

## 1. 演示视频（可直接上传）

| 项 | 值 |
| --- | --- |
| 1080p 成片 | `docs/demo/wish2board-demo.mp4` — 1920×1080 / 30 fps / **4 分 32.9 秒** / 20.7 MB |
| 720p 部署版 | `docs/demo/wish2board-demo-720p.mp4` — 8.2 MB（站点单文件上限 10 MB） |
| 音色 | `zm_yunxi`（Kokoro v1.0 开源 TTS，Apache-2.0，可商用）；五音色样音在 `docs/demo/voice-samples/kokoro-*.mp3` |
| 结构 | 2.6 s 开场卡 + 15 页主片（18 种 xfade、章节角标、落版提亮、漂浮运镜）+ 3.2 s 结束卡 |
| 读音 | 旁白里的 8 个拉丁词全部走 `TTS_FIX` 映射（USB-C / DRC / BOM / EDA / Gerber / PD / datasets / Agent） |
| 质检 | `python tools/qc_video.py --video docs/demo/wish2board-demo.mp4` → 五项全过，报告 `docs/demo/qc-report.json` |
| 重建 | `python tools/make_voiced_video.py --voice zh-CN-XiaoxiaoNeural`（约 6 分钟） |
| 静音版 | `docs/demo/wish2board-demo-silent.mp4`（给需要后期配音的场合） |

## 2. 十块板（全部本地 DRC 0 error）

| 板 | 层 | 器件 | 布线 | 过孔 | 铜块 | DRC error | Gerber |
|---|---|---|---|---|---|---|---|
| A | 2 | 18 | 139 | 13 | 277 | 0 | 35,476 |
| B | 2 | 19 | 154 | 73 | 270 | 0 | 31,893 |
| K | 2 | 18 | 171 | 46 | 369 | 0 | 52,497 |
| N | 2 | 18 | 171 | 41 | 379 | 0 | 52,488 |
| L | 2 | 36 | 228 | 192 | 876 | 0 | 51,106 |
| M | 2 | 47 | 252 | 164 | 1062 | 0 | 60,455 |
| D | 4 | 18 | 171 | 43 | 526 | 0 | 42,949 |
| E | 6 | 18 | 132 | 47 | 628 | 0 | 45,514 |

- 每块板一个案例目录：`cases/<id>/out/` = 工程（`.eprj3` + `pcb/` + `sch/`）+ Gerber/BOM + 截图 + `finish-note.json`。
- 原理图画法：A / B / D / E 统一「三团块 + 每脚 NET 标签 + 模块外框（标题+说明）」；L / M 为「电源入口 + 每通道一块」带框（L 3 通道、M 4 通道）；K / N 为 16P 连接器（连接器旁标签挤是构建器格式约束，见 `docs/sch-guidelines.md`）。六板出图见 `docs/images/sch-A.png`、`case-B-schematic.png`、`sch-D.png`、`sch-E.png`、`sch-L.png`、`sch-M.png`。
- 铺铜：脚本生成的 FILL 矩形（10 mil 栅格、15 mil 净空）+ **焊盘热隔离**（10 mil 环 / 4×16 mil 辐条）+ 缝合过孔；多层板外层与内层平面分两遍铺（D 526 块、E 628 块）。API 没有「重建覆铜」入口，这是替代方案，不是没试——见第 4 节。
- 复现：`bash tools/pcb_finish.sh <工程目录> PCB1`（build → 布线 → 丝印 → 铺铜 → 导出 → 截图 → DRC）。
- 批量重铺：`DIRS=... STITCH_SPACING=200 POUR_GRID=10 PLANES='[...]' bash tools/repour_all.sh`。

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
