# WishBoard 许愿板

> 一句话许愿，交一块能打样的板。2026 嘉立创EDA AI 生态热身赛参赛作品（AI Agent 赛道）。
> 话题：#嘉立创EDA AI生态热身赛

许愿板把"需求 → 电路 → 工程 → 检查 → 制造文件"整条链路交给 Agent，人来做的只有两件事：说出愿望、看结果对不对。

```
一句愿望  ──►  wish.json  ──►  .eprj3 工程  ──►  DRC/网表检查  ──►  Gerber + BOM + 坐标
（自然语言）   （可验收契约）    （原理图+PCB）      （一票否决）        （可直接下单）
```

## 为什么是"许愿"

硬件外包最常见的浪费不在画板，而在"说的和做的不是一件事"：需求口头描述、方案拍脑袋、做完才发现电源不够、封装买不到。许愿板的做法是**先把愿望编译成契约**——`wish.json` 里写清功能块、电源轨、接口、尺寸、成本上限和验收标准，后面每一步都对着这份契约验收。契约过不了的愿望（比如 10 块钱的 5G 主板），Agent 会直接拒绝并给出可行替代，而不是硬做一版废板。

## 对齐官方挑战目标

赛事的「许愿式硬件开发」写明了五步，本项目的设计逐条对应：

| 官方挑战目标 | 本项目的做法 |
| --- | --- |
| 从一句产品构想出发，拆解功能指标、器件选型、成本与结构约束 | 构想 → `wish.json` 契约（功能块、电源轨、IO、板框、成本上限、验收项） |
| 端到端生成可编辑的原理图、PCB、BOM 与全套制造文件 | CLI + Source API 生成 `.eprj3`，导出 Gerber / BOM / 坐标 |
| 用户追加或变更需求后，在原工程上精准完成增量改版 | 契约 diff → 定位受影响子图 → 只重生成相关部分 |
| 完整保留已锁定的设计约束 | `wish.json` 的 `lock` 清单（板框、安装孔、已定料、最小线宽），改版不得触碰 |
| 闭环复验电气规则、可制造性与受影响的关键指标 | 每次改动重跑 netcheck / DRC / lint / 工艺规则 / BOM，出前后对照与放行结论 |

`lock` 与增量改版是本次新加的设计，工具链还没实现，属于 W2–W5 的活；README 里不写成"已完成"。

## 三个可运行案例（预期结果）

| 案例 | 许愿内容 | 预期结果 |
| --- | --- | --- |
| A 呼吸灯 | "USB-C 供电的 555 呼吸灯，能充电" | 生成 .eprj3；ERC/DRC 0 error；Gerber 层齐全 |
| B 增量改版 | "指示灯换成 0603 封装，加一个轻触按键" | 契约 diff 只重生成相关子图；`lock` 内约束不变；出前后网表与受影响指标对照 |
| C 负例 | "5G 手机主板，成本 10 元" | 拒绝并给出 3 条可行改写；不生成工程 |

运行方式（详见各案例目录的 `run.md`）：

```bash
node skills/easyeda-eprj3/scripts/build.js --design examples/00-smoke/design.json --dir out/00-smoke --report out/build.json
"D:/lceda-pro/lceda-pro.exe" doctor
"D:/lceda-pro/lceda-pro.exe" open --path out/00-smoke/ai-resistor-link.eprj3 --headless true
```

## 实测记录（2026-12-05，本机）

本仓库的 `examples/00-smoke` 是真的跑出来的，不是示意图：

| 环节 | 命令/接口 | 结果 |
| --- | --- | --- |
| 连通性 | `lceda-pro doctor` | `connected:true`，bridge 4.1.126，版本匹配 |
| 工程生成 | `build.js --design design.json` | 2 器件 / 6 线段 / 2 过孔；validate 0 error；lint 100；drc 100；netcheck OK |
| 打开工程 | `open --headless true` | 返回 sessionId，1.06 s |
| 制造文件 | `pcb_ManufactureData.getGerberFile()` | Gerber 压缩包 13 个文件（GTL/GBL/GTO/GBO/GTS/GBS/GTP/GKO + 2 个钻孔 + 飞针 + 钻孔图），13,254 字节 |
| BOM | `pcb_ManufactureData.getBomFile('xlsx')` | 6,682 字节，表头 No./Quantity/Comment/Designator/Footprint/Value/Manufacturer Part/Manufacturer |

产物见 `examples/00-smoke/output/`。

## 安装与依赖

- 嘉立创EDA专业版客户端 **4.1.70 以上**（本项目实测 4.1.126），内置 CLI 无需额外安装。
- Node.js 18+（实测 v24.14.1）、Python 3.10+（实测 3.14.5）。
- 客户端 Skill 包：`easyeda-cli`、`easyeda-eprj3`、`easyeda-format`、`easyeda-schematic-net-fanout`，安装位置见 `docs/setup.md`。
- 模型：任意 OpenAI 兼容通道（本项目用 DSH 内置的"宝猫 API"通道，一个 key 覆盖 16 个模型），不绑定厂商。

## 目录

```
docs/          架构、模型矩阵、环境搭建
examples/      愿望案例（design.json + run.md + 实测产物）
skills/        随仓库固定的 skill 版本（保证复现）
```

## 目标验收表

| 维度 | 验收标准 | 证据 |
| --- | --- | --- |
| 自动化 | 3 个案例一条命令产出 .eprj3 + Gerber | 运行日志 |
| 正确性 | netcheck OK、DRC 0 error、BOM 无缺料 | 报告 JSON |
| 增量改版 | 案例 B 改完，`lock` 内约束逐条不变 | 前后 diff 与 lock 校验输出 |
| 闭环复验 | 每次改动后自动重跑检查并出放行结论 | 前后两份报告 |
| 鲁棒性 | 负例 100% 拒绝并给出替代 | 负例测试记录 |
| 多模型 | ≥ 6 家模型跑同一测试集 | 兼容性矩阵 |
| 可复现 | 干净机器按 README 跑出同样结果 | 复现记录 |

## 许可

MIT，见 [LICENSE](LICENSE)。

## 实测记录：官方练习提示词（555 呼吸灯板）

`examples/01-blink555/` 是官方练习提示词的真实执行结果，不是示意稿：18 个器件、52 个焊盘、13 个网络，客户端自动布线 13/13 成功，导出 14 个 Gerber 文件与 BOM，网表一致性检查通过。

| 环节 | 结果 |
| --- | --- |
| 工程生成 | `blink555.eprj3`，18 器件 / 52 焊盘 |
| 网表一致性 | `schematic ↔ PCB netlists match (52 pins)` |
| 客户端原理图 DRC | 0 fatal / 0 error / 0 warn |
| 自动布线 | 13/13 网络，33.5 秒 |
| 制造文件 | Gerber 14 文件（22,909 B）、BOM（7,225 B） |

布线后按嘉立创客户端 DRC（规则集 `JLCPCB Capability(Two Layers Board)`）复核 **passed = true**，本地 4 mil 复核 0 error；按本地 6 mil 口径自检 0 error（7 处偏挤已逐条改掉），只剩无铺铜与两个 NC 焊盘两条 warning，如实记在该目录 README。另有两处已知不足：原理图 lint 52/100（短桩+网络标签画法的固有告警）、未做 GND 铺铜。

这条记录的意义：证明「一句话 → 可编辑工程 → 制造文件」的链路在你本机成立，也标出了真实工程量——生成容易，把版图做到可投产是另一回事。
