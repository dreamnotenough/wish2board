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

## 三个可运行案例（预期结果）

| 案例 | 许愿内容 | 预期结果 |
| --- | --- | --- |
| A 呼吸灯 | "USB-C 供电的 555 呼吸灯，能充电" | 生成 .eprj3；ERC/DRC 0 error；Gerber 层齐全 |
| B 传感器接口板 | "3.3V LDO + I2C 传感器座，2 层，30×20mm 内" | 生成 .eprj3；电源轨校验通过；BOM 无缺料 |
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
| 鲁棒性 | 负例 100% 拒绝并给出替代 | 负例测试记录 |
| 多模型 | ≥ 6 家模型跑同一测试集 | 兼容性矩阵 |
| 可复现 | 干净机器按 README 跑出同样结果 | 复现记录 |

## 许可

MIT，见 [LICENSE](LICENSE)。
