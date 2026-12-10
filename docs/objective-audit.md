# 目标逐条对照（2026-12-10）

用户原话拆成七条，逐条给现状与证据。

| # | 要求 | 现状 | 证据 |
|---|---|---|---|
| 1 | 视频开头/结尾加开场与结束内容 | 已加：2.6 s 开场卡（8 案例 / 11 模型 / 49 自检）、3.2 s 结束卡（仓库 / 展厅 / 复现命令） | `docs/demo/wish2board-demo.mp4` 4:32.9，`docs/demo/qc-report.json` pass=true |
| 2 | 更像真人的开放音色 | 现用 `zh-CN-XiaoxiaoNeural`（edge-tts，MIT 可用）；四音色样本留档可一句换 | `docs/demo/voice-samples/`（xiaoxiao / yunxi / yunjian / xiaoyi） |
| 3 | 英文与难读字母读对 | 旁白实际出现的 8 个拉丁词全部走 `TTS_FIX` 映射（USB-C / DRC / BOM / EDA / Gerber / PD / datasets / Agent）；字幕与旁白同源 | `tools/make_voiced_video.py::TTS_FIX`、`docs/demo/vo/script.json` |
| 4 | 原理图排版与标签不挤 | A/B/D/E 用「三团块 + 每脚 NET 标签 + `blocks/frames` 模块外框（标题+说明）」；L/M「电源入口 + 每通道一块」带框；六板截图见 `docs/images/sch-*.png`。K/N 的 16P 连接器仍有压字 → 构建器对竖线只水平打印 NET 名，10 mil 间距下无解，已如实记录 | `docs/images/sch-A.png`、`sch-D.png`、`sch-E.png`、`case-B-schematic.png`、`docs/sch-guidelines.md` |
| 5 | 铺铜达到预期 | 八板全部「整面 GND + 10 mil 栅格 + 15 mil 净空 + 焊盘热隔离（10 mil 环 / 4×16 mil 辐条）+ 缝合过孔」；多层板内外层分别铺（D 526 块、E 628 块）；全部 0 error | `docs/images/boards-8.png`、`docs/pcb-layout.md`、`docs/cases-status.md` 总表 |
| 6 | 全部 PCB 与原理图都重做过 | 8 块板（A/B/D/E/K/L/M/N）全部重出原理图 + 重铺铜 + 重导出；C 为拒单案例不出图 | `cases/*/out/pcb.png`、`cases/*/out/sch.png`、`cases/*/out/manufacture/` |
| 7 | 参考本机 EDA 板 / 全网规范 / 别人 agent 的图 | 本机 EDA 在线版 GUI 合成点击无响应（读不到）；改为解析用户给的两份 `.epro2` 导出工程 + 全网查规范，结论写进 `docs/reference-norms.md`；别人的图两份都已解析对照（`docs/archive/sch-evolution/reference-*`） | `docs/reference-norms.md`、`docs/reference/user-sch-p1.png`、`docs/reference/ref2-sch-p1.png` |

## 仍悬着的外部事项

1. **站点部署**：`/contest/` 已上线验证过（1,339,622 B 页面 + 8,630,985 B 视频），但之后又重铺了铜、重出了专题页（新 1.16 MB），需要再部署一次；根页面仍是旧版。
2. **16P 连接器标签**：属构建器格式约束，除非换符号/换连接器，否则只能保持现状。
3. **本机 EDA 里的板子**：GUI 自动化读不到，若要参考需导出 `.eprj3` 或 PDF 到 `F:\嘉立创比赛\参考工作室\`。
