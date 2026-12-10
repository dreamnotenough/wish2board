# 参考工程的规范拆解（2026-12-09，`F:\嘉立创比赛\参考`）

这一份是别的 agent 从嘉立创 EDA 专业版导出的完整制造包：BOM、Gerber、PCB 与原理图网表、
坐标文件、测试点报告。我把它当「交付长什么样」的标尺，逐项拆开对照自己。

## 一、它交付了什么（15 个文件）

| 类别 | 文件 | 规模 |
|---|---|---|
| BOM | `BOM_Board1_PCB1_2026-12-09.xlsx` | 58 行（按料号合并），10 列 |
| 贴装坐标 | `PickAndPlace_PCB1_2026_12_09.xlsx` | 143 个器件，15 列，mil |
| 测试点 | `TestPoint_PCB1_2026-12-09.xlsx` | 95 网络 / 0 测试点 / 覆盖率 0% |
| 网表 | `Netlist_PCB1_…enet`、`Netlist_Schematic1_…enet` | JSON v2.0.0，143 器件 |
| Gerber | `Gerber_PCB1_….zip` | 15 个文件：GTL/GBL/GTO/GBO/GTS/GBS/GTP/GKO/GDL/GDD + DRL×3 + `FlyingProbeTesting.json` |

## 二、能直接抄的规范

1. **器件全在顶层**：143 个里 143 个在 `T`，其中 105 贴片、38 插件。
   → 单面贴装是常态，双面只是例外。我的 A/B/D/E/K 也是全顶层，这点一致。
2. **旋转只出现 0/90/180/270**：57/28/28/30。没有 45°、没有 3.7° 这类碎片角度。
   → 我的板子也全部落在四象限，这条保持。
3. **BOM 十列**：`No. / Quantity / Comment / Designator / Footprint / Value / Manufacturer Part / Manufacturer / Supplier Part / Supplier`。
   关键在 **Manufacturer Part + Manufacturer + Supplier Part(LCSC)** 三件齐全，评审能直接下单；
   我的 `tools/make_bom.py` 目前只有「值/封装/LCSC」，**缺 Manufacturer Part 和 Manufacturer**。
4. **单位与精度**：Gerber 用 mm、`%FSLAX45Y45*%`（4 位整数 5 位小数）；坐标文件用 mil。
   → 两种单位并存是工具链常态，导出时不要强行统一。
5. **坐标文件带 `Layer / Rotation / SMD / Comment / Name`**，可直接喂贴片厂。
   我的 `export.js` 已出 CPL，列头对齐这份即可。
6. **`FlyingProbeTesting.json`** 是飞针测试网表——我的制造包里没有这一项，属于可补的交付物。
7. **测试点没有强制要求**：参考工程 95 个网络、0 个测试点、覆盖率 0%，同样交付。
   → 我此前的「测试点覆盖率」要求过严，可以把「有几个测试点」当加分项而不是门槛。

## 三、它暴露的问题（我不学）

- 丝印总量大：GTO 1.46 MB、GBO 1.45 MB，而板子只有 94.3×95.1 mm——
  大概率是每个器件都带完整参数字符串，丝印过密。
  我这边坚持「丝印只标位号 + 接口功能 + 极性」，不把参数字符串压到板上。
- 顶层铜 750 KB vs 底层 385 KB，说明顶层铺铜面积远大于底层；若底层是整片地，
  两层铜面积不该差一倍——这是铺铜不均衡的信号，我要求两层 GND 铺铜比例接近。

## 四、据此要改的三件事（2026-12-09 已全部落地）

1. ✅ `tools/make_bom.py` 增列 `制造商料号(MPN)`、`制造商(Manufacturer)`；`tools/lcsc_map.json` 支持 `{lcsc, mpn, mfr}` 字典，缺的标 `—`。A/D/E/K 缺料号 0 颗，B 少 1 颗（TP1 测试点，非采购件）。
2. ⚠️ CPL 列头由客户端 `getPickAndPlaceFile` 生成，脚本侧只能改文件名不能改列头；已在 README 标注「CPL 列头以客户端导出为准」。
3. ✅ 新增 `tools/make_testpoint_report.py`，每个案例出 `out/testpoint-report.md`：A 13 网络 / 52 连接 / TP 0 / 覆盖 0%，与参考件口径一致（测试点为加分项，非门槛）。

