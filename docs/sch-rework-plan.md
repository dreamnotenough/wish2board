# 原理图重排：现状、失败路径与下一版方案

更新时间：2026-12-09

## 一、问题定位（可复现）

`cases/A/design.json` 的 `sch` 段是 `place`（18 件坐标）+ `wires`（53 条）+ `flags`（29 个）。
「标签乱」集中在两处（单位 mil，坐标为原理图坐标）：

| 位置 | 现状 |
|---|---|
| J1（USB-C 取电） | 6 个 stub 的 flag 挤在 `(30,220)`、`(45,230)`、`(215,230)`、`(230,220)` 一带，间距 10–15 mil，标签互相压 |
| J2（电池座） | 3 个 flag 落在 `(620,225)`、`(620,235)`、`(700,230)`，还有一条 VBAT 是 U2.5 ↔ J2.2 的**点对点连线**（不是 stub） |

根因两条：
1. **符号引脚间距 30 mil**（`recipe/usb-c-power.json` 的 `pitch:30`），6 个引脚的名称（`A1B12`、`B1A12`…）在 30 mil 内必然互相压；
2. **flag 位置是手写绝对坐标**，贴着引脚放，没有留出标签自身的高度（~30 mil）。

## 二、试过但没跑通的三版

| 版本 | 做法 | 结果 |
|---|---|---|
| v1 | 全体 flag 沿扇面外推 + 加长引出线 | `sch.wires[0] segment 0 is not orthogonal` |
| v2 | 改正交（4 点折线）+ 去重 | `zero-length segment` → 再修后 `wire RC touches GND at 660,630`（折线中途穿过别的 flag） |
| v3 | 只整理 J1/J2，手工设计通道 | 首次 `GND contacts VBUS at 60,220`（同一 x 通道上两条线交叉）；改成分道后 build 通过，`netcheck OK（52 pins）`、`drc 100/100` |
| v4（未做） | 只移动「远端是真 flag」的 stub | v3 的补丁：J2 的 VBAT 是点对点线，移动它会断 U2.5，必须先判定远端是不是 flag |

v3 的效果：`out/sch/Schematic1/P1.esch2` 侧标签列已分开（左侧 `(30,170/210/250)`、右侧 `(230,170/210/250)`），
但**符号内部的引脚名仍然互相压**——这一条只能靠加大 `pitch` 解决。

## 三、下一版方案（按收益排序）

1. **加大连接器符号 pitch**：`pitch:30 → 50`，6 个引脚名称立刻分开；代价是所有 wire 端点要重算（当前是绝对坐标）。
2. **写布局生成器**：输入「器件 + 网络表」，输出 `place/wires/flags`，按功能分区（USB → 充电 → 定时 → 驱动 → 电池），
   左侧统一走电源/地 flag 列，右侧走信号 flag 列，间距 ≥ 40 mil；这样 5 个案例都能一次重排。
3. **J2 的 VBAT 改成「U2.5 → flag」+「J2.2 → flag」两条 stub**，避免点对点长线穿过标签区。

## 四、复现

```bash
# 在临时目录做实验，不动仓库里的 cases
cp cases/A/design.json $TEMP/schC/design.json
python $TEMP/schC/tidy.py $TEMP/schC/design.json $TEMP/schC/design.json
node <skill>/scripts/build.js --design $TEMP/schC/design.json --dir $TEMP/schC/out --report $TEMP/schC/build.json
node <skill>/scripts/eda.js screenshot --dir $TEMP/schC/out --out shot --doc sch
```

## 五、v5：写了个布局生成器（已能过构建，但观感太散）

脚本 `tools/sch_layout.py`：用 `build.js --geometry` 拿到每个器件的 `bbox` 与引脚 `at/sheetAt`，
按「USB → 充电 → 555 → 驱动 → 电池」分 5 列、每列按 420 mil 行距摆放，然后**每个引脚朝符号外侧**拉
`pin → 直通通道 → 竖直段 → 标签` 四段折线，标签直接带网络名（同名即连）。

构建结果（案例 A，`pcb.mode=placed-only`）：

```
18 components，124 wire segments，lint 100/100，drc 100/100
netcheck: OK — schematic ↔ PCB netlists match (52 pins)
```

但截图看**太空**：两块芯片缩在左上/中上，其余全是「一电阻 + 两个标签」的长条，
只是把「挤」换成了「散」，不像真实原理图。原因是我给每个引脚都拉标签，没有优先做「同网络引脚直连」。

下一版（v6）要改的三点：
1. **同网络优先直连**：两个引脚在同一列或相邻列、且间距 ≤ 300 mil，就直接折线连；只有跨列/跨区才用标签；
2. **按网络分组摆放**：不是按器件类型排，而是按「充电链路」「定时链路」两个信号流排，减少跨区连线；
3. **电源/地不逐脚拉标签**：同一列共用一条竖直地母线（stub 到母线），减少 50+ 个 GND 标签。

