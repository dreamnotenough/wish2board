# 多模型实测矩阵（A）

样例：`cases\A/wish.md`；判定：解析出的契约必须通过 `agent/contract.py` 校验。

| 厂商 | 模型（含版本） | 解析 | 首答时延 | tokens | 结论 |
| --- | --- | --- | --- | --- | --- |
| MiniMax | `MiniMax-M4 (2.00x)` | FAIL | - | - | 不通过：HTTP 401 Unauthorized: {"error":{"message":"该令牌额度已用尽 (reques |
| MiniMax | `MiniMax-M3.1-Flash (1.84x)` | FAIL | - | - | 不通过：HTTP 401 Unauthorized: {"error":{"message":"该令牌额度已用尽 (reques |
| 小米 Mimo | `Mimo-V2.6-Flash (0.40x)` | FAIL | - | - | 不通过：HTTP 401 Unauthorized: {"error":{"message":"该令牌额度已用尽 (reques |
| 智谱 GLM | `GLM-5.4 (3.20x)` | FAIL | - | - | 不通过：HTTP 401 Unauthorized: {"error":{"message":"该令牌额度已用尽 (reques |
| 阿里通义（DashScope 兼容口） | `Qwen4-Max (4.00x)` | FAIL | - | - | 不通过：HTTP 401 Unauthorized: {"error":{"message":"该令牌额度已用尽 (reques |
| DeepSeek | `DeepSeek-V4.1-Flash 1017(1.20x)` | FAIL | - | - | 不通过：HTTP 401 Unauthorized: {"error":{"message":"该令牌额度已用尽 (reques |

通过 0/6。