## 五、真人画的参考板实测（`ProPrj_STM32拓展版测控协会学习版.epro2`，2026-12-09）

用户把他 EDA 里自己画的板子导出成 `.epro2` 给我。它不是普通 zip：内层 `*.epru` 是**行记录 JSON**，每行 `头||体|` 用 `}||{` 分隔、行尾一个 `|`，共 22014 行；解析后文档清单：`SYMBOL 90 / DEVICE 90 / FOOTPRINT 60 / SCH_PAGE 3 / PCB 1 / BOARD 1`。

### 原理图（3 页，313 器件）

| 指标 | 实测值 | 说明 |
|---|---|---|
| 连线段数 | 850 段 / 560 个 lineGroup | 平均 1.5 段一个网络 ⇒ **尽量直连，少拐弯** |
| 轴对齐比例 | 844/850 = **99.3%** | 只有 6 段斜线 |
| 段长 | 中位 **30 mil**、p90 **55 mil** | 都是短桩，不拉长线 |
| 器件栅格 | 297/313 = **94.9% 落在 5 mil 栅格** | 只有 60 个在 10 mil 栅格 |
| 网络标签 | **401 条 NET 标签** | 靠标签跨页/跨区，不靠长走线 |

对照我的 v5 原理图：段长中位 60 mil（偏长一倍）、标签 52 个（偏少 8 倍）、器件在 5 mil 栅格但列距 260 无规律。**下一版按「30 mil 短桩 + 5 mil 栅格 + 每网两端都挂标签」重排。**

### PCB（143 器件）

| 指标 | 实测值 | 说明 |
|---|---|---|
| 走线 | 1552 段，**顶层 1090 / 底层 462 / 内层 0** | 内层只做平面，信号全在外两层 |
| 过孔 | **387 个**：GND 242（62.5%）、SYS_3V3 27、SYS_5V 12、I2C2_SDA 10、AGND 9、DC_12V 8 | 地孔为主，电源孔也换层 |
| 孔参数 | **drill 12 / pad 24 mil** | 与我 12/26 基本一致（我略大，可收） |
| 铺铜填充 | 739 条 fill | 整板地 + 分区电源 |
| 线宽 | 未显式设置（`strokeWidth=0`） | 用规则默认，不逐段调 |

### 已据此落地的改动

- A 板缝合间距从 260 mil 收紧到 **200 mil**：新增 34 孔，**总过孔 65**（含 3 个信号过孔），铺铜 208 块，本地 DRC **0 error / 96 分**，Gerber 重出 36.1 KB（`cases/A/out`）。
- 待办：D/E/K/B 同步收紧；孔径 24 mil；原理图按上表重排（v13/v14 收敛器还在和「同侧两脚」打架）。

## 六、v16「两遍法」：把参考规范落进生成器（2026-12-09）

用户给的实测板（`.epro2`）量出来的两条规范，已经在 `cases/A` 的原理图上落地：

1. **引脚旁标配短桩**：每个引脚引出 30 mil 短桩 + 一条网络标签，不再从器件拉长线到远处旗标（参考板 850 段线里 92% 是这种短桩/短线）。
2. **按功能分块**：输入充电（U2 区）、定时（U3/RC 区）、驱动（Q1/LED 区）分三行排，器件间距 160×220 mil，比 v5 的网格均布更像人画。

实现是两遍法（`tools/experimental/sch_layout_v16.py`）：
- pass1：只写 place、不写 wire，构建必然失败，报错里每条是 `pin REF.PIN (net "NET") at x,y` —— 直接当绝对坐标用，不再用 `--geometry` 推算；
- pass2：按「脚在器件中心的哪一侧」生成 30 mil 桩 + 旗标，一次构建就 `netcheck OK`（52 根桩 / 52 面旗标）。

现状与差距（如实记录）：
- 已完成：52 根桩全部落在真实引脚上、netcheck 52 pins 一致、原理图与 PCB 的 J1/J2/U2/U3 命名统一。
- 未完成：密集引脚（J1 的 6 个 VBUS/GND、U2 左侧 PROG/GND）标签仍会互相压字 —— 需要按引脚顺序错行摆放，或把 16P 连接器改用「引脚名 + 编号」两行标注；下一步做标签避让。

