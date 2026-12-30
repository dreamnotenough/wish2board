> 历史记录。文中的自检次数、工程数量和版本均对应当时的提交。当前说明见[项目首页](../README.md)和[复现记录](reproducibility.md)。

# 原理图风格对标：学那份 `SCH_Schematic1_2026-12-12` 的排版

> 参照物：同赛道另一份 DeepSeek 出图（ESP32-P4X 六页板，A3，`图页 01_电源树`）。
> 参照物源 PDF：`SCH_Schematic1_2026-12-12.pdf`；同时对照 Espressif 官方 `SCH_ESP32-P4X_FUNCTION_EV_BOARD_V1.8`

## 1. 那份图好在哪（逐条可验）

| # | 做法 | 证据（PDF 页 1） |
|---|---|---|
| 1 | **每个功能块一个虚线框 + 洋红粗标题 + 灰色一行说明** | 7 个块：`VDD_HP 核心 1.2V 降压`、`Type-C1 USB 入口与 ESD`、`3.3V 主同步降压 2A`、`保险丝防倒灌与 5V 储能`、`1.8V MIPI 低噪 LDO`、`VDD_HP 输入输出退耦`、`电源指示` |
| 2 | **电源符号就近落地**：VDD 向上箭头、GND 向下三角，直接挂在电容/IC 脚上 | C1–C14 每个电容上端一颗 `VBUS_5V/VDD_3V3/VDD_HP/VDD_1V8`、下端一颗 GND |
| 3 | **连接器仍用网络名**（10 mil 间距不塞符号） | CN1 的 12 个脚：`GND A1B12 / VBUS A4B9 / CC1 A5 …` 全是标签 |
| 4 | **网络名带电源树前缀**：`TYPEC1_VBUS → VBUS_5V → VDD_3V3 / VDD_HP / VDD_1V8`，还有 `VDD_HP_SENSE` 反馈 | 全页命名一致，看名字就知道在哪一级 |
| 5 | **跨块信号用端口（port）**，不是拉长线 | `EN_DCDC`、`USB_DP/USB_DM` 是五边形端口 |
| 6 | **页脚一张「PCB布局与走线红线」文本块**：编号规则 + `[重点]` 标签 | 右栏白底框，5 条（Buck 最小 di/dt 环、四层叠层纪律、去耦贴脚…） |

其他：图页命名 `01_电源树`（下划线编号）、标题栏 `页 1 共 6`、器件值/位号成对显示、电容一律竖放。

## 2. 我们现在的差距

| 项 | 参照物 | 我们（K / L / M） |
|---|---|---|
| 块框与标题 | 有，标题洋红加粗 + 灰说明 | 有（红标题 + 灰说明），块标题编号 `01/02/03`，风格已接近 |
| 电源符号 | 每个电源脚一颗 | **没有**，全部是蓝色 NET 标签 |
| 连接器 | 标签 | 标签（一致） |
| 网络命名 | 电源树前缀 | 只有 `VBUS/VBAT/GND/LED_A/THRS…`，没有 `VBUS_5V` 这类分级名 |
| 跨块端口 | 五边形 port | 无（同页直接连线） |
| 页脚红线清单 | 有 | 无（规则写在 `docs/KNOWN_ISSUES.md` 与报告里） |
| 图页名 | `01_电源树` | `P1` |

## 3. 已试过、为什么没直接上（实测记录）

1. **把「电源标签」整体换成 flag**（`tools/sch_power_flags.py`，K 上 31 条转成 flag）：
   构建能过（需客户端在跑，旗标走系统库符号），但渲染出来 **VBUS 文本压在相邻走线上**，
   因为我们的电源网络是「一条长干线 + 多个抽头」，旗标落在干线端头，加上 10 mil 器件间距必然叠字。
2. **按引脚重铺电源短线**（`tools/sch_power_symbols.py`，25 个电源脚各 40 mil 短线 + flag）：
   `pins.js` 报的坐标与构建器认定的 hotspot 在**旋转过的脚上有最多 20 mil 偏差**（`J1.1 at 165,355` vs 实际 `165,375`），
   直接按它铺线会报 `no wire ends there`。要做得先按 `build.js` 的 `--geometry` 取精确 tip。

两个脚本都留在 `tools/` 里（`--apply` 才写盘），下次改布局可以直接接上。

## 4. 下一步（真正能到那份图水平的做法）

**不是加旗标，而是重排块内几何**：块内器件压成「电容竖排在 IC 电源脚下方、电阻横排在信号侧」的紧凑阵型，
每个电源脚 20–30 mil 出线后立刻落符号；块与块之间靠 port/标签，不靠长干线。这样：

- 电源符号天然不叠字（每颗都有自己的小空间）；
- 块框可收窄 30–40%，A3 上能读出「电源树」的层次；
- 与参照物第 1/2/5 条一致。

落地顺序（建议）：
1. `tools/sch_compact.py`：按 block 内 parts 生成紧凑坐标（电容竖、电阻横、IC 居中，间距 60–80 mil），写回 `sch.place`；
2. 电源脚：`pins.js --json` + `--geometry` 取精确 tip → 20 mil 短线 → flag（GND 向下、VDD 向上）；
3. 信号脚：短线 + NET 标签，标签朝块外侧；
4. 逐块目检 + `netcheck` + `lint`，先拿 K 做试点，再推 L/M。

## 5. 我们比那份图强的地方（保持）

- 每块板都有 **PCB / Gerber / BOM / CPL / 客户端 DRC** 闭环与逐条证据，图里只有原理图；
- 原理图由**生成器**产出（可复现），不是一次性手绘；
- 100% 离线自检（38 规则 / 49 项）+ CI。

## 8. 做不到 / 别浪费时间

- **标题栏「板子」字段改不动**：`modifySchematicPageTitleBlock` 写 `"@Board Name"` 返回 `ok:true` 但不生效（只读，跟随 schematic 的 `parentBoardName`）。
  真实的板名请靠图纸中央大标题（`design.json` 的 `name`）和页脚注释块表达。
- **`pcb_PrimitiveString.create()` 只吃 7 个位置参数**（layer, x, y, text, fontFamily, fontSize, lineWidth），
  再往后传会报 `Cannot read properties of undefined (reading 'primitiveId')`。
- **脚距 10 mil 的连接器（16 pin USB-C）不能整侧扇出**：扇出的竖线段必然与相邻脚相交，报 `wire VBUS touches GND`；
  要重排就得改成“长短交替的梳状走线”或让该块保持原图。
