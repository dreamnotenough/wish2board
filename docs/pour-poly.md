# 整块多边形铺铜（POUR 形状 FILL）说明

> 2026-12-10 起，12 块交付板的 GND 铺铜从「10 mil 栅格 FILL」切到「一整块多边形 FILL」。

## 为什么换

旧做法用 10 mil 栅格拼出铜面（`tools/pour_fill.js`），在斜走线、斜角焊盘附近边缘是**台阶状**，还会留下孤立小铜岛；肉眼与嘉立创客户端铺铜差别明显。用户看过截图后的反馈就是「铺铜没达到预期」。

新做法直接生成多边形轮廓：按 5 mil 栅格做「铜/净空」布尔掩码，沿边界追踪出外轮廓 + 内部孔洞，Douglas-Peucker 抽稀后交给 `pcb_MathPolygon.createPolygon`，再 `pcb_PrimitiveFill.create` 落一个整块 FILL。边界因此是平滑斜线。

## 实现

- 引擎：`tools/pour_poly.js`（走 `eda.js run --pcb`，在客户端内执行）
  - 输入 CONFIG：`w/h`（板尺寸 mil）、`inset`、`grid`、`clear`（净空 mil）、`layers`、`net`、`thermal`、`simplify`（RDP 容差）、`dryRun`、`cleanExisting`。
  - 流程：读焊盘/走线/过孔 → 5 mil 栅格打掩码（铜=1，焊盘/走线+净空=0；同网焊盘中心保留 5×5 做热焊盘辐条）→ 边界追踪（外轮廓 + 孔洞，用 BFS/奇偶判定）→ RDP 抽稀 → 每层每个连通块创建一个 FILL → `save()`。
  - 先删同网络旧 FILL（`cleanExisting`），否则新多边形被旧块盖住、DRC 会重复计。
- 批处理：`python tools/repour_poly.py [--cases A,B] [--grid 5] [--clearance 12]`
  - 读每块板 `design.json` 的 `board.width/height` 自动配 CONFIG；
  - 单板约 50–60 s，12 板一轮约 12 分钟；
  - 结果写 `cases/repour-poly-results.json`，含每板 polys 数、删掉的旧块数、DRC 错误/告警/评分。

## 口径与已知限制

- 本地 DRC 的 `D006 no copper pour on the board` 统计的是 **POUR 原语**，多边形 FILL 不在其列；此条按「已知口径误报」记录，不视为缺陷。
- `D007`（个别 NC 焊盘无网络，如 U2.6/U2.7）是封装引脚映射导致的既有提示。
- 真实客户端里如果要看 POUR 语义（重建铜皮），仍需 GUI 操作；CLI/API 只能落 FILL 几何（详见 `docs/pcb-layout.md` 的「铺铜」一节）。

## 12 板结果（2026-12-10）

| 板 | 层/规模 | polys | 结果 |
|---|---|---|---|
| A 2 层 18 件 | 6 | 0 err / 2 warn / 94 | 平滑斜边 |
| B 2 层 19 件 | 13 | 0 err / 2 warn / 94 | 含 TP1 |
| K/N 2 层 16P | — | 0 err | 见 `cases/repour-poly-results.json` |
| L 2 层 3 通道 | — | 0 err | — |
| M 2 层 4 通道 | — | 0 err | — |
| D 4 层 | — | 0 err | 内外层都铺 |
| E 6 层 | — | 0 err | 内外层都铺 |
| P/Q/R/T | — | 0 err | 后加的复杂板 |

> 精确数字以 `cases/repour-poly-results.json` 与各板 `out/finish-note.json` 为准。
