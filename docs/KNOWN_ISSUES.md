# 已知问题清单（客户端 DRC）

由 `tools/gen_known_issues.py` 从各板 `drc-client.json` 生成，与交付目录 `数据.json` 同源。
规则集：`JLCPCB Capability(Two Layers Board)`，安全间距 6 mil。

| 板 | 剩余违例 | 明细 |
|---|---|---|
| A | 0 | — |
| B | 0 | — |
| D | 0 | — |
| E | 5 | SMD Pad to Via（5.2 / 6.0 mil）：(GND): J1_B1A12 ↔ (VBUS): e10<br>Fill Region：(GND): e106 ↔ —<br>SMD Pad：(GND): J1_B1A12 ↔ —<br>Via：(GND): e72 ↔ —<br>SMD Pad：(GND): J1_A1B12 ↔ — |
| K | 3 | Fill Region to Slot Region（0.0 / 6.0 mil）：(GND): e147 ↔ : e6e56<br>Fill Region to Slot Region（0.0 / 6.0 mil）：(GND): e368 ↔ : e6e55<br>Fill Region to Slot Region（0.0 / 6.0 mil）：(GND): e367 ↔ : e6e56 |
| L | 0 | — |
| M | 0 | — |
| N | 0 | — |
| P | 0 | — |
| Q | 0 | — |
| R | 0 | — |
| T | 0 | — |

合计 **8** 条；12 块板里 10 块零违例。

## 归类

- **逐板剩余**：E 5、K 3。
- **零违例**：A、B、D、L、M、N、P、Q、R、T。
- **违例类型**：Fill Region、Fill Region to Slot Region、SMD Pad、SMD Pad to Via、Via。
- **性质**：E 的 pad-via + GND 未连通、K 的封装槽与 GND 填充接触，
  都是转换封装的内部几何，板级改铜改不动，需换封装或挖空连接器下方铺铜。

## 已做过的排除实验

铺铜净空 12/14/16/18/20/24、按网络单独加大、离线补线、客户端 API 补线、tombstone 清理、
同网叠孔合并（L/M 8→2）、冗余过孔删除（L/M 2→0）、同网槽孔避让（K 3→7，回滚）、
按坐标删/裁剪贴槽填充（K 3→5，回滚）。详见 `docs/PROGRESS.md` §3.19–§3.33。
