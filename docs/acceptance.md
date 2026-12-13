> **历史记录，已由第二版替代。** 当前安装、参赛、视频和安全限制请以[项目首页](../README.md)、[实测数据](../docs/replay.md)和[硬件复查](../docs/KNOWN_ISSUES.md)为准。下文旧版参数、发布状态与下单结论均不再适用。

# 干净克隆验收（2026-12-09）

目的：模拟评审从零拉仓库，不接客户端、不联网，能复现到哪一步。
命令都在仓库根目录执行（Windows + Python 3.12）。

## 一、克隆与环境

```
git -c http.version=HTTP/1.1 clone --depth 1 https://github.com/dreamnotenough/wish2board
cd wish2board && python agent/selftest.py
```

- 体积 74 MB（含五块板的工程、Gerber、报告、视频 12.6 MB）
- 历史 1 条（浅克隆），HEAD 与 `main` 一致
- `selftest.py` → **49/49 通过**（不联网、不开客户端）

## 二、产物可用性：`tools/validate_artifacts.py`

```
python tools/validate_artifacts.py
→ A 通过 / B 通过 / C skip（拒单案例无产物）/ D 通过 / E 通过 / K 通过
→ 已写 docs/validation-report.md
```

六项判据（每块板逐项打勾）：

| 判据 | 说明 |
|---|---|
| 层数 ↔ Gerber 内层 | Gerber 里 `G1…` 文件数要与 `design.json` 的 `board.layers` 对得上 |
| 钻孔文件 | `.DRL` 存在且非空 |
| 本地 DRC | `drc_local.errors == 0` |
| BOM 料号 | 每行都有立创编号（测试点 TP 豁免） |
| 铺铜 | `.epcb2` 里 `FILL` 记录 > 0 |
| 工程体量 | `.eprj3` > 200 KB（防「空工程」） |

## 三、内层平面检查：`agent/check_inner_routing.py`

```
python agent/check_inner_routing.py --json cases/A/out/inner-routing.json   → PASS
python agent/check_inner_routing.py --json cases/K/out/inner-routing.json   → PASS
python agent/check_inner_routing.py --json cases/D/out/inner-routing.json   → FAIL 14 段 / 3338 mil（L15 5 + L16 9）
python agent/check_inner_routing.py --json cases/E/out/inner-routing.json   → FAIL  6 段 / 1746 mil（L15 2 + L16 4）
```

判定逻辑：`.epcb2` 的 `LINE` 记录若落在平面层（`layerId` ≥ 15），即判失败——它们会把整片 GND/VBAT 切碎，
DRC 查不出来但回流路径已断。属于**已知缺陷**，修法与验证写在 `docs/routing-quality.md`。

## 四、BOM 与制造文件

| 案例 | BOM 行数 | CPL | Gerber |
|---|---|---|---|
| A | 18 | ✓ | 14 文件 |
| B | 19 | — | ✓ |
| D | 18 | ✓ | ✓ |
| E | 18 | ✓ | ✓ |
| K | 18 | — | ✓ |

BOM 由 `tools/make_bom.py` 生成（逐位号，不是客户端那种按 Comment+Footprint 合并），
`missing_lcsc` 必须为 0。

## 五、结论

- 能复现：自检、产物校验、内层检查、BOM 生成、报告与网页（纯静态）；
- 不能复现：真正重画一块板需要嘉立创 EDA 客户端（`lceda-pro` CLI + 本地已安装库），README 已写明；
- 已知缺陷 2 条：D/E 内层走线；4 层/6 层的内层平面由脚本填充（`pour_fill.js`），
  不是客户端「重建覆铜」——后者在本机 4.1.126 返回 `undefined`。
