# 原生铺铜（POUR）在本机的实测结论（2026-12-10）

结论先写：**CLI / headless 渲染器算不出铜**；原生 POUR 只能在 GUI 客户端里由「重建铜皮」计算。
所以「网格 FILL 阶梯边」不是我们没做对，而是本机自动化能拿到的上限。要继续，只有两条路（见文末）。

## 一、POUR 记录能建、能存，但不会出铜

在 `cases/A` 的副本上（`%TEMP%/Apour2`）：

| 步骤 | 结果 |
|---|---|
| 清掉已有 6 个 GND FILL | `cleared` |
| `pcb_PrimitivePour.create(net, layer, poly, 'solid', false, name, 5, 10, false)`（层 1 / 层 2 各一块，区域内缩 10 mil） | 建出 2 条 POUR，id `660dc0e9a5296180`、`7eb30bc258ce4c42` |
| `rebuildCopperRegion()` | 返回 `undefined`；`pcb_PrimitivePoured.getAll()` 为 0、`pcb_PrimitiveFill.getAll()` 为 0 |
| `rebuildAllCopperRegions()` / 同法 | 同上，`poured` 仍 0 |
| `pcb_Document.save()` | `true` |

保存后重开截图：POUR 的**黄色边框**在（记录写进去了），**铜皮一片没有**。
→ 与 2026-12 早些时候的观察一致：`rebuildCopperRegion()` 在 4.1.126 返回 `undefined`，客户端不响应 API 触发的铜皮计算。

## 二、`convertToFill()` 能出 FILL，但有坐标锚点 bug

`pour.convertToFill()`：`getCopperRegion()` 先返回 `undefined`（没铜可转），但转换后**建出了一条 FILL**（2 条、POUR 归零）。

问题在区域表达式的锚点：测试用 `["R", 20, 20, 2110, 1210]`，期望覆盖板框 `(20,20)-(2130,1230)`，
实际渲染出的红块在**板框下方 y<20 区域**，即被解释成 `x∈[x, x+w]`、`y∈[y-h, y]`（左下角锚点）。
→ 以后要用 `["R", x, y+h, w, h]` 或改传 points 数组；这是 API 语义，不是渲染 bug。

## 三、多边形 FILL 的单环与多环

- 单环可用：`pcb_MathPolygon.createPolygon([{x,y},...])` + `pcb_PrimitiveFill.create(layer, poly, net, 0, 10, false)`，已验证出铜（K 形环、L 形环）。
- 多环（带洞）四种传法**全部失败**（复现脚本 `%TEMP%/Afilltest`）：

| 传法 | 结果 |
|---|---|
| `createPolygon([outer, hole])`（数组嵌套点） | `ok:false`，无错误信息，返回 null |
| `createPolygon([polyA, polyB])`（MathPolygon 数组） | `Error: this.complexPolygon.getSource is not a function` |
| 外层 + 内层点拼成一条点列 | `Error: Cannot read properties of undefined (reading 'primitiveId')` |
| 建 POUR 后 `convertToFill` | 只出单矩形，锚点如 §二 |

`pcb_MathPolygon.createPolygon.length === 1`，文档只写「点数组」；`eda-format` 的 FILL 规格里倒是明确写了
“嵌套 path 表达洞口，外圈顺时针 + 洞逆时针”，但那个格式是**文件层**的（`FILL||{...}`），不是 API 入参。
→ 要在 API 层做洞，只能继续试「文件层写 FILL 记录 + 重开」；或退回网格拼块。

## 四、网格 FILL 的真实上限

`tools/pour_fill.js` 5 mil 栅格时，板内焊盘避让边界是 5 mil 台阶；10 mil 栅格是 10 mil 台阶。
视觉上在 `docs/images/pour-poly.md` 的对比图里能看到阶梯；**间距越细越接近直线，但永远不会是 45° 斜边**。
参考板（用户自画，739 / 123 条 FILL）本来就是客户端用块拼的——它的斜边平滑，是因为引擎在 GUI 里算的。

## 五、要继续的两条路

1. **GUI 一次性重建（推荐）**：在客户端里对每个工程执行「铺铜 → 重建铜皮 → 保存」，把结果当模板；
   之后 `tools/repour_all.sh` 不再覆盖这些板（或只在新增板用网格版）。需要人点一次按钮，或解决 GUI 窗口的
   bridge handshake（当前 handshake 只来自起始页渲染器，工程窗口不复连；`/eda-windows` 只有 1 个窗口、无文档）。
2. **接受网格 + 加密缝合**：间距降到 3–5 mil、缝合 120 mil，代价是 FILL 记录数与文件体积大涨
   （A 板 5 mil 已到 530 块），Gerber 体积也会上去；视觉改善有限。

在拿到 GUI 重建的板之前，仓库里 12 块板保持「网格 FILL + 5 mil/10 mil 栅格 + 0 error」，并在 README 写明限制。

## 五、GUI 侧复测的卡点（2026-12-10 17:2x）

想在 GUI 里点「铺铜 → 重建铜皮」做实机验证，卡在窗口与坐标两件事上，如实记录：

1. **窗口会互相抢前台**：用 Win32 `ShowWindow(6/9)` 最小化 Trae CN / DeepSeek Harness 后把 `lceda-pro` 提到前台，`MainWindowTitle` 已正确显示 `锂电呼吸灯-布局A | 嘉立创EDA(专业版) - V4.1.126`；但连续点击鼠标后前台又回到 Trae，点击落到了 Trae 的「我的产物」页（截图 `%TEMP%\br\e3.png`）。
2. **逻辑/物理坐标换算易错**：屏幕物理 2560×1600，应用逻辑约 1707×1067（缩放 1.5）。`mouse_event`/`SetCursorPos` 用逻辑坐标，截图是物理像素；换算公式 `逻辑 = 物理 ÷ 1.5`。树里 `PCB1` 在物理 (272,547) 附近 → 逻辑约 (181,365)，前几次按 (171,344)/(308,344) 点都没命中。
3. **bridge 只连起始页**：`/health` 里 `edaWindowCount=1`、窗口 href 是起始页；工程窗口的渲染器没有重新握手，`pcb_PrimitivePour.getAll()` 返回 `null`（报 `Cannot read properties of null (reading 'map')`）。要么在工程窗口里刷新页面让扩展重新握手，要么纯靠坐标点击。

结论：**GUI 重建这条路仍然可行，但需要先解决「前台稳定 + 精确坐标」**。可用的稳妥做法：
- 用 `pyautogui` 的 `screenshot()` + 模板匹配确认窗口位置，再点；或
- 把 EDA 窗口用 `SetWindowPos` 固定到 (0,0)，并把系统缩放临时感知成 100%（改 `SetProcessDpiAwareness`），坐标就等于物理像素；
- 更省事的办法：在工程窗口里按 `Ctrl+R` 刷新，让扩展对工程窗口握手，之后全部走 bridge（`pcb_PrimitivePour` 就能拿到对象），用 `rebuildCopperRegion()` + `save()` 一次完成。

下一轮从这三条里选一条继续，不再盲点。
