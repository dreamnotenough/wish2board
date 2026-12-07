# PCB 布局、布线、丝印与层数：这一版是怎么做出来的

> 这份文档对应 2026-12-08 的板子重做：布局重排、自动布线、丝印补齐、层数从 2 层扩到 6 层。
> 所有数字都能在 `cases/A/out/`、`cases/E/out/` 里找到原始文件。

## 1. 布局：按焊盘外框排，不按器件原点排

第一版布局的问题很直观：器件原点不重叠，但焊盘互相压。原因是 0603、SOP8、DIP8 的"原点"大多在几何中心，
而焊盘会向两侧伸出。0603 的焊盘外框约 60×35 mil，SOP8 约 150×230 mil，USB-C 座子约 252×250 mil。

这一版的做法：

1. 先按信号流分四段：**USB-C 进电 → CC/充电 → 电池座 → 555 定时 → 驱动/LED**，从左到右单向走线。
2. 每段内部按"大件先落位"排：连接器贴边、IC 居中、阻容靠近它服务的引脚。
3. 相邻器件之间留 **≥60 mil** 的丝印间距；横向同排器件对齐到同一条 y，纵向同列对齐到同一条 x。
4. 全部器件旋转 0°（0603 统一横向），避免旋转后外框换算出错。

定稿坐标（`cases/A/design.json` 的 `pcb.place`）：

| 器件 | 坐标 | 器件 | 坐标 | 器件 | 坐标 |
| --- | --- | --- | --- | --- | --- |
| J1 USB-C | 300, 620 | U2 TP4056 | 820, 620 | U3 NE555 | 1540, 620 |
| R1 | 560, 520 | R3 | 820, 880 | R5 | 1400, 880 |
| R2 | 560, 720 | C1 | 720, 330 | R6 | 1540, 880 |
| C2 | 880, 330 | J2 电池座 | 1090, 620 | C5 / C4 / C6 | 1420 / 1570 / 1720, 330 |
| Q1 | 1870, 700 | R7 | 1870, 900 | R8 | 2020, 600 |
| D3 LED | 2090, 720 | | | | |

试过但回退的两个方案：U3 旋转 90°（本地 DRC 3.1 mil 近失变多）、C1/C2/R3 再拉开（5 mil 错误从 3 个升到 5 个）。

## 2. 布线：用客户端自己的布线器

自研的 A* 布线器（`tools/pcb_route.py`）能连通 13 个网，但落到客户端后本地 DRC 报 102 个错
（87 个 `D001` 间距 4 mil、9 个未连通）。根因是障碍膨胀只加了 clearance、没算两条线各自的半宽，
在 10 mil 栅格上并排 8 mil 线只剩 2 mil。**放弃自研，改用客户端内置布线器**：

```bash
node "$SKILL/scripts/eda.js" route --dir out
```

实测 13/13 网全连通，25–28 s，落铜 131–155 条、2–8 个过孔。客户端布线器按约 **0.10 mm（≈3.9 mil）**
间距走线，所以本地按 4 mil 校验时 0 error；按 5 mil 校验会抓出 3–4 个 4.1 mil 的近失（集中在
U2 上方 GND↔PROG 一带与 Q1/U3 附近）——这一点如实写在报告里，不假装 5 mil 全过。

## 3. 丝印：板名、接口、极性

`node scripts/add-pcb-text.js --dir out --pcb PCB1 --layer 3` 共五条：

| 文字 | 位置 | 字号 | 作用 |
| --- | --- | --- | --- |
| `555 BLINKER` | 760, 1170 | 70 | 板名 |
| `USB-C 5V` | 300, 960 | 46 | 输入口标注 |
| `BAT 3.7V` | 1090, 960 | 46 | 电池口标注 |
| `LED` | 2060, 880 | 40 | 输出标注 |
| `GND` | 1150, 1170 | 40 | 接地标注 |

位号（R1/R2/U2…）由封装自动渲染。第一版把 `LED` 放在 D3 焊盘上，被 D011 检出，已下移 140 mil。
**丝印必须在最后一次 `build.js --force` 之后加**，否则会被覆盖。

## 4. 铺铜：边界 + GND 填充矩形

4.1.126 的 `rebuildCopperRegion()` 返回 `undefined`，官方文档也写了「纯 API 创建的覆铜重建会报内部错误」，所以不能走「建 pour → 重建」这条路。最终方案是两步：

