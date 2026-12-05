# 案例 A · 555 呼吸灯板（官方练习提示词实跑）

官方练习提示词原文：

> 请先安装并使用嘉立创EDA CLI Skill，做一块锂电池供电的 555 呼吸灯板，要能 Type-C 充电。

这一份是用 `easyeda-eprj3` skill + 嘉立创EDA专业版 CLI 真实跑出来的工程记录，不是示意稿。所有数字都来自本目录的 `build.log` 与客户端返回值。

## 电路是什么

| 模块 | 器件 | 说明 |
| --- | --- | --- |
| 取电 | J1 USB-C（`USB_C_PWR`）、C1 10µF | VBUS 引入并去耦 |
| CC 识别 | R1/R2 5.1k | 下拉到 GND，让充电头输出 5V |
| 充电 | U2 TP4056、R3 2k、C2 10µF | PROG 定 500mA 档，BAT 接电池；CHRG/STDBY 悬空标 NC |
| 电池 | J2 2P 端子 | 外部接 18650 或锂聚 |
| 定时 | U3 NE555、R5/R6 100k、C5 4.7µF | 占空比 ≈50%，f ≈ 1.02 Hz |
| 平滑 | R7 47k、C6 10µF | τ ≈ 0.47s，把方波变成明暗渐变 |
| 驱动 | Q1 2N7002、R8 220Ω、D3 LED | 低电平点亮，栅极由 RC 电压控制 |

共 18 个器件、52 个焊盘、13 个网络；板框 1900 × 1150 mil，2 层。

## 结果

| 项 | 结果 | 出处 |
| --- | --- | --- |
| 客户端连通 | `connected:true / versionMatch:true`，V4.1.126，半离线模式 | `lceda-pro doctor` |
| 工程生成 | `18 parts / 52 焊盘 / 28 flags`，写出 `project/blink555.eprj3` | `scripts/build.js` |
| 网表一致性 | `netcheck: OK — schematic ↔ PCB netlists match (52 pins)` | `build.log` |
| 客户端原理图 DRC | `0 fatal / 0 error / 0 warn` | `build.log` |
| 布线 | 客户端自动布线 **13/13 网络成功，33.5s** | `scripts/eda.js route` |
| 制造文件 | Gerber 14 个文件（GTL/GBL/GTO/GBO/GTS/GBS/GTP/GKO/GDD/2×DRL/FlyingProbe…），22,909 字节 | `manufacture/blink555_gerber.zip` |
| BOM | `blink555_bom.xlsx`，7,225 字节 | `manufacture/` |

截图：`screenshots/schematic-p1.png`（原理图）、`screenshots/pcb-top.png`（PCB 已布线）。

## 已知问题（没修完，如实记）

1. **自动布线后的间距偏挤。** 客户端布线器按它自己的规则走线，本 skill 的本地预检按 10 mil 复核时报 57 处 6–9.9 mil 的偏挤；放宽到 6 mil 仍有 4 处（最紧 4 mil）。要投产必须重布或加大板框。
2. **原理图 lint 52/100。** 24 条 `L010: wire endpoint touches nothing`，来自"每引脚短桩 + 网络标签"的画法（网表正确，只是桩端悬空）。改成整条真实走线可以消掉，但连线会变得非常密集。
3. **GND 铺铜只建了边框，没有填充。** `eda.js pour` 返回 `filled:false`，客户端需要手动 rebuild 铜区。
4. **原理图局部文字重叠**：J1 USB-C 的 6 个引脚名靠得太近，标签压字；U2 的 EP 与 VBAT 同理。纯观感问题。
5. **放置是手工坐标。** `design.json` 里的 `pcb.place` 是 AI 排的，不是自动布局；器件旋转与封装库一致但没做热与机械校核。

## 复现

```bash
# 0) 前置：嘉立创EDA专业版 ≥4.1.94，客户端切「半离线」，关掉别的 Agent 会话
export LCEDA_PRO_CLI="D:/lceda-pro/lceda-pro.exe"

# 1) 生成工程（本目录的 design.json 是唯一事实来源）
node ~/.claude/skills/easyeda-eprj3/scripts/build.js \
  --design design.json --dir out --report build.json --force

# 2) 客户端自动布线（铜皮不进 design.json，重新 build 会丢）
node ~/.claude/skills/easyeda-eprj3/scripts/eda.js route --dir out

# 3) 复核
node ~/.claude/skills/easyeda-eprj3/scripts/drc.js --dir out --clearance 10

# 4) 导出制造文件 + 截图
node ~/.claude/skills/easyeda-eprj3/scripts/eda.js run --dir out --file <export.js> --pcb
node ~/.claude/skills/easyeda-eprj3/scripts/eda.js screenshot --dir out --out shots --doc sch
node ~/.claude/skills/easyeda-eprj3/scripts/eda.js screenshot --dir out --out shots --doc pcb
```

`gen.py` 是根据 `design.json` 里的几何重算桩长与坐标的生成器；只改电气连接时直接改 `design.json` 即可。

## 这次踩到的坑（给后面的案例复用）

- `build.js` 解析系统库器件必须有 `LCEDA_PRO_CLI`，否则报 `resolving system-library device(s) needs the LCEDA/EasyEDA Pro CLI (V4.1.94+)`。
- PowerShell / 管道里读这个程序的输出会因为 `↔` 触发 GBK 编码错误，统一用脚本写文件再读。
- `open` 必须指向 `.eprj3` 文件本身，给目录会 `INVALID_ARGS`。
- `invoke` 的 `--code-file` 是 **async 函数体**；`run` 预置了 `pcbsOf` 等辅助变量，脚本里别再声明同名 `pcbs`，否则 `SYNTAX_ERROR: Identifier 'pcbs' has already been declared`。
- 未连接引脚写 `pins: {"6":"NC"}`，客户端会自动加 NC 标记并豁免 ERC/DRC。
