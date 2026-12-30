# 定时板案例复现

先试 A、B、C。它们依次覆盖新建、锁定改版和拒绝不可行需求。D、E 补充验证四层与六层设计。桌面版演示中锁住 C5、调整 R6 的步骤另见[原工程改版](../docs/desktop/README.md)。

## 离线运行

安装 Git 和 Python 3.11 或更高版本，在 Windows PowerShell 中运行。已克隆仓库时从项目根目录直接执行 Python 命令。

```powershell
git clone https://github.com/dreamnotenough/wish2board.git
Set-Location wish2board
python agent/selftest.py
python agent/pipeline.py --case cases/A --skip-llm --no-verify
python agent/pipeline.py --case cases/B --skip-llm --no-verify
python agent/pipeline.py --case cases/C --skip-llm --no-verify
python agent/pipeline.py --case cases/D --skip-llm --no-verify
python agent/pipeline.py --case cases/E --skip-llm --no-verify
```

自检预期为 **60/60**。`--skip-llm` 读取每个目录已有的 `contract.json`，`--no-verify` 跳过 EDA 客户端。下载仓库后可离线运行，无需配置模型。输出写入对应案例的 `replay` 子目录，原来的工程文件保留。

| 输入 | 预期状态和结果 | 本次运行后查看 |
|---|---|---|
| [A · 定时灯](A/wish.md)，单节锂电、Type-C 充电、约 1 Hz、预算 15 元 | `composed`，C5 为 4.7 µF，标称 1.021 Hz | `cases/A/replay/power.json` |
| [B · 改到 0.5 Hz](B/wish.md)，增加输出测试点，锁定板框和原器件位置 | `composed`，C5 改为 10 µF，标称 0.480 Hz，TP1 接 OUT，锁定检查通过 | `cases/B/replay/diff.json` 和同级 `power.json` |
| [C · 5 元四层板](C/wish.md)，USB PD 100 W 输出与 3.3 V 降压 | `refused`，3 条拒绝原因、2 条替代建议，不生成板卡 | `cases/C/replay/refusal.json` 和 `out/report.html` |
| [D · 四层](D/wish.md)，沿用 A 的布局 | `composed`，`board.layers` 为 4 | `cases/D/replay/design.json` |
| [E · 六层](E/wish.md)，沿用 A 的布局 | `composed`，`board.layers` 为 6 | `cases/E/replay/design.json` |

## 如何判断结果

- **A 与 B**　对照[改值记录](B/diff.json)中的 `board_before`、`board_after`、`changes` 和 `lock`。B 的原板没有安装孔，程序跳过该项，仍检查板框和原器件位置。B 改动的是 C5，视频中锁 C5 调到 2 Hz 使用的是另一条改版流程。
- **C**　预期拒绝也返回退出码 0。请核对[拒绝记录](C/refusal.json)中的 `NOT_IMPLEMENTED`（PD 和降压尚未实现）、`INCOMPLETE_CHAIN`（缺少定时灯对应的功能模块）与 `BUDGET`（5 元低于 12 元初筛值）。四层设计受支持。单独提高预算仍无法生成 PD 电路。拒绝说明页可以正常生成。
- **D 与 E**　查看设计中的板层数和内层平面分配。离线结果只确认设计数据，完整工程仍需运行客户端检查。

## 在嘉立创 EDA 中检查

按[项目首页](../README.md)安装完整生成环境后，去掉上面 A、B、D、E 命令中的 `--no-verify`，保留 `--skip-llm`。生成后打开对应 `replay/out` 中的 `.eprj3`，同级 `sch`、`pcb` 目录须一起保留。查看 `manufacture` 下的物料清单、坐标和 Gerber。

也可直接查看仓库中的[A 网表](A/out/netcheck.txt)与[B 网表](B/out/netcheck.txt)。A 有 20 个器件、60 个网表引脚，B 有 21 个器件、61 个网表引脚。详见[完整回放](../docs/replay.md)和[硬件限制](../docs/KNOWN_ISSUES.md)。预算是初筛条件，实际报价和焊接上电结果仍需验证。

[旧版案例记录](https://github.com/dreamnotenough/wish2board/blob/d35a7c2dc0106159912413fab22d5fc2d3d4a26c/cases/README.md)仅供查阅早期数据。
