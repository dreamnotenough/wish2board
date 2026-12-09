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
