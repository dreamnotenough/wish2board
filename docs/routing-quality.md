# 布线质量：四条量化指标 + 一个真问题

数据来自客户端 API（`tools/routing_stats.js`，逐段读 `pcb_PrimitiveLine` / `pcb_PrimitiveVia`），
不是截图估计。复现：`node <skill>/scripts/eda.js run --dir cases/<id>/out --file tools/routing_stats.js --pcb`。

| 案例 | 层数 | 段数 | 过孔 | 总长 mm | 平均段长 mil | 顶层占比 | 内层段数 | 内层长度 mm | 过孔/千 mil |
|---|---|---|---|---|---|---|---|---|---|
| A | 2 | 142 | 3 | 358 | 99 | 87% | 0 | 0 | 0.21 |
| D | 4 | 138 | 10 | 351 | 100 | 73% | **14** | **85** | 0.72 |
| E | 6 | 124 | 3 | 324 | 103 | 86% | **6** | **44** | 0.24 |
| K | 2 | 160 | 7 | 330 | 81 | 83% | 0 | 0 | 0.54 |

## 三条能看的结论

1. **总长和段数成正比、平均段长 81–103 mil**：说明布线是「点到点直连」风格，没有绕远；
   K 的平均段最短（81 mil）但段数最多（160），对应 16P 连接器要扇出 18 根线，符合预期。
2. **过孔密度 A/E 最低（0.21 / 0.24 个/千 mil）**：2 层几乎单面走完、6 层靠内层过孔换层少；
   D 的 0.72 是四层板换层多的必然结果。
3. **顶层占比 73–87%**：底层主要走跨接与回流，层间负载不平衡但不算病态（2 层板正常）。

## 一个真问题：自动布线把线走到了内层平面上

D 有 **14 段、合计 85 mm** 落在 L15(GND)/L16(VBAT)，E 有 **6 段、44 mm** 落在 L15/L16。

这在四/六层板里是**错的**：
- 内层这两层是整片平面（GND/VBAT），上面走信号会把平面切成碎块，回流路径被切断；
- 我的 `pour_fill.js` 会在填充时避开这些线，所以 DRC 仍是 0 error——**DRC 查不出来，但电源完整性已经受损**；
- 正确做法是约束路由器只用 L1/L2 走信号，平面层只允许过孔穿越（不允许走线）。

## 下一步（可选）

- 给 `tools/pcb_finish.sh` 的自动布线加层约束（若 `pcb_autorouting` 支持 layer mask），或布线后自动把内层线段重导到 L1/L2 再重跑 DRC；
- 若客户端不支持层约束，就在报告里加一条「内层走线 N 段」的告警规则，让评审看得见。

## 已脚本化：`tools/inner_lines.js` + `agent/check_inner_routing.py`

```
python agent/check_inner_routing.py --json cases/D/out/inner-routing.json
→ FAIL 内层有 14 段走线、合计 3338 mil（85 mm）：L15:5 段, L16:9 段
python agent/check_inner_routing.py --json cases/E/out/inner-routing.json
→ FAIL 内层有 6 段走线、合计 1746 mil（44 mm）：L15:2 段, L16:4 段
A / K → PASS（无内层）
```

D 内层承载的网络：L15 = `OUT/PROG`，L16 = `GND/VBAT/CC1`；E 内层只有 `GND/VBAT`。

## 试过事后删，失败并回退

先猜「E 的内层只有 GND/VBAT，属于和平面同网的冗余线，删掉即可」，于是删了 6 段并保存。结果：

```
drc 54 pads, 124 tracks, 3 vias, 6 pours
drc score 36/100 (7 error(s), 2 warning(s))
```

**7 个 error**——那些线其实是路由器为「平面上被焊盘隔开的同网焊盘」做的连接，不是冗余；删了就断网。
已用 `git stash` 回退到删除前状态，重跑 DRC 恢复 `0 error`。结论：**只能从布线约束层解决，不能事后删线**。

## 真正的修法（待做）

1. 布线前把 L15–L18 设为「不可布线层」（需客户端 stackup 层属性支持，当前 `pcb_Layer` 只读）；
2. 或布线后用「拆线重布」把内层线段改到 L1/L2：删该网全部线段 → 临时禁用内层 → 只对该网 `autoRouting`；
3. 若两者都不可行，就把这条作为**已知限制**写进 README，并在审计里保持 FAIL 可见（已经这么做了）。