1. `eda.js pour --net GND --outline 60,60,2090,1190 --layers 1,2` 建 pour 边界（GUI 里能识别、能手动重建）；
2. `tools/pour_fill.js` 在客户端里按 **10 mil 栅格**算一张覆盖栅格：把非 GND 的焊盘（按外接框）、走线（按线宽+净空）、过孔（按直径）标成障碍，剩余格子贪心合并成矩形，再用
   `pcb_PrimitiveFill.create(layer, ['R', x, y, w, h], 'GND', 0, 10, false)` 逐块落铜；矩形外扩 1 mil 互相搭接，最后只保留**与 GND 铜相连的连通块**，避免悬空孤岛被 DRC 判成 Connection Error。

参数与净空：`grid=10 mil`、`clear=15 mil`（15 − 半格对角 7.07 ≈ 8 mil 净空，稳过嘉立创 6 mil 规则）、板边内缩 25 mil。
实测：A 层 1 有 184 块、层 2 因该层没有 GND 铜而不铺；D 201/33 块；E 177/22 块。客户端 DRC `JLCPCB Capability(Two Layers Board)` **passed**，本地 4 mil 口径 0 error。

内层电源平面（4/6 层的 15–18）仍是 pour 边界：`pcb_PrimitiveFill` 的 `layer` 只接受外层填充层枚举，内层要先在 GUI 里重建一次。这一点在 README 的已知限制里如实写着。

## 5. 层数：2 层与 6 层都跑通

| | 案例 A（2 层） | 案例 D（4 层） | 案例 E（6 层） |
| --- | --- | --- | --- |
| 叠层 | Top / Bottom | Top / Bottom + Inner1–2（15–16） | Top / Bottom + Inner1–4（15–18） |
| 内层平面 | — | 15 GND / 16 VBAT | 15 GND / 16 VBAT / 17 GND / 18 VBAT |
| netcheck | OK（52 pins） | OK（52 pins） | OK（52 pins） |
| 本地 DRC（4 mil） | 0 error / 1 warning | 0 error / 1 warning | 0 error / 1 warning |
| 客户端 DRC | passed（JLCPCB Capability） | passed | passed |
| 布线 | 155 tracks / 6 vias | 138 tracks / 7 vias | 131 tracks / 8 vias |
| Gerber | 23,881 B | 25,112 B | 26,598 B |
| BOM | 7,228 B | 7,228 B | 7,230 B |

三个案例是**同一份 placement、同一套丝印**，只改 `board.layers` 与内层平面分配——这也是「换层数不改设计」
最直接的证据。每份产物旁边都有 `out/finish-note.json`，记录该次重做的 tracks/vias/pours/DRC/字节数。

唯一 warning 是 `D007 U2.6 / U2.7 无网络`——TP4056 的 STDBY/CHRG 是开漏状态脚，本设计不接 MCU，
属于设计性 NC，不是漏连。

4 层（案例 D）走的是同一条流水线，差别只是内层平面为 15 GND / 16 VBAT；它的状态记 `planes-unfilled`，
原因同上（填充要一次 GUI 点击）。

## 6. 复现

```bash
cd wish2board
# 2 层：案例 A 的定稿板
bash tools/pcb_finish.sh "$(pwd)/cases/A" PCB1

# 6 层：案例 E
bash tools/pcb_finish.sh "$(pwd)/cases/E" PCB1
```

脚本做六件事：`build.js --force` → `eda.js route` → 五条丝印 → 铺铜边界 → **GND 填充矩形** → 导出 Gerber/BOM + 截图 + DRC。
结果落在 `<case>/out/`：`*.eprj3`、`manufacture/wishboard-*_gerber.zip`、`manufacture/wishboard-*_bom.xlsx`、`pcb.png`、`drc.json`、`pour.json`。

## 7. 已知问题

- 截图右下会看到一条多余的板框线（客户端把 outline 画了两遍，第二遍偏移），不影响 Gerber 与 DRC，属显示问题。
- 内层电源平面仍需在 GUI 里重建一次（外层已由 `pour_fill.js` 填满，见第 4 节）。
- 客户端布线器按 0.10 mm 间距，若要严格 5 mil，需要在客户端里调布线规则或手工推开 U2 上方与 Q1 两处。
