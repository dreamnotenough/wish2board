# 多模型矩阵：同一份愿望，逐家留证

赛事规则：每家厂商至少验证 1 次、每家只计一次、同作品版本 + 同测试样例，须注明模型名与版本、测试样例、预期结果、运行命令；实测通过的家数越多加分越多。

## 通道

本项目统一走 **OpenAI 兼容适配层**：只换 `base_url` / `model` / `api_key`，业务代码不变。

- 开发期：DSH 自带的"宝猫 API"通道（`https://open-ai.baomiao.cn/v1`，密钥取环境变量 `BAOMIAO_API_KEY`），一个 key 覆盖 16 个模型。
- 验收期：至少 3 家改成厂商官方端点直连，避免"只测了中转"的质疑。

## 记录格式（`matrix.csv`）

| 字段 | 说明 |
| --- | --- |
| vendor | 厂商（DeepSeek / 智谱 / 月之暗面 / 小米 / MiniMax / 通义 / Prime…） |
| model_id | 模型名与版本，如 `DeepSeek-V4.1-Flash` |
| endpoint | 实际 base_url（中转或官方） |
| case | 案例编号 A/B/C |
| pass_items / total_items | 通过项 / 总项（契约验收表逐项打勾） |
| latency_s | 端到端秒数 |
| cost_est | 估算成本（token × 单价） |
| log | 原始 JSON 日志路径（脱敏后入库） |

## 判定

一条案例算"通过"必须同时满足：生成的 .eprj3 能打开、netcheck 一致、DRC 0 error、BOM 无缺料、契约验收项全过。任何一项不过记失败并写明失败点，不当作"部分通过"美化。

## 本轮实测结果（2026-12-05，案例 A，同一愿望同一校验）

| 厂商 | 模型（含版本） | 首答时延 | tokens | 结论 |
| --- | --- | --- | --- | --- |
| 阿里通义 | `Qwen3.8-Flash (0.52x)` | 4.4 s | 1,632 | PASS |
| 阿里通义 | `Qwen3.8-Max (4.80x)` | 11.5 s | 1,690 | PASS |
| 智谱 GLM | `GLM-5.3-Flash (0.32x)` | 4.9 s | 1,411 | PASS |
| 智谱 GLM | `GLM-5.3 (3.20x)` | 5.5 s | 1,552 | PASS |
| 月之暗面 Kimi | `Kimi-K2.7 (2.60x)` | 2.8 s | 1,382 | PASS |
| DeepSeek | `Deepseek-V4-Pro (3.60x)` | 7.7 s | 1,914 | PASS |
| MiniMax | `MiniMax-M3 (1.84x)` | 2.3 s | 1,497 | PASS |
| 小米 Mimo | `Mimo-V2.6-Pro (1.20x)` | 8.0 s | 1,343 | PASS |
| Prime | `Prime-Sol (2.00x)` | 4.0 s | 1,345 | PASS |

9 个模型 / 7 家厂商 9/9 通过。

**一个坑**：本通道的模型 id 必须带倍率后缀（如 `Qwen3.8-Flash (0.52x)`），去掉后缀会返回 `503 无可用路由`。

## 模型清单（当前通道可用）

DeepSeek-V4.1-Flash、Deepseek-V4-Pro、GLM-5.3、GLM-5.3-Flash、GLM-5.3-FlashX、Kimi-K2.7、Kimi-K3、Mimo-V2.6-Flash、Mimo-V2.6-Pro、MiniMax-M3、MiniMax-M3.1-Flash-Preview、Prime-Astra、Prime-Sol、Prime-Terra、Qwen3.8-Flash、Qwen3.8-Max。

## 宿主侧（Agent 平台）验证

除了直接调 API，官方也认「在 Agent 宿主里跑」。本项目在 **Trae CN 3.4.24**（Agent 模式、自动审批）里对同一句
`cases/A/wish.md` 各跑一次，产出契约文件后用同一条命令校验：

| 厂商 | 模型 | 宿主 | 首答耗时 | 校验 |
| --- | --- | --- | --- | --- |
| 智谱 GLM | `GLM-5.3-Flash` | Trae | 16 s | `check_contract.py` 6/6 PASS |
| DeepSeek | `DeepSeek-V4.1-Flash` | Trae | 5 s | 6/6 PASS |
| 字节跳动 豆包 | `Seed-2.1-Pro-0915` | Trae | 101.3 s | 6/6 PASS |
| 阿里通义 | `Qwen3.8-Max` | Trae | 28.2 s | 6/6 PASS |
| MiniMax | `MiniMax-M3` | Trae | 47.2 s | 6/6 PASS |
| 月之暗面 Kimi | `Kimi-K3` | Trae | 18.2 s | 6/6 PASS |
| 智谱 GLM | `GLM-5.3` | Trae | 20.2 s | 6/6 PASS |

**6 家厂商 / 7 个模型，宿主侧 7/7 通过**。2026-12-12 的 5 条由 `tools/trae_multimodel.py` 脚本化完成
（CDP 驱动 Trae 切模型 → 同一句提示词 → 等契约文件落盘 → 计时），日志在 `cases/trae/run-log.json`。
两条记录的文件在 `cases/trae/`，复跑步骤见 [`trae-validation.md`](trae-validation.md)。判定口径与本页 API 侧完全一致——**换宿主不换判定**。