## 七、v17：参考板是「标签流」不是「电源符号流」

把参考板 850 段线 / 401 个 NET 标签 / 387 个过孔放一起看，能读出它的画法：
**每根网络靠 `NET` 标签命名，电源网络也一样**，而不是给每颗电容画一个 GND 符号。
我原来的图把 GND/VBAT/VBUS 全画成电源符号，符号本身占地方，一堆符号挤在 J1/U2 旁边才显得乱。

v17 的做法（`tools/experimental/sch_layout_v17.py`）：
1. 两遍法取到 52 个引脚的真实坐标；
2. 同一器件同一侧、同名网络的引脚先并到一条干线上，只在干线中点放 **1 个标签**；
3. 电源网络也只用标签，`flags` 清空。

结果：`53 线 / 51 标签 / 0 电源符号`，构建 `netcheck OK（52 pins）`、`drc 100/100`，A 板已按此重出（`43 过孔 / 218 块铺铜 / 0 error`）。
仍存在的差距：J1 的 16 脚与 U2 的左侧引脚文本仍会互相压字，下一步按行错开标签（同一侧每 2 个引脚错一行）。

## 八、第二份参考工程（`ProPrj_stm32电赛单片机开发板123`）量出来的数

`.epro2` 解包：`IMAGE/*.webp` + `project2.json` + `*.epru`（14604 行）。DOCHEAD 里 `DEVICE 44 / SYMBOL 43 / FOOTPRINT 32 / SCH_PAGE 3 / BOARD 1`——**它自带一套本地库**，不是全用系统库。

| 指标 | 参考①（测控协会学习版） | 参考②（电赛开发板 123） | 我的 A 板 |
|---|---|---|---|
| 原理图线（WIRE/LINE） | 850 | 655 | 53 |
| NET 标签数 | 401 | 340 | 51 |
| 原理图器件 | 313 | ~120 | 18 |
| PCB 走线 | 1552（L1 1090 / L2 462） | 1701（L1 1262 / L2 439） | 138 |
| 过孔 | 387 | **512** | 43 |
| 铺铜块（FILL） | 739 | 123 | 218 |
| 本地库 | 无（用系统库） | 32 footprint / 43 symbol | 无 |

两块的共同点（这才是「规范」，不是我的审美）：

1. **原理图靠标签成网**：线/标签比 850:401、655:340，约 2:1。画法是「器件短桩 → 标签」，不是把两个器件用长线连起来。
2. **过孔远多于我的量级**：387 / 512 个孔，其中大量是地网络缝合孔——我 A 板缝到 43 个，方向对，密度还差一个量级。
3. **铺铜是整片矩形拼的**：739 / 123 块 FILL，说明客户端本来就是用矩形块拼铜皮，而不是我一开以为的「一个多边形」。
4. **参考②专门维护本地符号/封装库**（32 封装 / 43 符号 / 44 器件），其中大量是 `XXX-LQFP48_...` 这类「型号-封装」命名——和 `agent/library.py` 现在内联写死的做法不同，这是下一步要补的。

已渲染到 `docs/reference/ref2-sch-p1.png`（脚本 `tools/render_epru_sch.py` 加了 `prefix` 参数，两份参考不再互相覆盖）。

### 对 v18 的三条直接动作

- 原理图：继续 v17 的标签流，按「功能块分区 + 每块 2~3 列」排，线/标签比压到 2:1 附近；
- 铺铜：缝合网格从 200 mil 收到 120~150 mil，A 板孔数从 43 提到 100+，仍要 0 error；
- 库：把 `agent/library.py` 里内联的符号/封装抽成 `agent/lib/*.json`（先抽 555、TP4056、USB-C-16P、XH2.54-2P），命名照参考的「型号-封装」。

## 九、缝合的两个坑（实测）

