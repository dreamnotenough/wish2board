# 在 Trae 上验证两个模型（Agent 宿主记录）

赛规原文：「既可调用模型 API 独立构建应用，也可在国内外主流 Agent 平台上开展 Skill、Workflow、MCP 及硬件工具开发」，官方列出的平台里有 **Trae**。
这一页做的事：让 Trae 里的两个模型，对**同一句话、同一套字段规则**各产出一次契约，再用同一条命令校验——判分不看模型自评，看契约能不能过白名单。

样例固定为 `cases/A/wish.md`（锂电 + Type-C 的 555 呼吸灯，1 Hz，15 元），与 `agent/matrix/` 里 9 个模型用的是同一句。

## 前置

- Trae 已登录，工作区打开 `<repo>`
- 客户端不必启动（这一步只解析愿望，不出图）
- 目录：`cases/trae/`，每个模型一个文件

## 步骤（每个模型 2 分钟）

1. 在 Trae 里新建会话（`Ctrl+U` 打开 AI 面板），**在模型选择器里确认当前模型名**，把它记下来（要写进记录，例如 `glm-5.3-flash`、`deepseek-v4-pro`）。
2. 把下面这段整段粘进输入框，发送：

```text
你是一个硬件需求解析器。请只做一件事：把需求解析成 JSON 契约，不要改任何代码、不要运行构建。

1) 读 cases/A/wish.md
2) 读 agent/library.py 里 BLOCKS 的键名与 verify 状态（只允许用 verify 为 proven 的块）
3) 读 agent/contract.py 顶部的 FIELDS 与 validate()（这是字段白名单，多一个字段都不行）

输出一个 JSON 对象，字段严格限定为：
  name(字符串) / summary(字符串) / blocks(字符串数组) / frequency_hz(数字) /
  max_size_mm([宽,高] 数字数组) / budget_cny(数字) / layers(整数) / lock(字符串数组)

然后把这个 JSON 原样写入文件 cases/trae/<模型名>.json（只写 JSON，不要加注释、不要加 ``` 围栏）。
最后在对话里回复：模型名称、你写的文件路径、以及你对 blocks 的选择理由（一句话）。
```

3. 确认文件已生成：`cases/trae/<模型名>.json`
4. 换第二个模型，重复 1–3（文件名用第二个模型名）。

> 如果 Trae 的 Agent 模式要求确认命令，允许它写文件即可；不要让它执行 `pipeline.py`（那是 3 分钟的出图流程，本步不需要）。

## 校验（同一条命令，谁都能跑）

```bash
python agent/check_contract.py cases/trae/<模型名>.json --case A
```

预期输出（六项全 PASS）：

```
PASS  白名单字段        字段与取值全部合法
PASS  功能块覆盖        usb-c-sink, li-charger, timer-555, led-driver
PASS  只用已验证块       全部 proven
PASS  频率在预期区间      1.0 Hz（期望 0.9–1.1）
PASS  预算不超          15.0 元（上限 15）
PASS  层数匹配          2 层
结论      : 通过（可用于兼容性记录）
```

不通过时脚本会指出哪一项、缺什么，把输出贴进下面的记录表。

## 记录表（填完提交到本文件）

| 厂商 | 模型（含版本/标识） | 宿主 | 产出文件 | 校验结果 | 首答耗时 | 备注 |
| --- | --- | --- | --- | --- | --- | --- |
| 智谱 GLM | GLM-5.3-Flash（Trae 内置，0.08×） | Trae CN 3.4.24 / Agent 模式 / 自动审批 | `cases/trae/glm-5.3-flash.json` | **PASS** 6/6 | 16 s | 2026-12-07 实测 |
| DeepSeek | DeepSeek-V4.1-Flash（Trae 内置，0.06× 闲时） | 同上 | `cases/trae/deepseek-v4.1-flash.json` | **PASS** 6/6 | 5 s | 2026-12-07 实测 |

| 字节跳动 豆包 | Seed-2.1-Pro-0915（Trae 内置） | Trae CN 3.4.24 / Agent / 自动审批 | `cases/trae/doubao-seed-2.1-pro.json` | **PASS** 6/6 | 101.3 s | 2026-12-12 脚本化 |
| 阿里通义 | Qwen3.8-Max（Trae 内置，1.50×） | 同上 | `cases/trae/qwen3.8-max.json` | **PASS** 6/6 | 28.2 s | 2026-12-12 |
| MiniMax | MiniMax-M3（Trae 内置，0.26×） | 同上 | `cases/trae/minimax-m3.json` | **PASS** 6/6 | 47.2 s | 2026-12-12 |
| 月之暗面 Kimi | Kimi-K3（Trae 内置，1.83×） | 同上 | `cases/trae/kimi-k3.json` | **PASS** 6/6 | 18.2 s | 2026-12-12 |
| 智谱 GLM | GLM-5.3（Trae 内置，0.78×） | 同上 | `cases/trae/glm-5.3.json` | **PASS** 6/6 | 20.2 s | 2026-12-12 |

> 2026-12-12 这 5 条由 `tools/trae_multimodel.py` 自动跑：CDP 连 Trae（`--remote-debugging-port=9223`）→
> 新任务 → 模型选择器切到目标模型 → 粘贴同一句提示词 → 等 `cases/trae/<模型>.json` 落盘 → 计时。
> 日志：`cases/trae/run-log.json`。GLM-5.4 / Qwen4-Max / Kimi-K3.1-Pro 在当前账号显示 `restricted`，选择器不可点，未计入。

判定口径与 `agent/matrix/matrix.md` 完全一致：**同一作品版本 + 同一组测试样例 + 只统计实测通过**。

### 实测原始输出（两次都是同一句话、同一套字段）

```
$ python agent/check_contract.py cases/trae/glm-5.3-flash.json --case A
契约指纹  : 555-breathing-led / 1.0 Hz / 15.0 元 / 2 层
PASS  白名单字段 / 功能块覆盖 / 只用已验证块 / 频率在预期区间 / 预算不超 / 层数匹配
结论      : 通过（可用于兼容性记录）

$ python agent/check_contract.py cases/trae/deepseek-v4.1-flash.json --case A
契约指纹  : 555-breathing-led / 1.0 Hz / 15.0 元 / 2 层
结论      : 通过（可用于兼容性记录）
```

两份契约的 `blocks` 都是 `["usb-c-sink","li-charger","timer-555","led-driver"]`——不同厂商的模型在同一份库、同一套校验下给出一致的结构，这正是「兼容性」要证明的东西。

> 说明：第二次跑时提示词里写的文件名是 `deepseek-v4-pro.json`，但当时 Trae 实际选中的模型是 `DeepSeek-V4.1-Flash`（下拉里上一项），因此落盘后按真实模型改名，记录以模型名为准。要换别的模型，按本节步骤重跑即可，文件名跟模型名一致。

## 与 API 侧矩阵的关系

- API 侧（`python agent/matrix.py --case cases/A`）：9 模型 / 7 厂商 9/9 通过，证明「换模型结果一致」。
- 宿主侧（本页）：证明「在 Trae 这样的 Agent 宿主里同样能跑」，对应官方「Agent 宿主接入」那一条。
- 两边用的是同一份 `cases/A/wish.md` 与同一套字段白名单，数字不会互相打架。
