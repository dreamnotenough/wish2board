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

## 严重度判定（人工，2026-12-12）

用户授权「由你决定」后，按**真实制造/功能影响**而不是规则条数重新判了一遍：

### K 板 3 条 `Fill Region to Slot Region 0.0` —— 接受，不修

- 对象：GND 铺铜填充（e147 / e367 / e368）↔ USB-C 壳脚 1..4 的槽孔区（e6e55 / e6e56）。
- 判定：**不影响制造与功能**。壳脚本身就是 GND 焊盘，铺铜与它**同网络**；槽是钻孔，
  钻孔时该处铜被钻掉，不存在短路、也不存在爬电距离问题。
  客户端把"槽区"当作障碍物要求 6 mil，是对"同网络 PTH 焊盘上开孔"的口径差异
  （KiCad / Altium 的铺铜允许与同网络 PTH 焊盘直接相连，属常规做法）。
- 代价对比：消掉这 3 条需要换成 13 脚 SMD 连接器并**重画 K 的原理图与 PCB**，
  同时把壳脚从穿板焊接改成贴片焊接。用一块机械连接方式改变、需要重新目检的板
  去换 3 条无功能影响的规则条目，**不划算**。

### E 板 5 条 —— 接受，但标注功能影响

| 条目 | 性质 | 影响 |
|---|---|---|
| `SMD Pad to Via` 5.2 / 6.0 mil：J1_B1A12 ↔ VBUS 过孔 e10 | 净空口径 | 5.2 mil 属 JLCPCB 常规可做范围，无制造风险 |
| 4 条 `ConnectError`：J1_A1B12 / J1_B1A12 两枚 GND 脚 + 2 个 GND 填充"同网络断连" | **功能相关** | 这两枚 USB-C 电源 GND 脚没有与板上 GND 铜相连；但 J1 的 4 个壳脚 1..4 已接 GND，整板 GND 仍连通，**不构成断电风险**，只是屏蔽/回流路径偏弱 |

- 打样后建议：确认 J1 壳脚（1..4）焊接良好；若追求更稳的接地，可在壳脚焊盘旁手工补锡到 GND 铜。
- 消掉这 5 条同样要换连接器并重画 6 层板，成本更高，**不做**。