复现：`python tools/sch_layout.py design.json geo.json out_design.json`（`geo.json` 由 `build.js --geometry` 产出）。

## v6 / v7 试错记录（2026-12-09）

- **v6（按列 + 直连 + 电源母线）**：母线放在列左 `colx-300`，不同网络共线 → `wire GND touches VBAT`；改成每网单独 x 后被 `wire RC touches DISCH` 卡住；改成「就近短 stub」后能过构建（52 线 / 52 标签，lint 100、drc 100），但**画面仍散**：每个无源件是一个「器件 + 两个标签」的小岛。
- **v7（功能簇手工坐标 + 全标签模式）**：把 U2/U3/Q1 各自和周边阻容编成簇（`CLUSTERS` 表），簇间放大 1.35×。构建器连续报**共线触碰**：`wire GND touches PROG`、`wire OUT touches RC` —— 同侧引脚水平 stub 共线、不同簇恰好同 y。
  - 试过的规避：候选 `midx` 偏移、stub 长度错开、**车道法**（横出 30 → 纵向走到 lane y → 放标签）。仍在 `OUT / RC` 撞。
  - 结论：**基于 flag 的连通方式在 18 器件、50+ 引脚规模上很难做到零碰撞**。真正像人画的做法是「引脚之间直接画线 + 少量电源符号」，需要重写为 pin-to-pin 曼哈顿布线并处理 T 形节点，属于独立课题（见下）。
- 代码保留：v5 在 `tools/sch_layout.py`（可过构建的基线），v7 实验在 `tools/experimental/sch_layout_v7_wip.py`（未接入交付）。
- 下一步（v8）建议：① 先在符号层把 `usb-c-power` 的 `pitch` 从 30 提到 100，引脚名不压；② 连通改成「同网络引脚直接连线」，只给跨簇的电源/地画电源符号；③ 用 `drc` 的 `OBJECTOUTSIDESHEET` 与 `touches` 作为迭代信号，逐轮跑构建。

## v8 前置结论（2026-12-09 下午）

1. **J1 符号引脚间距是硬约束**：`USB_C_PWR` 由客户端库提供，`design.json` 里给 `symbol.pins`（含 `pitch:60`）**不生效**——`build.js --geometry` 回读仍是 `(-50,-10)/( -50,0)/(-50,10)`，即 10 mil 间距。6 个引脚名必然压在一起，任何扇出都会在 20 mil 内互撞（实测 `wire VBUS contacts GND at 240,1110`）。
   → 要用自绘符号：仓库里已有 `scripts/generate-symbol.js`（支持 `--pitch`），先生成并注册自定义 `USB_C_PWR_60`，再让 `agent/library.py` 引用它。
2. **v7 簇布局自身的坑**：同一簇里多个件若不占不同 `SLOT`，会**重叠在同一坐标**（Q1 与 R7 曾同为 `[2670,1400]`）；漏配的 C3/C6 被丢到 `[400,560]` 角落。已修：簇内第 2 件起按 `(0,-140*i)` 下移，C3/C6 归入 tim_l/tim_r。
3. **错误驱动修补器** `tools/sch_fix_loop.py` 已写好：跑 build、解析 `wire A touches B at x,y`、把该网络自由端点沿线段方向挪 20 mil 重试。它能推进 2–3 轮，但**共线重叠**（两条线同 y 并行）靠挪端点是死循环（延长仍在同一条线上），最后变 `zero-length segment`。结论：修补器只能救「点对点误撞」，救不了「共线设计错误」。
4. 因此 v8 的正解是 **pin-to-pin 曼哈顿布线**（引脚之间直接连线，只对跨簇电源/地画电源符号）+ **自绘宽间距符号**，两者一起做；仅改布局算法不够。

## v10 进展（2026-12-09 下午，未完成）

手工规划布局 + 直接连线（只有 GND/VBUS/VBAT 用电源标签），A 案例 **18 器件 / 33 线 / 14 标签**，
构建器逐步报错、逐个消解：`VBAT touches GND`（C2/J2 同排）→ 改走 y=1660 下方；
`THRS touches U3.OUT`（水平线穿 IC）→ 绕到右侧 x=1650 走 y=1100；
`VBAT touches R5.2`（R5 两脚同排）→ 从上方 y=1400 下发到 R5.1。
当前停在 `DISCH touches R6.2`（R6 两脚同排，DISCH 线经过它的 GND 脚），
同类问题还有 THRS→R6.2 与 DISCH→R6.1 两脚同 x 的冲突。

