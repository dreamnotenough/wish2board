# 多模型实测矩阵（A）

样例：`cases\A/wish.md`；判定：解析出的契约必须通过 `agent/contract.py` 校验。

| 厂商 | 模型（含版本） | 解析 | 首答时延 | tokens | 结论 |
| --- | --- | --- | --- | --- | --- |
| 阿里通义（DashScope 兼容口） | `Qwen3.8-Flash (0.52x)` | PASS | 4.1s | 1664 | 契约合格 |
| 智谱 GLM | `GLM-5.3-Flash (0.32x)` | PASS | 6.8s | 1549 | 契约合格 |
| 月之暗面 Kimi | `Kimi-K2.7 (2.60x)` | PASS | 2.39s | 1383 | 契约合格 |
| DeepSeek | `Deepseek-V4-Pro (3.60x)` | PASS | 7.2s | 1960 | 契约合格 |

通过 4/4。