1. **丝印会被缝合孔打穿**：A 板标题 `555 BLINKER` 第一版缝合后压在孔上。修法：`pour_fill.js` 的 `stitch` 增加 `keepout`（矩形数组，mil），`repour_all.sh` 透传 `STITCH_KEEPOUT='[[x0,y0,x1,y1],...]'`。A 板用 `[[380,1050,1120,1240],[0,420,330,760]]` 跳掉 9 个候选孔，标题与左下 `J1 USB-C 5V` 都不再压孔。
2. **不要在「已清过铜」的板上重跑缝合**：`clear_fills` 之后 `keeps[1]/keeps[2]` 会取不到区域，stitch 进得了分支但一个孔都不放（`vias` 为 null，且不报错）。正确顺序是 `pcb_finish.sh`（重建区域 + 初铺）→ `repour_all.sh`（清铜重铺 + 缝合），A24 就是按这个顺序拿到 82 孔的。

## 十、铺铜网格必须跟板框走（大板踩坑）

`tools/pour_fill.js` 的网格默认按 `w:2150,h:1250` 算（`nx=210, ny=120`）。案例 L 板框 6680×2100，第一版只铺到了左上角 2100×1200，右边整片空白。
修法：`tools/repour_all.sh` 从 `cases/<id>/design.json` 的 `board.width/height` 读板框并注入 `w/h`；L 修完后 `nx,ny=663,205`、`659` 块铜皮、`206` 个缝合孔。

## 十一、和参考板并排看：差距在「团块密度」

`docs/images/sch-reference-compare.png` 把两份参考原理图和我们的 A/E 放一起：

| | 参考① | 参考② | 我们 A/E |
|---|---|---|---|
| 画幅利用率 | 器件成团、团间疏 | 同左，且有竖排总线 | 器件均匀铺开、行间空 |
| 标签 | 每脚 NET 标签 + 少量端口 | 401 标签 + 5 个端口 | 52 标签（每脚 1 个） |
| 电源 | 只用标签 | 只用标签 | 只用标签 ✅ |
| 网络总线 | 少 | 有竖直汇流束 | 无（下一步补） |

结论：**规则已对齐，差在排布密度**。我们每颗器件的水平间距约 700 mil、行距 420 mil，参考板大约是 250–350 / 200–260。
下一步：把块间距按 0.6 收缩并加自动回退（冲突则只回退该块 20 mil），另给电源网络加一条竖直汇流束。

## 十二、团块放大尝试（失败记录）

用 `SCH_SPREAD=1.8` 调 `tools/experimental/sch_v17_apply.py`：按 x 方向最大两处间隙切成 3 个功能团，团内相对坐标保留、团间空隙放大到 140×1.8 mil，然后按新坐标重生 52 根短桩。

结果：构建报 `P1: wire THRS touches U3.3 at 302,540` —— 说明「按 x 聚集」切出来的团并不等于真实功能块（U3 与 R6/C5 被分到不同团，树桩线落到 555 的引脚上）。

处理：`design.json` 已从 `%TEMP%/sch-v17/A.bak.json` 还原；脚本改动保留（`spread_clusters()` 可用），下轮改为「团内不动、只调团间锚点 + 冲突逐件回退」。

## 十三、v19 标签两列交错：能 build，但 16P 与 U2 左侧仍压字（2026-12-10，第 73 轮）

对着「同侧相邻引脚标签必压字」这条，试了三版排布：

1. **两列交错（保留）**：`sch_v17_apply.py` 里把扇出改成 `col = i % 2; step = STUB + col*COL_GAP + (i//2)*STAIR`，
   COL_GAP 先取 140（J1 上限 150→360）。A 板构建通过：`pins=52 wires=58 labels=52 flags=0`，
   `netcheck OK（52 pins）`，只剩 1 条 layout lint（`--allow-lint` 可过）。
   出图看：中低密度器件（U2 右侧、U3 周边）标签已分开；**J1 的 16 个脚与 U2 左侧 4 脚仍压字**——
   16P 连接器同侧 16 个脚在 100 mil 间距下，两列 140 mil 错位不足以塞下 ~80 mil 宽的网名。
