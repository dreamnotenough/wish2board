# 已知问题清单（客户端 DRC）

由 `tools/gen_known_issues.py` 从各板 `drc-client.json` 生成，与交付目录 `数据.json` 同源。
规则集：`JLCPCB Capability(Two Layers Board)`，安全间距 6 mil。

| 板 | 剩余违例 | 明细 |
|---|---|---|
| A | 0 | — |
| B | 0 | — |
| D | 0 | — |
| E | 5 | SMD Pad to Via（5.2 / 6.0 mil）：(GND): J1_B1A12 ↔ (VBUS): e10<br>Fill Region：(GND): e106 ↔ —<br>SMD Pad：(GND): J1_B1A12 ↔ —<br>Via：(GND): e72 ↔ —<br>SMD Pad：(GND): J1_A1B12 ↔ — |
| K | 7 | Fill Region to Slot Region（0.0 / 6.0 mil）：(GND): e149 ↔ : e6e56<br>Fill Region to Slot Region（0.0 / 6.0 mil）：(GND): e372 ↔ : e6e55<br>Fill Region to Slot Region（0.0 / 6.0 mil）：(GND): e371 ↔ : e6e56<br>Fill Region：(GND): e354 ↔ —<br>Fill Region：(GND): e111 ↔ —<br>Fill Region：(GND): e112 ↔ —<br>Fill Region：(GND): e355 ↔ — |
| L | 0 | — |
| M | 0 | — |
| N | 7 | Fill Region to Slot Region（0.0 / 6.0 mil）：(GND): e125 ↔ : e6e56<br>Fill Region to Slot Region（0.0 / 6.0 mil）：(GND): e320 ↔ : e6e55<br>Fill Region to Slot Region（0.0 / 6.0 mil）：(GND): e319 ↔ : e6e56<br>Fill Region：(GND): e89 ↔ —<br>Fill Region：(GND): e295 ↔ —<br>Fill Region：(GND): e90 ↔ —<br>Fill Region：(GND): e296 ↔ — |
| P | 0 | — |
| Q | 0 | — |
| R | 0 | — |
| T | 0 | — |

合计 **19** 条；12 块板里 9 块零违例。

## 归类

- **封装内部几何**（E 5 / K 7 / N 7）：锁定/槽形焊盘与封装自带填充之间的距离，板级改铜改不了，需换封装。
- 其余 9 块（A B D L M P Q R T）：0 条。

## 已做过的排除实验

铺铜净空 12/14/16/18/20/24、按网络单独加大、离线补线、客户端 API 补线、tombstone 清理、
同网叠孔合并（L/M 8→2）、冗余过孔删除（L/M 2→0）。详见 `docs/PROGRESS.md` §3.19–§3.28。