结论：**两脚器件水平放置、同排两脚分属不同网络时，任何「横穿器件」的线都会撞到另一个脚**。
正解是把 R5/R6/C1/C2/C4/C5/C6 统一**旋转 90°（竖直放置）**，让两脚上下分布，横线从中间穿过
不会碰脚。这需要先跑一次带 rotation 的 `build --geometry` 再生成走线——下一轮继续。

对比图：`docs/archive/sch-evolution/sch-compare.png`（左 v5 标签远近不一，右 v6c 标签对齐 128 mil、列距 260/500）。

## v12/v13 转折点：预设符号 + 实例旋转 90°

- `parts.js` 的 `parseSymbolEntry` 有一条硬规则：**`pin.length === 0` 会把该脚的 x/y 归零**（当成电源旗标处理）。所以自绘 raw 符号里想用「零长度粗桩」造竖直器件，引脚会全部塌到原点——v12 的引脚重叠就是这么来的。
- raw 模式（`spec.raw:true`）能原样带 graphics 与引脚几何（bbox 由 graphics 算出，RECT 10×80 实测 bbox 正确），但 `build --geometry` 输出的是**符号局部坐标**，不含实例旋转。
- 结论：竖直两脚器件不要自绘，直接用预设 `RES`/`CAP`，在 `sch.place` 里写 `[x, y, 90]`。局部引脚在 `(±20, 0)`，旋转到实例上就是 `(0, ∓20)`；生成器按 `(20,0)→(0,20)` 自己换算线端即可。
- 已试的探针：`build --geometry` 对单件 R1(rot 90) 只回读局部 `(±20,0)`，需要下一轮用 `eda.dmt_Sch_PrimitiveComponent` 读实际实例脚位来确认旋转方向（`--geometry` 参数名/落盘位置也要先确认，`--geometry rot/geo.json` 没有产出文件）。

## 下一步（v13）

1. 把 R1/R2/R3/R5/R6/R7/R8、C1–C6 全部改成 `rotation:90`（竖直）；
2. 每颗器件的上脚接信号/电源、下脚接 GND 旗标，器件之间只连同网络的短竖线，横线从两脚之间的空隙穿过；
3. 生成后跑 `build` 自检（构建器会把「线与线交叉」也算触碰，等于自带碰撞检测），再截图与 v5/v6c 并排比较。

## v13（本轮）：几何驱动的桩 + 自动翻转收敛器

- 关键事实修正：**预设 `RES`/`CAP` 本来就是竖直的**（局部引脚 `(0,±60)`，来自 `geo12.json` 实测），不需要自绘或旋转 90°。v10 当年的冲突是「横线恰好扫过另一个脚」，不是符号方向。
- `tools/experimental/sch_layout_v13.py`：读 18 颗件的真实引脚几何 → 每脚生成一根 60 mil 桩 + 同网旗标（旗标 kind 只允许 `up`/`down`）→ 跑 `build.js` → 解析 `wire X touches Y at x,y` → 把撞点所在脚的桩方向 h/v 翻转重试，最多 8 轮。
- 当前进度：37 根桩全部生成，收敛器连过几轮后停在 `P1: VBUS contacts GND at 620,900`（C1 的 GND 脚位置）。下一步需要按「每颗件独占一个扇出方向」分配桩（左/右/上/下），而不是逐脚翻转——翻转只能救局部，救不了相邻两脚同侧。

## v17 批量应用（2026-12-09，进行中）

工具：`tools/experimental/sch_v17_apply.py <case...>`（两遍法取坐标 → 同侧同网并干线 → 清空电源符号；改前备份到 `%TEMP%/sch-v17/<case>.bak.json`）。

| 案例 | 结果 | 卡在哪 |
|---|---|---|
| A | ✅ 已交付（53 线 / 51 标签 / 0 符号，netcheck OK） | — |
| B | ⚠️ 已回滚到交付版 | 应用后 netcheck 报 3 处不一致：`U2.6/U2.7` 在 PCB 上是无网络焊盘（TP4056 的 NC），生成器仍给它们画了标签；另有 TP1 这只测试点的引脚处理差异 |
| K | ❌ pass1 没取到引脚 | K 的构建报错文本与 A/B 不同（未逐条列出 `pin REF.PIN (net) at x,y`），harvest 返回 0 条 |

下一步（下一轮）：
1. 生成器识别 `parts[].pins` 里标 `NC` / 空网络的引脚，直接跳过（不画桩、不挂标签），修 B 的 3 处不一致；
2. K 的 harvest 加兜底：解析不到时按 `--geometry` 或从 `agent/library.py` 的 pin 表 + place 计算绝对坐标；
3. B/K 通过后，D/E 用同一流程跑一遍（D/E 有内层，铺铜参数要带 planes）。