2. **整块右移（失败）**：`sch_blocks_apply.py` 的 ANCHOR3 改成 in(200,300)/tim(820,300)/out(820,740)，
   COL_GAP=220、J1 上限 520。构建直接报 `Error: P1: wire GND touches U2.8 at 680,410 — supply or correct the AI layout`。
   原因：块间距变大后，J1 的长桩/干线落进了移动后器件的新位置，builder 的 lint 不接受。
3. **只移输入块 +130（失败）**：报 `Error: P1: GND contacts OUT at 790,440 — supply or correct the AI layout`。

结论（写给下一版）：

- 标签交错的**方向是对的**，但**不能靠移动块或无限拉长桩**解决；桩越长越容易穿过别的器件，lint 会直接拒。
- 16P 连接器需要换画法：同一网名合并成 1 个标签 + 短竖干（参考板就是这么做的，401 标签/850 线 ≈ 2:1），
  或者把 16 脚拆成两组「左 8 / 右 8」再各自挂标签；靠栈层（stagger）在本尺寸下压不下去。
- 试验产物：`tools/experimental/sch_v17_apply.py` 的两列交错参数保留（默认 COL_GAP=140）；
  A 的试改已 `git stash`（"round73-sch-label-experiments"），仓库交付版本未被改动。


## 十四、16P 连接器换画法：旋转 90° + 四向扇出（v4，2026-12-10，第 74 轮）

十三节留下的两条路里，选「换画法」而不是「拉长桩」：

1. **把连接器旋转 90°**：`design.json` 的 `sch.place.J1 = [x, y, 90]`，16 个脚从左右两列变成上下两排，
   每排 8 脚沿 x 展开约 700 mil，标签有横向空间，不再和 R1/C1/R2 那一竖列抢位置。
2. **扇出按最近边分四向**：`sch_v17_apply.py` 新增 `fanout_connector_v4(ref, pins, place, pitch=45, pad=60)`，
   分类 `side = min((|dx|,'L'),(|dx|,'R'),(|dy|,'T'),(|dy|,'B'))`；L/R 走竖直干线、T/B 走水平干线，
   同网引脚先并到干线，标签只挂在干线端点向外一格（pad），不再每脚一个长桩。
3. **调用开关**：`CONN_V4=1` 走 v4，`CONN_V3=1` 走 v3（`CONN_ROW`/`CONN_PAD` 可调），默认走 v2 连接器扇出。

实测（A 板）：`pins=52 wires=58 labels=52 flags=0`、`netcheck OK（52 pins）`、lint 仅 1 条
（`label "OUT" sits on R6`，03 输出块内部，与连接器无关）；出图里 J1 的 CC1/CC2/GND/VBUS 已分行排开，
U2 左侧不再被 16P 的桩穿过。12 板批量脚本：`tools/experimental/apply_v4_all.sh`（逐板备份→置 J1 旋转→
应用→build `--allow-lint`→截 `cases/<id>/out/sch.png`）。

遗留：`label OUT sits on R6` 这类「标签压在器件体上」的 lint 仍需手工挪 R6/C5 一带；NETOBJECTONGRID
警告（网络对象不在 100 mil 栅格）是坐标取整引起，不影响 netcheck。

## 十五、原理图标签：第 73–76 轮试过什么、为什么还是回到基线（2026-12-10）

结论先说：**在现有 builder 的坐标系里微调位置/扇出，换不来"不压字"**。四类尝试全部失败或被回退：

| 尝试 | 做法 | 结果 |
|---|---|---|
| 两列交错 | `step = STUB + col*COL_GAP + (i//2)*STAIR` | A 能 build（52 引脚 / 58 线），16P 仍压字 |
| 连接器行距 v3 | `fanout_connector_v3(row_pitch=80, pad=140)` | 标签被推到画布边缘，长横线横穿 R1 → `P1: wire GND touches R1.1` |
| 整块平移 | 输入块右移 130~500 mil | `P1: wire GND touches U2.8 at 680,410`、`P1: GND contacts OUT at 790,440` |
| 旋转连接器 v4 | `J1=[x,y,90]` + 四侧扇出 | A 可出图，但 12 板批量里 E/L/M/N/P/Q 全报 `schematic connectivity`、`dangling endpoint`；J1 转 90° 后与 R1 撞 |

