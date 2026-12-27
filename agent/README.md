# agent —— WishBoard 本体

## 桌面版入口

从仓库根目录运行 `python agent/studio.py`，安装与测试见[桌面版手册](../docs/desktop/)。原工程改版、三路信号板、沙漏显示板和主控派生都在此入口。下文记录命令行版本的生成逻辑。

一条链路：**愿望 → 契约 → 判定 → 组合 → 生成 → 双道 DRC → 制造文件**。
模型只负责第一步（翻译），后面每一步都是确定性代码，所以同一份愿望换模型跑，结论一致。

```
wish.md ──parse──► contract.json ──check_feasible──► refusal.json（不行就到此为止）
                         │
                         └──compose──► design.json ──verify──► report.json
                                        + diff.json              └─ out/（工程、Gerber、BOM、截图、日志）
```

## 模块

| 文件 | 职责 | 关键点 |
| --- | --- | --- |
| `contract.py` | 契约字段白名单 + 校验 | 多一个字段也算不合格；错误能定位到字段 |
| `parse.py` | 愿望 → 契约 | 不合格把错误回传模型重试一次；每次尝试的时延/tokens 都记录 |
| `library.py` | 功能块库 | `proven` / `draft` / `planned` 三档，只有 proven 敢承诺出图 |
| `compose.py` | 可行性判定 + 契约 → design.json | 拒单给理由+替代；改版做 `lock` 逐项比对 |
| `verify.py` | 生成 → 本地 DRC → 客户端 DRC → 导出 → 截图 | 每步留原始输出，`report.json` 只汇总不编数字 |
| `pipeline.py` | 一条命令跑完案例 | `--skip-llm` 复用已有契约，便于回归 |
| `matrix.py` | 多模型兼容矩阵 | 同一愿望 × 多家模型，判定＝契约校验通过 |
| `llm.py` | 最小 OpenAI 兼容客户端 | key 从环境变量或 DSH 凭据文件读，绝不进仓库 |
| `tools/drc.js` | 编辑器内跑嘉立创 DRC | 规则集 `JLCPCB Capability(Two Layers Board)` |
| `tools/export.js` | 编辑器内导出 Gerber/BOM | 返回 base64，由 Python 落盘（CLI 不能弹保存框） |

## 契约长什么样

```json
{
  "name": "锂电呼吸灯",
  "summary": "锂电池供电、Type-C 充电的 555 呼吸灯板",
  "blocks": ["usb-c-sink", "li-charger", "timer-555", "led-driver"],
  "outputs": [{"id": "LED1", "kind": "led", "behavior": "breathing"}],
  "frequency_hz": 1.0,
  "max_size_mm": [60, 40],
  "budget_cny": 15,
  "layers": 2,
  "lock": [],
  "changes": []
}
```

改动只允许两种原子操作：

```json
{"op": "set", "target": "C5", "field": "value", "value": "10uF"}
{"op": "add_part", "id": "TP1", "symbol": "TEST_POINT", "footprint": "TP0.5", "value": "TP",
 "pins": {"1": "OUT"}, "sch_place": [900, 700, 0]}
```

`add_part` 若不指定 PCB 位置，组合器会**把焊盘贴到同网络已有铜箔上**——否则客户端 DRC 会报「该网络未连接」。

## 判定规则（决定拒单）

| 规则 | 触发条件 | 后果 |
| --- | --- | --- |
| `UNSUPPORTED_BLOCK` | 请求了库里没有的块 | 拒单 |
| `NOT_IMPLEMENTED` | 请求了 `planned` 的块（PD、DC-DC） | 拒单 |
| `INCOMPLETE_CHAIN` | 缺四块已验证链路中的任一块 | 拒单 |
| `LAYERS` | 层数不是 1/2 | 拒单 |
| `BUDGET` | 预算 < 12 元 | 拒单 |
| `SIZE` | 板框小于 54.6 × 31.8 mm（现有布局占用） | 拒单 |
| `FREQUENCY` | 超出 0.15–5 Hz（0603 电容可实现区间） | 拒单 |

拒单会给 3 条具体改写建议，不给"无法完成"四个字了事。

## 锁定约束

`lock` 支持四项：`board_outline`（板框尺寸）、`mount_holes`（安装孔；设计没声明 `pcb.mounts` 时标注跳过）、`pin_mapping`（器件引脚/网络）、`part_placement`（器件坐标）。比对快照在改版前后各取一次，任一不一致即 `lock-violated` 并中止。

## 运行

```bash
export LCEDA_PRO_CLI="D:/lceda-pro/lceda-pro.exe"
export EASYEDA_SKILL="D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3"
export BAOMIAO_API_KEY="..."        # 或让 llm.py 读 DSH 凭据文件

python agent/pipeline.py --case cases/A --model "Qwen3.8-Flash (0.52x)"
python agent/matrix.py  --case cases/A
```

## 诚实边界

- 只有一条功能块链路跑通（555 呼吸灯 18 器件），其余块是登记；
- 不做自动布线，铜箔来自已验证布局与本案例的少量改版；
- 铺铜区域能建但填充不进文件，`D006` 会如实报 warning；
- 客户端 DRC 通过 ≠ 本地更严口径也通过，两边结果都写在报告里。
