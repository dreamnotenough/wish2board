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


### 2.1 客户端自动布线不是确定性的

同一份 `design.json` 连续跑两次 `eda.js route`，得到的走线数量可以差 10–20 条，偶尔会留下
一处 <4 mil 的近失（实测见过 `U3.3(OUT)` 距 `VBAT` 过孔 1.8 mil）。所以
`tools/pcb_finish.sh` 现在按「布线 → 本地 4 mil DRC → 有错就重来」循环，**最多 4 次**，
并把实际次数写进 `out/finish-note.json` 的 `route_attempts`。三个案例最近一次分别是
1 次（A）、1 次（D）、1 次（E）就通过，但机制保留。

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


### 3.1 丝印只贴在器件旁边（本轮修正）

上一版把 `USB-C 5V` / `BAT 3.7V` 放在离连接器 340 mil 的空白处，看上去像「有标注、没器件」。
现在改成贴着器件放，并加了电池极性：

| 文字 | 位置 | 挨着谁 |
| --- | --- | --- |
| `555 BLINKER` | (760, 1170) | 板名（板边，不压任何器件） |
| `USB-C 5V IN` | (300, 790) | J1 正上方 170 mil |
| `BAT 3.7V` | (1090, 790) | J2 正上方 170 mil |
| `+` / `-` | (1030, 700) / (1150, 700) | J2 的 VBAT / GND 脚旁 |
| `LED` | (2060, 800) | D3 左侧 80 mil |

板子上没有 `J3`：位号只有 J1（USB-C）、J2（电池座），其余是 U/R/C/Q/D。若在界面里看到 J3，
那是**旧工程缓存**（`$TEMP/final2` 这份临时副本），重新用
`cases/A/out/锂电呼吸灯-布局A.eprj3` 打开即可。

## 4. 铺铜：边界 + GND 填充矩形

4.1.126 的 `rebuildCopperRegion()` 返回 `undefined`，官方文档也写了「纯 API 创建的覆铜重建会报内部错误」，所以不能走「建 pour → 重建」这条路。最终方案是两步：

1. `eda.js pour --net GND --outline 60,60,2090,1190 --layers 1,2` 建 pour 边界（GUI 里能识别、能手动重建）；
2. `tools/pour_fill.js` 在客户端里按 **10 mil 栅格**算一张覆盖栅格：把非 GND 的焊盘（按外接框）、走线（按线宽+净空）、过孔（按直径）标成障碍，剩余格子贪心合并成矩形，再用
   `pcb_PrimitiveFill.create(layer, ['R', x, y, w, h], 'GND', 0, 10, false)` 逐块落铜；矩形外扩 1 mil 互相搭接，最后只保留**与 GND 铜相连的连通块**，避免悬空孤岛被 DRC 判成 Connection Error。

参数与净空：`grid=10 mil`、`clear=15 mil`（15 − 半格对角 7.07 ≈ 8 mil 净空，稳过嘉立创 6 mil 规则）、板边内缩 25 mil。
外层实测：A 184 块（第 2 层没有 GND 铜，不铺）、D 198 块、E 235 块。客户端 DRC 全部 **passed**，本地 4 mil 口径 0 error / 1 warning。

**内层电源平面也填上了。** 同一个 `pcb_PrimitiveFill.create` 接受内层 id（15–18），所以 `pcb_finish.sh` 在 4/6 层时会额外生成一个 `run_planes.js`，
按 `power_planes` 逐层铺：D 的 `15:GND 13 块 / 16:VBAT 45 块`，E 的 `15:GND 19 / 16:VBAT 53 / 17:GND 37 / 18:VBAT 37`。
内层没有走线，障碍只有通孔焊盘与过孔，所以块数比外层少、平面更完整。

Gerber 里能直接验：D 的 `Gerber_InnerLayer1.G1` 2,747 B、`G2` 6,999 B；E 的 `G1–G4` 3.3–8.1 KB，都不是空层。

> 口径提醒：客户端 DRC 的规则集名仍显示 `JLCPCB Capability(Two Layers Board)`——4/6 层板也按这套两层档规则跑，等于比四层档更保守，不是放宽。

## 5. 层数：2 / 4 / 6 全部跑通（平台只支持偶数层）

| | 案例 A（2 层） | 案例 D（4 层） | 案例 E（6 层） |
|---|---|---|---|
| build | `netcheck OK（52 pins）` | 同 | 同 |
| 布线 | 155 段 / 6 过孔 | 129 段 / 8 过孔 | 135 段 / 8 过孔 |
| 丝印 | 5 条 + 位号 | 同 | 同 |
| 铺铜 | 外层 184 块 | 外层 198 + 内层 58 | 外层 235 + 内层 146 |
| 本地 DRC（4 mil） | 0 error / 1 warn | 0 error / 1 warn | 0 error / 1 warn |
| 客户端 DRC | passed | passed | passed |
| Gerber | 27,711 B（16 文件） | 30,677 B（16 文件，含 G1/G2） | 34,517 B（18 文件，含 G1–G4） |

