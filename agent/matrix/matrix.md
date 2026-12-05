# 多模型实测矩阵（A）

样例：`cases\A/wish.md`；判定：解析出的契约必须通过 `agent/contract.py` 校验。

| 厂商 | 模型（含版本） | 解析 | 首答时延 | tokens | 结论 |
| --- | --- | --- | --- | --- | --- |
| 阿里通义（DashScope 兼容口） | `Qwen3.8-Flash (0.52x)` | PASS | 4.44s | 1632 | 契约合格 |
| 阿里通义（DashScope 兼容口） | `Qwen3.8-Max (4.80x)` | PASS | 11.49s | 1690 | 契约合格 |
| 智谱 GLM | `GLM-5.3-Flash (0.32x)` | PASS | 4.9s | 1411 | 契约合格 |
| 智谱 GLM | `GLM-5.3 (3.20x)` | PASS | 5.45s | 1552 | 契约合格 |
| 月之暗面 Kimi | `Kimi-K2.7 (2.60x)` | PASS | 2.82s | 1382 | 契约合格 |
| DeepSeek | `Deepseek-V4-Pro (3.60x)` | PASS | 7.7s | 1914 | 契约合格 |
| MiniMax | `MiniMax-M3 (1.84x)` | PASS | 2.32s | 1497 | 契约合格 |
| 小米 Mimo | `Mimo-V2.6-Pro (1.20x)` | PASS | 8.03s | 1343 | 契约合格 |
| Prime | `Prime-Sol (2.00x)` | PASS | 3.99s | 1345 | 契约合格 |

通过 9/9。
