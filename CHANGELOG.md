# 变更记录

## 2026-12-17 · 工程展厅和模型复测

- [40 份工程](docs/boards.md)可按板号、主控与层数浏览。
- [专业版实录](docs/live.md)加入 B42、工作台超限试算和三款智能助手的对照。
- 更新交付检查和发布检查，覆盖 40 份工程及 114 个连接器孔。
- 频率超限时显示偏差与容差。功能块收到嵌套对象时返回校验错误。

只记会被评审看到的里程碑；逐条细节在 [docs/PROGRESS.md](docs/PROGRESS.md)。

## 2026-12-12

- **交付收口**：12 块板全部可打开、可下单；本地 DRC **11/12 零 error**，客户端 DRC **10/12 零违例**（E 5、K 3）。
- **决策记录**：残余 8 条逐条判定（`docs/KNOWN_ISSUES.md`「严重度判定」+ `docs/PROGRESS.md §3.45`）——
  K 是 GND 铺铜与**同网络** USB-C 壳脚槽孔的接触（口径差异，无短路/爬电风险）；E 是 1 条 5.2/6.0 mil pad-via
  与 4 条 GND 电源脚未接铜（壳脚仍接 GND，整板连通）。两者都要换封装/重画板，判为**接受不修**并写明打样检查项。
- **视频定稿**：4 分 23.8 秒 / 24.73 MB / Edge TTS `zh-CN-XiaoxiaoNeural`；720p 版 8.22 MB 供专题页使用。
- **专题页上线**：https://37ogpuyyp8kixvzb7ga.traesite.cn/contest/ （视频改为同目录相对路径，不再指向旧 CDN 提交；
  页面/视频与仓库文件 sha256 一致，Range 请求 206）。
- **仓库完善**：README 增加「当前状态」表、修正客户端 DRC 口径与铺铜/线宽数字；CI 增加 `agent/ tools/` 语法检查。

## 2026-12-11

- **铺铜重做**：`pour_fill.js` 修热焊盘（10 mil 环 + 4×8 mil 辐条）、按同网铜几何做连通性剪枝（`POUR_CLEAR=16`）、
  缝合孔按层避让；12 板合计 2,218 走线 / 1,195 过孔。
- **线宽分档**：电源 24 mil、信号 8–10 mil（对齐用户板实测规格）；30 mil 会压到 6 mil 触发 D002，取规格下沿。
- **客户端 DRC 打通**：自建 `tools/client_drc.py`（解析 `errorList` + `explanation`）与 `tools/client_drc_fix.py`，
  把 6 mil 安全间距从「知道规则」变成「逐条复核」，把违例从 120 条压到 10/12 板零违例。
- **交付目录修复**：`sync_delivery.py` 以前只拷截图不拷 `.eprj3/pcb/sch`，导致打开的是补布线之前的旧工程；已整份同步并自检哈希。
- **L/M 原理图**：A0 → A2（2×2 网格 + 电源入口块），K/N 连接器标签成对挤的根因定位并缓解。

## 2026-12-08

- **12 块板重做**：同一套 `.eprj3` 模板扩到 A/B/D/E/K/L/M/N/P/Q/R/T（2 层 10 / 4 层 1 / 6 层 1），
  每块带 `out/`（工程、Gerber、BOM、截图、两份 DRC 原始输出）与 `report.json`。

## 2026-12-05

- **首跑五个案例**：A 合规愿望（生成并导出）、B 增量改版（lock 三项校验）、C 拒单（4 条理由 + 3 条建议）、
  D 四层、E 六层；`python agent/pipeline.py --case cases/A` 一条命令复现。

## 更早

- 立项与选题收敛（`docs/scope-v2.md`）、官方 Skill/CLI 接入（`docs/setup.md`）、契约与拒单规则（38 条）、
  自检 49 项（`agent/selftest.py`）。