**3 层、5 层不存在**：嘉立创 EDA 的板层只支持偶数（`build.js` 直接拒绝：`board.layers must be an even integer from 2 to 32`），
所以「二层到六层」在平台允许的范围内就是 2 / 4 / 6 三档，三档都已有产物与 DRC 记录；契约校验也按这条规则判，非 2/4/6 直接拒单。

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


### 2.2 库件 J2 只落在案例 A（2026-12-08）

案例 A 的电池座已换成系统库器件 `XH2.54-2PIN-直针`：原理图连线按库符号 10 mil 的
引脚间距重画（VBAT 段 `[[640,235],[620,235]]`、GND 段 `[[640,225],[620,225]]`，两个电源旗标
分别落在 `620,235` 与 `620,225`），PCB 上仍是自建封装的同位置 `(1090,620)`。

D（4 层）与 E（6 层）**暂时保留自建 `HDR-2.54-2P`**：带库件后客户端自动布线一次约
**17 分钟**，而 `eda.js route` 默认 900 s 预算会直接超时；即使放长到 45 分钟，跑完再
执行铺铜步骤时又出现「走线丢失（0 tracks）」的问题，尚未定位。为了不交付半成品，
D/E 的 `design.json` 与工程产物都退回自建电池座，README 与本文档都如实写明。

重建 D/E 需要：`ROUTE_TIMEOUT_MS=2700000 MAX_ROUTE_ATTEMPTS=1 bash tools/pcb_finish.sh <dir>`，
并在铺铜后核对 `finish-note.json` 的 `tracks` 不为 0。

## 案例 J1（16P USB-C）为什么停在 2 个 DRC 报错

结论先写：**不是摆位问题，是「NC 屏蔽孔」与 GND 走线的规则冲突**。2026-12-08 的六次试摆都验证了这一点。

`TYPE-C-31-M-12` 的 4 个壳孔（`J1.1`–`J1.4`，drill 59 mil）在网表里是 `NC`（不接任何网络）。
客户端的自动布线器把它们当普通障碍物，但 `eda.js route` 出来的 GND 走线会贴着孔边走，于是：

```
error D001: track (GND) is 0.0 mil from pad J1.1 () at [427,835] — min 4
error D001: track (GND) is 0.0 mil from pad J1.4 () at [417,420] — min 4
```

注意括号里是**空的网络名**——规则引擎把"有网络的走线"与"无网络的焊盘"判成不同网络，间距按 0 算。

试过的四条路（都记在这里，免得下一轮重复）：

| 做法 | 结果 |
|---|---|
| J1 旋转 90° / 180°、Y 方向挪 300 mil | 报错在 2–4 个之间来回，最小 1 个，不稳定 |
| R1/R2 挪到角落、与 U2 分开 | 消除了 D013 重叠，但壳孔报错仍在 |
| 把壳孔改成 `GND`（网表 + 4 条 GND 短接线 + GND 标志） | 布局器报 `wire GND touches J1.A8 at 95,205`：壳孔与信号脚在同一条水平线上，短接线会压在 A8 的引脚线上 |
| 删掉壳孔附近的 GND 走线、靠铺铜连通 | 误删了铺铜边界线（`LINE` 记录也带 `GND` 网络），出现 `D003 track crosses the board outline` |

**下一步的唯一正解**（留给下一轮）：壳孔接 GND，但扇出要从**板外侧**绕——在 `x < 95` 处起一根竖线，
四个壳孔各自向左引 70 mil 到该竖线，再在竖线上挂一个 GND 标志。关键是**不要横穿 95–165 这段**
（那是信号脚 A8/B8 的引脚线所在）。

在那之前，`cases/K/` 保持"原理图 16 针全接、PCB 8 信号已布、2 个壳孔间距告警"的状态，
不写进"A/B/D/E 四板零错误"的口径里。

### 2026-12-08 晚：又试了「壳孔朝板外」两版

| 摆法 | 结果 |
|---|---|
| `J1 = [520,1050,270]`（壳孔朝下、对着板边） | `D003 pad J1.3/J1.4 距板边 6.1 mil < 12` —— 壳孔太大，贴着板边就违规 |
| `J1 = [520,900,270]` | 板边问题消失，但 `J1 与 R2 重叠`；把 R1/R2 挪到 (720,300)/(720,1120) 后，又出现 `VBUS 走线 0.0 mil 贴 J1.2(GND)` 与 `C1/R1 重叠` |

