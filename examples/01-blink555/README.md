# 01 · 555 呼吸灯板（官方练习提示词实跑）

这是官方练习提示词的真实执行结果，不是示意图：

> 请先安装并使用嘉立创EDA CLI Skill，做一块锂电池供电的 555 呼吸灯板，要能 Type-C 充电。

整条链路都是脚本跑出来的：**契约 → 原理图 → PCB 放置 → 客户端自动布线 → 间距修复 → 制造文件**，没有手画一帧。板子本身的电路价值不高，价值在于证明「一句话到可打样文件」这条路在真机上成立，并且结果可复现、可检查。

## 结果

| 项目 | 结果 | 证据 |
| --- | --- | --- |
| 工程 | `.eprj3` 可被客户端再次打开并继续编辑 | `project/blink555.eprj3` |
| 网表一致 | `netcheck: OK — schematic ↔ PCB netlists match (52 pins)` | `build.log` |
| 原理图 DRC（客户端） | 0 fatal / 0 error / 0 warn | `build.log` |
| PCB DRC（客户端，JLC 能力） | `passed: true`，规则集 `JLCPCB Capability(Two Layers Board)` | `drc_client.js` |
| PCB DRC（本地自定 6 mil） | **0 error**，2 warning（无铺铜、2 个 NC 焊盘） | `build.log` |
| 铜 | 154 段走线 / 13 个过孔，全部落在板框内 | `design.json` |
| 制造文件 | Gerber 14 文件 / 23,019 字节；BOM 7,228 字节 | `manufacture/` |
| 板框 | 2150×1250 mil，2 层 | `design.json` |

## 电路

USB-C 取电 → TP4056 线性充电（5.1 kΩ CC 下拉、2 kΩ PROG 设 500 mA、EP 焊盘）→ VBAT 给 NE555 无稳态电路 → 输出经 RC 积分（47 kΩ + 10 µF，τ≈0.47 s）驱动 2N7002，做 LED 的明暗呼吸。

- 定时：R5=R6=100 kΩ，C5=4.7 µF → f ≈ 1.02 Hz
- 负载：R8 220 Ω + LED，Q1 低边开关
- 去耦：VBUS / VBAT 各 10 µF，CTRL 0.1 µF，THRS 4.7 µF
- 18 个器件，其中 TP4056 的 CHRG/STDBY 标 NC（本板不做充电指示两个灯）

## DRC 是怎么清干净的

客户端自动布线一次就给联通（13/13 网络），但按本地 6 mil 口径复核还剩 **7 处偏挤**。这 7 处逐条改掉，没有放宽规则：

| # | 问题 | 处置 | 结果 |
| --- | --- | --- | --- |
| 1 | GND 与 THRS 平行走线 4.6 mil（2 处） | THRS 两条走线下移 6 mil | 10.6 mil |
| 2 | CC1 与 VBUS 主干 4.4 mil（3 处） | VBUS 主干拆 4 段下绕 8 mil | 12.2 mil |
| 3 | NE555 第 2 脚焊盘与 GND 过孔 2.1 mil | 过孔与两端走线下移 6 mil | 8.1 mil |

复现脚本是 `fix_spacing.py`：它把客户端自动布线的铜（`copper_autoroute.json`）落成显式 `pcb.tracks` / `pcb.vias`，再施加这三处改动。这样铜就在 `design.json` 里，改一段、跑一次本地 DRC 就能验证，不必每次都请客户端重布。

## 怎么跑

```bash
# 0. 依赖：嘉立创EDA专业版 4.1.94+ 与 easyeda-eprj3 skill，客户端在线或半离线
export LCEDA_PRO_CLI="D:/lceda-pro/lceda-pro.exe"

# 1. 生成契约、原理图与放置（PCB 只有摆放，无铜）
python gen.py                         # 产出 design.json（placed-only）

# 2. 构建工程并过本地门禁
node <skill>/scripts/build.js --design design.json --dir out --force
node <skill>/scripts/drc.js   --dir out --clearance 6

# 3. 客户端布线（可选，本仓库已把结果存成 copper_autoroute.json）
node <skill>/scripts/eda.js route --dir out
python fix_spacing.py design.json copper_autoroute.json design.json   # 落铜 + 修间距
node <skill>/scripts/build.js --design design.json --dir out --force

# 4. 复核 + 出制造文件 + 截图
node <skill>/scripts/drc.js --dir out --clearance 6
node <skill>/scripts/eda.js run --dir out --file drc_client.js --pcb
node <skill>/scripts/eda.js run --dir out --file export555.js --pcb
node <skill>/scripts/eda.js screenshot --dir out --out shots --doc pcb
```

## 已知问题（如实记录）

1. **没有铺铜**。本工具链能放铺铜区域并让客户端填充，但填充块会压到走线（电气上等于短路），而重建铜皮只能靠 GUI，所以最终版不带 GND 铺铜。要打样请先在客户端里画铺铜并重建。
2. **两个 NC 焊盘**（U2.6/U2.7）在 DRC 里是 warning，不是 error。
3. **J2 电池座是 2.54 mm 排针占位**，实物若用 JST-PH 需换封装。
4. **自动布线是 45° 折线风格**，可读性一般；量产版应手工重布电源回路。

## 踩坑记录

- `pcb.mode` 只有 `placed-only` / `routed` 两档；`routed` 必然要求全部联网并检查铺铜。
- 编辑 `gen.py` 后**必须重新运行它**生成 `design.json`，否则 build 读的是旧文件。
- 客户端自动布线的参数（clearance/width）不保证本地口径：一次 `clearance=12` 的重布反而产出 240 个 error，还把铜甩到板框外。
- 铜层图元（`pcb_PrimitiveLine/Via`）没法用 API 枚举，`getAll()` 会抛 `Cannot read properties of null`；要改铜只能解析 `.epcb2` 或走显式 tracks。
- `eda.js screenshot` 出的图可以直接看，是验收布局最快的方式。
