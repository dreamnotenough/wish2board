# J1 换成真 16P USB-C（进行中）

## 一、用的哪个器件

| 项 | 值 |
|---|---|
| 立创编号 | **C165948** |
| 型号 | 韩国韩荣 `TYPE-C-31-M-12` |
| 封装 | `USB-C_SMD-TYPE-C-31-M-12_1`（卧贴，16 触点，5A） |
| 库名 | `TYPE-C-31-M-12`（客户端系统库，`libraryUuid 0819f05c…`） |

比原来强在哪：原来用的是 `USB_C_PWR` 自绘符号 + 6 pad 子集，只有 VBUS/GND/CC1/CC2；
现在是库里的**官方符号 + 官方封装**，16 个 pin 一个不少。

## 二、引脚与网络（`cases/K/design.json`）

| 库 pin | 名称 | 网络 |
|---|---|---|
| A1B12 / B1A12 | GND | GND |
| A4B9 / B4A9 | VBUS | VBUS |
| A5 / B5 | CC1 / CC2 | CC1 / CC2（各一只 5.1k 下拉到地） |
| A6 / B6 | DP1 / DP2 | **DP** → 测试点 TP2 |
| A7 / B7 | DN1 / DN2 | **DM** → 测试点 TP3 |
| A8 / B8 | SBU1 / SBU2 | SBU1 / SBU2（本板不用，标 NC） |
| 1 / 2 / 3 / 4 | EH（屏蔽脚） | GND |

## 三、卡在哪

`build.js` 的原理图校验是**逐引脚点对点**的：每个 pin 必须有一条 `sch.wires` 正好落在它算出来的坐标上。
J1 从 6 pin 变 16 pin、而且坐标改成库符号的（`-35,55 … -35,-55`，右侧 4 个屏蔽脚在 `35,-25…`），
**旧 wire 全部错位**，构建会报：

```
Error: P1: wire VBUS touches J1.A5 at 80,220 — supply or correct the AI layout (docs/ai-layout.md)
```

要落地得做两件事（下一轮）：
1. 按库符号坐标重算 J1 的 16 个 pin 落点，删掉所有经过 J1 的旧 wire；
2. 给 16 个 pin 重新布 wire：VBUS×2、GND×2 并到电源 flag，CC1/CC2 各接 5.1k，DP/DM 各接 TP2/TP3，SBU1/SBU2 各接一个 NC flag，屏蔽 4 脚并 GND。

## 四、已经做完的部分

- `cases/K/design.json`：J1 已换成库器件，16 pin 全部显式给了网络；TP2/TP3 两个测试点已加、坐标已给。
- 料号表 `datasheets/lcsc-map.json` 里 J1 同步为 C165948（`tools/lcsc_check.py` 通过）。
- 其余 17 个位号的料号/封装已在上一轮核对完（`docs/components.md`）。

## 五、2026-12-08 22:30 实况（WIP，未算完成）

已跑通的部分：

| 项 | 结果 |
|---|---|
| 原理图 | J1 用库器件 `TYPE-C-31-M-12`，16 pin 全接线（DP/DM 各 2 脚并到 DP/DM 网络，CC1/CC2 各接 5.1k，SBU1/SBU2 留 NC flag，屏蔽 4 脚先标 NC） |
| 网表 | `netcheck: OK — schematic ↔ PCB netlists match (58 pins)`（原 52 pin） |
| 布线 | 157 条走线 / 7 个过孔 / 270 块铺铜 |
| 导出 | Gerber 47.5 KB（原 33 KB，多了 USB-C 的 16 个焊盘与开孔） |
| 本地 DRC | **2 error / 6 warning**（`CC1/CC2` 与 J1 邻近 GND 焊盘 3.8 mil；`U3.4 VBAT` 与 OUT 过孔 1.6 mil） |

还没达标的两处（下一轮）：

1. **J1 摆放**：16P 卧贴座比原来 6 pad 大一圈，按 `[130,230]` 摆在板左缘会压出板框（截图里能看到本体溢出）；
   要把它右移 + 旋转 90°，并让开口朝板外；
2. **屏蔽脚**：现在标了 NC。真板应接 GND，但库封装的屏蔽孔是 59 mil 大孔（`D010` 负环宽），
   直接连会在细间距区挤走线——先铺铜连地、再补 4 个 GND 过孔，是更稳的做法；
3. 丝印 `555 BLINKER` 被裁成 `555`：J1 移动后需要把标题右移。

`cases/K/` 保留全部产物（工程、Gerber、截图、DRC 原始输出），状态=**WIP**，不进「已验证」统计。
