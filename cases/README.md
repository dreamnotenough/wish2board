# 三个可运行案例

每个案例目录的结构一致：

| 文件 | 谁写的 | 作用 |
| --- | --- | --- |
| `wish.md` | 人 | 一句（或几句）愿望，纯自然语言 |
| `contract.json` | 解析器（模型） | 解析出的 `wish.json` 契约 + 每次尝试的时延/tokens/错误 |
| `design.json` | 组合器（确定性脚本） | 契约落成的具体设计（器件、网络、坐标、铜箔） |
| `diff.json` | 组合器 | 只对增量改版：改了什么、`lock` 逐项比对结果 |
| `refusal.json` | 判定器 | 只对拒单：理由与替代方案 |
| `report.json` | 验收器 | 汇总生成、两次 DRC、导出、截图的结果与原始文件路径 |
| `out/` | 客户端 + skill | `.eprj3` 工程、Gerber、BOM、截图、`build.log`、两份 DRC JSON |

跑法：

```bash
export LCEDA_PRO_CLI="D:/lceda-pro/lceda-pro.exe"
python agent/pipeline.py --case cases/A --model "Qwen3.8-Flash (0.52x)"
```

## A 合规愿望（主路径）

需求：锂电供电、Type-C 充电的 555 呼吸灯，1 Hz，板子别太大，成本 15 元以内。

实测（2026-12-05）：

- 契约：4 个功能块，`frequency_hz=1.0`，`budget_cny=15`，`max_size_mm=[60,40]`
- 生成：18 器件、52 焊盘，`netcheck: OK — schematic ↔ PCB netlists match (52 pins)`，`validate: 0 errors`
- 本地 DRC（6 mil）：**0 error / 2 warning / score 94**（warning 是「无铺铜」与两个 NC 焊盘）
- 客户端 DRC：`JLCPCB Capability(Two Layers Board)` **passed = true**
- 导出：Gerber 14 文件 23,032 B；BOM 7,228 B

## B 增量改版（案例 A 的后续）

需求：频率降到 0.5 Hz、在定时器输出加测试点；板框和器件位置不许动。

实测：

- 契约里 `lock = ["board_outline","mount_holes","part_placement"]`
- 组合器改动两处：`C5 4.7uF → 10uF`（频率 1 Hz → 0.5 Hz，按 `f = 1.44/((R5+2R6)C)` 算）、新增 `TP1` 并**把焊盘贴到已有 OUT 铜箔上**（否则客户端 DRC 会报「OUT 未连接」）
- 网表 53 pins；本地 DRC 0 error；客户端 DRC passed=true；Gerber 23,248 B
- `lock` 校验：板框未动、器件位置未动、引脚映射未改；`mount_holes` 因本设计无安装孔，标注跳过

这一条是「保留已锁定约束」的证据：改的是频率与测试点，板框和布局一个没碰。

## C 不可行愿望（负例）

需求：5 元以内做 4 层板，带 USB PD 100W 输出，再带 3.3V 降压。

实测：

- 解析出 `blocks = ["pd-sink","dc-dc"]`，判定器给出 4 条理由：
  `NOT_IMPLEMENTED`（两块只是登记）、`INCOMPLETE_CHAIN`（缺四块已验证链路）、`LAYERS`（只出 2 层）、`BUDGET`（12 元起）
- 3 条替代：去掉 PD/降压只做已验证链路；改 2 层；预算放到 15 元
- **不生成工程**，12.4 s 给出结论

负例的价值不是"能拒绝"，而是拒绝时能说清边界在哪、怎么改能过。
