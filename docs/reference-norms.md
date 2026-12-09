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
