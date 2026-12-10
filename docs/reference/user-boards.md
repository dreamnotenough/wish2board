# 用户本机 EDA 工程实测（2026-12-10）

来源：`D:\文档\LCEDA-Pro\online-projects-backup\<工程名>\<工程名>_<时间>.zip`
每个 zip 里是 `*.epru`（专业版内部文本格式），用 `tools/render_epru_sch.py` 可只读解析并渲染。
`D:\文档\LCEDA-Pro\projects` 为空，在线工程的真身在备份目录里 —— 这是绕过 GUI 读用户自己板子的通道。

## 五个工程的规模

| 工程 | 原理图页 | 器件 | 连线 | 网络标签 | PCB 器件 | 走线 | 过孔 | 铜皮(FILL) |
|---|---|---|---|---|---|---|---|---|
| STM32拓展版测控协会学习版 | 2 | 313 | 850 | 401 | 143 | 1530 | 386 | 0 |
| 60W反激电源_copy | 2 | 133 | 329 | — | 102 | 386 | 155 | 10 |
| STM32最小系统板扩展板（HAL学习板） | 2 | 157 | 529 | — | 81 | 1 | 0 | 1 |
| 课设 | 2 | 102 | 380 | — | 57 | 0 | 0 | 0 |
| 人物PCB | 2 | 1 | 0 | — | 1 | 32 | 2 | 0 |

参考①（`F:\嘉立创比赛\参考` 里那份 401 标签的板子）就是上表第一行「STM32拓展版测控协会学习版」：
渲染件 `docs/reference/user-stm32-sch.png`（3241×2142，850 段线 / 313 器件 / 401 标签）。

## 从这些板子量到的规范

1. **缝合过孔密度**：386 孔 / 143 器件 ≈ **2.7 孔/件**；60W 电源 155/102 ≈ 1.5。
   孔参数 `holeDiameter 12 / viaDiameter 24`、`viaType NORMAL`（即 12/24 mil）。
2. **走线宽度**：默认 `width 11.811`（0.3 mm），与我方 20 mil 电源/10 mil 信号不同。
3. **铜皮是 POUR 多边形，不是 FILL 矩形**：PCB 页记录里 `POUR 14 / POURED 36 / POLY 54 / PRIMITIVE 52`，`FILL = 0`。
   也就是说人画的是「多边形铺铜区域 + 客户端重建填充」，这与我们 `pour_fill.js` 用 10 mil FILL 栅格拼出来的是两种东西：
   栅格版远看像整片铜，放大能看到方孔接缝；POUR 版是真正的连续铜。
4. **泪滴**：`TEARDROP 714` 条 —— 焊盘与走线交接处补泪滴，是「像人做的」最直观的细节之一。
5. **丝印文字 102 条 / NET 标签 96 条**（板级），原理图 NET 标签 401 条（页内），标签密度 ≈ 每 1.3 个器件 1 条。
6. 板框用 `POLY`（`polyType BOARD_OUTLINE`）+ 圆角矩形路径；禁布区用 `REGION prohibitType ["TRACK","COPPER"]`。

## 与我们现在的差距（按可落地性排序）

| 差距 | 现状 | 下一步 |
|---|---|---|
| 铜皮形态 | FILL 栅格（A 277 块 / E 628 块） | 试 `POUR` 多边形 + 客户端重建（`rebuildCopperRegion` 返回 undefined，需查 `pcb_PrimitivePour` / `POURED` 是否可写） |
| 泪滴 | 无 | 查 `PATCH`/`TEARDROP` 原语或客户端「补泪滴」API |
| 过孔密度 | 13–192 孔/板 | 缝合网格从 200→140 mil 已在 A 试过（孔更多、更接近参考） |
| 默认线宽 | 10/20 mil | 可保持（参考是 0.3 mm = 11.8 mil，接近） |
| 丝印数量 | 每板 2–6 条 | 参考板 102 条（含每颗器件极性/功能） —— 只保留关键标注，不再堆 |

## 复现

```bash
python tools/render_epru_sch.py "<备份zip路径>" <输出目录>
```

## 十四、打开用户自己的 EDA 工程并量规范（执行手册，2026-12-10）

**目的**：用户反复要求「看我里面画的板子，参照到理解规范为止」。`F:\嘉立创比赛\参考` 只有生产包，板子在云工程里，必须从客户端/在线编辑器打开。

### 14.1 客户端（本机 `D:/lceda-pro/lceda-pro.exe`）

1. 启动：`powershell -NoProfile -Command "Start-Process 'D:\lceda-pro\lceda-pro.exe'"`，等 25–40 s。
2. 枚举窗口（**必须用 .ps1 文件，别在 bash 里内联 `$_`**）：
   ```powershell
   Get-Process | Where-Object { $_.MainWindowTitle } | ForEach-Object { "{0}|{1}|{2}" -f $_.Id, $_.ProcessName, $_.MainWindowTitle }
   ```
   2026-12-10 实测：`86860|lceda-pro|嘉立创EDA(专业版) - V4.1.126`。
3. 置前：`ShowWindow(hwnd,9)` + `SetForegroundWindow`；若被 Trae 挡住，先对 Trae 主窗口 `ShowWindow(hwnd,6)` 最小化，再置前 EDA。
4. 截图：`PIL.ImageGrab.grab(all_screens=True)`（本机 2560×1600，截图后按 1.6 缩放读坐标）。
5. 当前启动是 **半离线**（标题「离线」），左树只有 `D:\文档\LCEDA-Pro\projects` 与示例工程；云工程列表要在线模式/登录后出现（此前在线时可见 26A题、主功率电路、前级PFC、STM32G474主功率板、EMI 等）。
6. 路径：`开始页 → 最近设计`（或云工程）→ 双击工程 → 左树 `Board1 → PCB1` 双击打开 PCB；`Schematic1` 打开原理图 → 顶栏放大/适配 → 截图。
7. 量测点：铺铜是否 POUR（选中看属性）、净空/热焊盘形状（放大到 400%）、过孔缝合间距、丝印字号与是否中文功能标注、板框层数、规则表（设计→规则）。

### 14.2 在线编辑器（更稳）

Bridge 之前挂到的渲染进程 href 是 `https://pro.lceda.cn/editor?cll=warn` —— 说明在线编辑器里扩展是活的。若客户端里云工程不可见，直接用 Edge 打开 `pro.lceda.cn/editor`（用户已登录），从「我的工程」进板子；可配合 CDP 读取 canvas 截图，或在页面里执行 `eda.*` API 读 `getState_*`。

### 14.3 已知坑

- `ops_bash` 内联 PowerShell 含 `$_` 会被 bash 先展开 → 出现 `...MainWindowTitle' is not recognized` 的 12K 噪声；一律写 `.ps1` 再 `-File`。
- Electron 窗口 `SetForegroundWindow` 有时不生效（被其他 Electron 压住），必须先最小化遮挡窗口。
- 客户端冷启动时 EasyEDA API 报 `DOCUMENT_NOT_READY（库列表尚未初始化完成）`，重试 4×12 s。
