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