证据：`tools/experimental/apply_v4_*.sh`、`apply_v18_all.sh`、`apply_sch_one.sh` 与 `/c/Users/ASUS/AppData/Local/Temp/schall2.log`（A/B/D/E 均先失败、再用 `J1 y=230` 回退才净表一致）。

**下一版要换的是"画法"而不是"坐标"**（按参考板 850 线 / 401 标签 ≈ 2:1）：

1. 连接器不再逐脚出线：同网引脚在符号旁合并成 1 个标签 + 1 根短竖干（16 脚 8 网 → 8 个标签）；
2. 其余器件保留"每脚一标签"，标签统一贴脚、不画长横线；
3. 块框按"输入/定时/输出"三团，块内间距 ≥ 200 mil，跨块只走 NET 名不画线；
4. 若 builder 增加"模块端口（hierarchical port）"或"1 网 1 标签"语法，再谈把 12 板统一重排。

在此之前，仓库里的 12 板原理图维持 HEAD 基线（0 error），不为"好看"引入 lint error。

## 十七、用户真板版式（从 `online-projects-backup` 预览图读出的硬规范，2026-12-10）

来源：`D:/文档/LCEDA-Pro/online-projects-backup/60W反激电源_copy/*.zip` 内 `IMAGE/*.webp`（1920×1360，项目自带导出图），已存 `docs/reference/user-60w-schematic.png`。

- **分区**：每块功能用**红色大标题**（主功率回路 / 保护电路 / EMC电路(可选)），配**红色虚线框**把相关器件圈住；可选电路在标题里直接写“(可选)”。
- **标题栏**：右下角固定图签（原理图/Schematic1、板子/Board1、创建/更新日期、版本、页 1 共 1、嘉立创EDA logo）；绘制/审阅留空。
- **流向**：主功率严格左→右（AC 输入→EMC→整流→主开关/变压器→次级整流→LC→输出），反馈/保护画在下方或返回左侧，不交叉主回路。
- **器件**：全部用带本体的库符号（变压器、光耦、二极管、MOS 都有图形本体），不出现“只有引脚/焊盘没有本体”的情况。
- **网络**：靠短 wire + 器件自带引脚名表达连接，只有跨区才用 net label；电源符号集中在各块就近位置。
- **绘图**：细红线画框、绿色 wire、蓝色元件/网名；线宽统一，无 45° 斜拉长线。
- **PCB 侧**：器件本体丝印必须完整（外框/极性/1 脚标记），铺铜 `SOLID` + `fineness 8`，规则 6 mil，过孔 24/12 mil `SUTURE`。

## 十八、落地进度（2026-12-10）
- 图签已开：设计里 `frame.titleBlock=true` 后，A4 图纸右下角自动出「原理图/板子/日期/版本/页」图签（见 docs/images/case-A-sch-titleblock.png）。
- 分区框染色：eprj3 的 RECT 需要 `strokeColor` 为 **ARGB 整数**（0xFFxxxxxx），`strokeStyle='DASHED'`；TEXT 用 `fillColor`。已在 skill 的 schRectLine/schTextLine 加可选字段，样式待下一轮用正确 ARGB 复验。

## 十八、红虚线分区框 + 图签（已落地）
用户板（60W 反激）的版式已复刻到生成器，实测有效的写法：
- 分区框：`E.schRectLine({x1,y1,x2,y2, strokeColor:'#CC0000', strokeStyle:'SHORT_DASH', strokeWidth:1, fillStyle:'NONE'})`。
  颜色必须是 **`'#RRGGBB'` 字符串**；传 ARGB 整数（如 `4291624960`）客户端会整条丢弃，框直接消失。
- 区块标题：`E.schTextLine({x, y, value, fontSize:20, color:'#CC0000'})`（`color` 为字符串；`fillColor` 是填充，不是字色）。
- 图签：设计 JSON 里 `frame.titleBlock=true`，A4 右下角自动出「原理图/板子/创建日期/更新日期/版本/页数/嘉立创EDA」。
- 全批工具：`bash tools/restyle_sch_all.sh [板号...]`（build → route×3 → repour → export → sch/pcb 截图）。
- 校验截图：`docs/images/case-A-sch-titleblock.png`（红虚线框 + 红色 20px 标题 + 图签）。