结论再确认一次：**这不是靠调坐标能收敛的问题**。壳孔 59 mil、间距规则按异网络算 0，
再加上 16P 封装本身比 6P 宽一倍，任何"就近摆"都会撞；正解只有两条：

1. 壳孔统一接 GND，并从 **x<95 的板外走廊**扇出（上一节已写）；
2. 接受"PCBA 只焊信号针、壳孔靠结构件接地"，把 4 个壳孔标成 `NC` 并在 DRC 里放行
   （需要在客户端 DRC 规则里加豁免，而不是改设计）。

`cases/K/` 仍保持已提交基线（壳孔 NC、8 根信号、2 个壳孔间距告警），未把试验结果写进仓库。

### 2026-12-08 23:0x：16P 终于只剩 1 个告警

按上一节第 1 条（壳孔接 GND + 板外走廊）重做后的结果：

- 网表：`netcheck: OK — schematic ↔ PCB netlists match (62 pins)`（含 4 个壳孔）；
- 布局：`J1 = [520,620,180]`（壳孔朝板外，右侧留出走线走廊），R1/R2 挪到 (700,240)/(700,1000) 让开 J1；
- 布线：`route` 后 145 条线、7 个过孔；`pour_fill` 铺 GND（外两层）；
- 本地 DRC（4 mil）：**1 个 error** —— `pad U3.3 (OUT) 2.7 mil from via (VBAT) at [1565,511]`，
  这已经**不是 J1 的问题**，是 U3 输出脚与 VBAT 过孔的历史遗留；
- 产物：`cases/K/out/manufacture/wishboard-K_gerber.zip`、`wishboard-K_bom.xlsx`，工程 `锂电呼吸灯-16P.eprj3`。

把 U3 顺时针 90° 重摆后：`drc score 82/100 (0 error(s), 6 warning(s))` —— **16P 这版归零**，6 个 warning 是 6 个 NC 焊盘（U2.6/2.7 与壳孔旁的测试点）与环形焊盘提示，不是间距问题。

### BOM 为什么另做一张

客户端导出的 BOM 按 `(Comment, Footprint)` 合并，实测把 5 个电容并成一行 `CAP C0603`、
7 个电阻并成一行 `RES R0603`，`Value` 与 `Supplier Part` 都空着——这张表不能下单。

所以加了 `tools/make_bom.py`：**按位号逐行**，输出 位号 / 值 / 封装 / 立创编号，
缺失会标红并以退出码 1 报警。编号来源优先级：`design.json` 的 `lcsc` >
`tools/lcsc_map.json`（18 颗器件的兜底表）。

案例 K 的结果：`18 颗 / 缺料号 0 颗`，落盘 `cases/K/out/manufacture/wishboard-K_bom.xlsx`。
注意：**给 `design.json` 加 `lcsc` 会改变库解析**（J2 的引脚位置从 640 变 645），
所以只在无源件（C/R）上加，连接器与 IC 走 `lcsc_map.json`，避免重建时几何漂移。

## 坑位补充：`delete` 之后会留墓碑

用客户端 API `pcb_PrimitiveLine.delete(id)` 删线后，保存出来的 `.epcb2` 会留下 body 为空的
`LINE||` 记录（墓碑）。DRC 把它当「没有几何的 track」，于是报
`D003 track crosses the board outline`、`at` 为 `[null,null]`——看起来像走线越界，其实是解析失败。

处理：删除后把文件里 `"LINE"` 且 `||` 之后为空的记录整行去掉，再跑 DRC。脚本里可用
`tools/experimental/patch_inner.py::clean_tombstones()`。

## 铺铜：从「栅格小方块」到「整片地 + 缝合过孔」

上一版铺铜是 10 mil 栅格的独立矩形，视觉上是筛子。问题不在「有没有铺」，而在**没做缝合**：
孤立铜皮之间没有过孔连到地平面，回流路径不成立，DRC 与 EMC 都会挑刺。

现在的做法（`tools/pour_fill.js` 的 `stitch` 参数）：

1. 按 10 mil 栅格、12 mil 净空生成填充矩形，再做同宽上下邻接合并；
2. **两层（1/2）以及内层（15/16）都用「中立网络」重算自由格**——即任何网络（包括同名网络）的铜都算障碍；
3. 在 260 mil 网格上，候选点周围 5×5 个栅格格点在所有层都自由时，才放一个 GND 缝合过孔（`pcb_PrimitiveVia.create(net, x, y, drill=12, diameter=26)`，注意 net 是第一个参数，写反返回 undefined）；
4. 过孔本身也参与净空校验：0 error 才算过。

案例 A 实测：**28 个缝合过孔 + 213 块填充，DRC 96/100（0 error / 2 warning）**，截图见 `docs/images/pour-stitched-A.png`。

