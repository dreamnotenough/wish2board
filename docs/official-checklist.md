> **历史记录，已由第二版替代。** 当前安装、参赛、视频和安全限制请以[项目首页](../README.md)、[实测数据](../docs/replay.md)和[硬件复查](../docs/KNOWN_ISSUES.md)为准。下文旧版参数、发布状态与下单结论均不再适用。

# 对照官方四层板教程的验收清单

来源：[《【教程】用 AI 调用嘉立创EDA专业版 CLI 设计 PCB》](https://oshwhub.com/article/article_lbarnkya)（2026-12-04）。
教程给的验收项是官方口径，逐条对照本项目。

| 官方验收项 | 官方要求 | 本项目 | 证据 |
| --- | --- | --- | --- |
| DRC | 打开 PCB 跑设计规则检查，0 个错误 | ✅ 2/4/6 层均 0 error / 1 warning（TP4056 的 STDBY、CHRG 开漏脚未接，属设计性 NC） | `cases/*/out/drc-local.json`、`drc-client.json` |
| 叠层 | L1 信号 / In1 GND / In2 5V / L4 信号 | ✅ 4 层为 L1、L4 信号，In1 GND，In2 VBAT（同一思路：内层两块平面） | `cases/D/design.json` 的 `power_planes` |
| 外形 | 96.5 × 49.5 mm（3800 × 1950 mil） | ✅ 本项目 54.61 × 31.75 mm（2150 × 1250 mil），与契约 `max_size_mm` 一致 | `cases/A/out/manufacture/*_gerber.zip` 的 `Gerber_BoardOutlineLayer.GKO` |
| BOM | 每颗料都有立创编号且贴片库有货 | ⚠️ 17/18：J1（USB-C）仍为自建 6 pad 充电座，料号待确认；其余 16 颗已核到 LCSC 编号 | `docs/bom-parts.md`、`datasets/parts.csv` |
| 导出 | Gerber、BOM、**坐标文件**都要存在且非空 | ✅ 三件套齐全（Gerber 33,147 B / BOM 7,249 B / CPL 8,378 B，案例 A） | `cases/A/out/manufacture/` |
| 原理图 | 器件与连接可核对 | ✅ netcheck 一致（52 pins / 13 nets / 54 pads），并提供逐页截图 | `cases/A/out/shots/sch/` |
| 网表 | 人工核对，AI 生成的原理图可能有连接错误 | ✅ 提供 netcheck + 原理图截图 + `cases/A/wish.md` 愿望原文，可逐网核对 | `report.json` 的 `netcheck.summary` |
| 工程结构 | 文件夹工程（`.eprj3` + `sch/` + `pcb/`） | ✅ 完全一致 | `cases/A/out/锂电呼吸灯-布局A.eprj3` |
| 路径 | 纯英文短路径，无中文无空格 | ⚠️ 构建时必须如此：带库件的工程在中文路径会 `importChanges returned false`，本项目在 `%TEMP%` 构建后同步回仓库 | `docs/pcb-layout.md` 2.2 |

## 本轮据此补的东西

1. **坐标文件（CPL）**：`agent/tools/export.js` 增加 `getPickAndPlaceFile`，`agent/verify.py` 落 `*_cpl.xlsx` 并在缺失时记 `export.missing = "cpl"`。
2. 官方教程的「已知限制」与我们的 README「能力边界」一致：CLI 不做 SPICE 仿真、不做电磁/热仿真、3D 光追要手动开。这三条本项目也如实写在 README。
3. 教程推荐的模型档位（Claude Opus 5.5 / Fable 5.2 / GPT 6.2 sol）与本项目实测矩阵（`docs/models-full-names.md`）互补：我们用的是可用范围内的 9 个 API 模型 + 2 个宿主模型，全部通过同一套契约校验。

## 还没对齐的两项

- **J1 料号**：需要确认实物是「充电专用 6 脚」还是「标准 16P 全功能座」。换 16P 要重排布局，等确认。
- **坐标文件的行数核对**：CPL 导出成功，但还没逐行比对器件数与旋转角度；下一步用 `audit_board.py` 的位号表做交叉校验。

## 话题字符串（2026-12-08 补充）

赛事页写的是 `#嘉立创EDA AI生态热身赛`，灵感库文章末尾写的是
`#嘉立创EDA CLI API AI硬件开发工具生态热身赛`。两处口径不一致，因此**两个话题都带**：

```
#嘉立创EDA AI生态热身赛 #嘉立创EDA CLI API AI硬件开发工具生态热身赛
```

仓库内已统一：README、提交清单、视频脚本、放映页结尾、展厅页脚、博客文章均为上面这一串。

## 「不予立项」六条的对照（灵感库，2026-12-03）

| 官方列出的坑 | 本项目的证据 |
|---|---|
| 只换界面或加几个按钮，没解决新问题 | 交付物是真 `.eprj3` 与 Gerber/BOM/CPL，判定由 38 条规则给出，不是皮肤 |
| 说不清给谁用、解决什么痛点 | README 第 2 节写明：没画过板的人「画完不敢下单」，痛点在下单前的六道工序 |
| 简单复刻已有工具，没有明显提升 | 与 easyboard / eprj3-lens 的差异在 `docs/positioning.md`：确定性判定 + 拒单 + 双 DRC + 可复算 |
| 未实质接入 EDA，或用预设假结果 | 五个案例的数字都来自 `cases/<id>/report.json`，可用一条命令复跑；报告里的 DRC 是客户端规则集原始输出 |
| 赛前成品改名换壳 | 仓库 2026-12-05 建立，提交历史连续；`cases/` 从空目录长出来 |
| 与他人高度雷同 | 选题同为「许愿式」，但实现路线不同：契约先行 + 五道闸门 + 库件校验，差异见 `docs/positioning.md` 与 `docs/trae-validation.md` |
