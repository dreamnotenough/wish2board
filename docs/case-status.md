# 案例总账（2026-12-10）

所有数字来自 `cases/<id>/out/finish-note.json` 与 `drc.json`，可逐条复核。

| 案例 | 说明 | 层 | 器件 | 走线 | 过孔（含缝合） | 铺铜块 | 本地 DRC |
|---|---|---|---|---|---|---|---|
| A | 合规生成：555 呼吸灯 | 2 | 18 | 139 | 82 | 287 | **0 error / 1 warn** |
| B | 增量改版：C5 改值 + TP1 | 2 | 19 | 154 | 73 | 259 | **0 error / 2 warn** |
| C | 拒单：5 元 4 层 + PD 100W | — | — | — | — | — | 4 条理由 + 3 条替代，不出图 |
| D | 4 层：内层 GND/VBAT 平面 | 4 | 18 | 139 | 34 | 256 | **0 error / 1 warn** |
| E | 6 层：内层 15–18 全启用 | 6 | 18 | 124 | 27 | 381 | **0 error / 1 warn** |
| K | 16P USB-C 全引脚版 | 2 | 18 | 160 | 35 | 323 | **0 error / 6 warn** |
| L | 3 通道 555 独立调光 | 2 | 36 | 228 | 192 | 466 | **0 error / 3 warn** |
| M | 4 通道 555 调光（2×2） | 2 | 47 | 252 | 164 | 896 | **0 error / 2 warn** |
| N | 2 | 18 | 171 | 41（含 39 缝合） | 375 | 0 |

## 已统一的做法

1. **原理图**：每脚一根 25~30 mil 短桩 + 1 个 NET 标签，0 电源符号（对齐参考板的 2:1 线:标签比）；A/B/L/M 已按此重出。
2. **PCB 布局**：按功能分区、接口贴边、器件等间距；L 与 M 的生成器已模板化（`--channels/--cols`）。
3. **铺铜**：按板框自适应网格 + 200 mil 缝合 + 丝印禁布区；外层 GND、4/6 层内层电源平面。
4. **丝印**：标题 + 通道号 + 接口名 + 极性，全部贴对应器件（不再有悬空标注）。

## 已知差距

- **B 重建不稳（已定位）**：`cases/B/design.json` 是 `pcb.mode="routed"` 且带 154 条手写走线，换原理图后旧走线与新网表/板框冲突，报 4 条无坐标的 `D003`。改成 `placed-only` 重建+重布可 0 error，但布线质量不如旧版，故交付仍用旧版；对照产物在 `cases/B/rebuild/`（note.json 写明不替换交付版）。
- **K 的 6 个 warn**：2 个 NC 焊盘（J1.A5/B5）+ 4 个环形焊盘提示，非间距问题。
- **M 的 4 层变体**：实测 6 error（4 层下布线通道分配不同），未采用；M 交付版仍是 2 层 0 error。
- **D/E 内层平面**：几何已由脚本填入（D 116 块 / E 全启用），但客户端 `rebuildCopperRegion` 不可用，无法在 GUI 里二次重建。

## 复现

```bash
python agent/selftest.py                                   # 49/49
python tools/experimental/make_l_case.py --channels 4 --cols 2 --out cases/M/design.json
STITCH_SPACING=200 bash tools/repour_all.sh                # 全案例清铜→重铺→缝合→导出→截图→DRC
python tools/make_review_page.py                            # docs/review/index.html
```