4/6 层（D/E）用同一套逻辑时还会撞到 1 个 `track (VBAT) is 0.0 mil from via (GND)`——内层 VBAT 走线与缝合孔位置冲突，
这一版没有强行合并，D/E 保持原 0 error 版本，缝合实验留在 git stash（`D-E-stitched-experiment`），等内层走线重排后再铺。

## 铺铜：热焊盘 + 网格选择（2026-12-10）

- 铺铜仍是「10 mil 栅格矩形填充 + 15 mil 净空」（API 无重建覆铜，只能用填充拼）。
- 新增 **热焊盘（thermal relief）**：同网通孔焊盘周围留 10 mil 环、只开 4 条 16 mil 宽辐条，视觉和工艺上都更像人工铺铜；开关在 `tools/pour_fill.js` 的 `thermal` / `thermalRing` / `thermalSpoke` 参数（默认开）。
- 试过 5 mil 栅格：A 板铜块 277→530，但焊盘周边出现大量单格孔洞（“麻点”），且缝合过孔数下降（21→13），判定更差，已回退到 10 mil。
- 多层板要跑两遍：先外层 `layers:[1,2]`，再内层 `planes:[{layer,net},…]`；`tools/repour_all.sh` 支持 `PLANES`、`POUR_GRID`、`STITCH_SPACING`、`STITCH_KEEPOUT` 环境变量。

## 已知限制：为什么铺铜是 FILL 栅格而不是 POUR 多边形

用户自己的板子（`docs/reference/user-boards.md`）用的是 **POUR 多边形铺铜**（14 个 POUR + 36 个 POURED + 泪滴 714 条）。本机 API 做不到同样形态：

1. `pcb_PrimitivePour.create(...)` 可以建覆铜边框，但 `pour.rebuildCopperRegion()` 在纯 API 创建的覆铜上会报内部错误；
   官方 API 文档原文：「当前版本在纯 API 创建的覆铜上重建会报内部错误，捕获后继续」
   （`skills/easyeda-api/references/classes/IPCB_PrimitivePour.md`）。所以拿不到 POURED 填充。
2. `POURED`（铜皮填充）没有 `create`，只能由 `rebuildCopperRegion()` 产生 → 无法直接写。
3. 泪滴 `TEARDROP` 只出现在文件格式/制造数据枚举里（`PCB_ManufactureData`），没有创建 API；客户端「工具 → 补泪滴」是 GUI 操作。

因此脚本化铺铜只能走 `pcb_PrimitiveFill` 栅格（`tools/pour_fill.js`），我们做了这些逼近：
- 10 mil 栅格（5 mil 试过更差：块数翻倍、DRC 降分）、净空 15 mil、只保留与网络连通的块；
- 热焊盘隔离环（4 辐条，15 mil 间隙）；
- 缝合过孔（140/200 mil 网格，钻 12 / 焊环 26），A 加密后 54 孔；
- 丝印禁布区（A 板）。

### 2026-12-10 实测补充（POUR 创建路径）

- `eda.pcb_MathPolygon.createPolygon(['R',…])` 可造多边形，但 `eda.pcb_PrimitivePour.create(net, layer, poly, 'solid', false, name, 5, 10, false)` 在 headless session 里没有产出可用填充（副本 epcb2 无新增 POUR/FILL 记录），session 关闭后无从校验；
- `POURED` 只有 `set/converted` 相关成员、没有 `create`；`rebuildCopperRegion` 在 4.1.126 返回 undefined —— 两条路都不通。
- 结论维持：**交付版继续用「多边形边界 + FILL 栅格 + 热焊盘 + 缝合孔」**；若要真 POUR，只能在客户端 GUI 里手画区域再重建铜皮。
- 网桥使用注意：`/execute` 必须显式 `return`（`1+1` 返回 null）；只有已激活文档才能取图元（否则 `getAll()` 抛 `reading 'map'` of null）。

## 铺铜观感实验记录（2026-12-10）

| 试验 | 做法 | 结果 | 结论 |
|---|---|---|---|
| 5 mil 栅格 | `POUR_GRID=5` 重铺 A（530 块） | 视觉与 10 mil 无差别，DRC 警告 2→3 | 否掉，保持 10 mil |
| 泪滴（TEARDROP） | `tools/experimental/teardrops.js` 用 FILL 多边形补 158 处 | 大焊盘旁出现「鼓包」，画面更乱，DRC 仍 0 error | 否掉；真泪滴需切向弧，当前 API 造不出 |
| 对比图 | `docs/images/grid-10-vs-5mil.png` | — | 以上两条均不改变交付 |

> 当前交付仍为：FILL 栅格（10 mil）+ 热焊盘（4 辐条）+ 缝合孔（180/140 mil）+ 内外层平面；用户如指定「要 POUR 多边形那种效果」，需先让客户端 API 暴露 POUR 重建（`pcb_PrimitivePour.create` 目前返回空）。
