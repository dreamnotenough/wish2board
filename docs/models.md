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

## 模型清单（当前通道可用）

DeepSeek-V4.1-Flash、Deepseek-V4-Pro、GLM-5.3、GLM-5.3-Flash、GLM-5.3-FlashX、Kimi-K2.7、Kimi-K3、Mimo-V2.6-Flash、Mimo-V2.6-Pro、MiniMax-M3、MiniMax-M3.1-Flash-Preview、Prime-Astra、Prime-Sol、Prime-Terra、Qwen3.8-Flash、Qwen3.8-Max。
