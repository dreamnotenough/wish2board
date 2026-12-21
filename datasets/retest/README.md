# 同题复测 · 2026 年 12 月 21 日

本次只考察需求能否转换为约定的 JSON。每题同时核对模块集合、频率、预算、层数和锁定项。三题都匹配才标记该轮通过。点击得分可读原始正文。空文件表示未返回正文。

| 模型与版本 | JSON 模式预试 | 数组模式 | 补充约定后 |
|---|---|---|---|
| deepseek-r1:8b · 6995872bfe4c | [无正文](trials/deepseek-r1.txt) | [无正文](arrays/deepseek-r1.txt) | [无正文](guided/deepseek-r1.txt) |
| gemma3:4b · a2af6cc3eb7f | [格式不符](trials/gemma3.txt) | [0/3](arrays/gemma3.txt) | [1/3](guided/gemma3.txt) |
| glm4:9b · 5b699761eca5 | [格式不符](trials/glm4.txt) | [2/3](arrays/glm4.txt) | [2/3](guided/glm4.txt) |
| ministral-3:8b · 1922accd5827 | [格式不符](trials/ministral-3.txt) | [1/3](arrays/ministral-3.txt) | [2/3](guided/ministral-3.txt) |
| qwen3.5:9b-q4_K_M · 56671c2ab938 | [格式不符](trials/qwen3.5.txt) | [1/3](arrays/qwen3.5.txt) | [3/3](guided/qwen3.5.txt) |
| qwen3:8b · 500a1f067a9f | [格式不符](trials/qwen3.txt) | [1/3](arrays/qwen3.txt) | [1/3](guided/qwen3.txt) |
| WorkBuddy · MiniMax-M4-Highspeed | 未运行 | [3/3](minimax.json) | [3/3](minimax-guided.txt) |
| TRAE CN · Seed-2.2-Turbo | 未运行 | [3/3](seed22.json) | [3/3](seed22-guided.txt) |
| DeepSeek Harness · DeepSeek-V4.1-Flash High | 未运行 | [2/3](dsh-high.json) | [3/3](dsh-high-guided.json) |

## 复现与限制

从仓库根目录运行 `python agent/retest.py`。离线回放按 [判定脚本](../../agent/host_review.py) 核对并与本表比较，不消耗模型额度。原始要求见[三道题](../hosts/prompt.txt)，补充约定见[完整输入](guided.txt)。

本地通过 Ollama 的 /api/chat 依次运行。模型完整摘要、版本、时间、终止原因与输入摘要记录在每份同名 .meta 文件。预试指定 JSON 格式，可能诱导模型返回对象而非要求的数组。第二轮和补充轮指定数组结构，元素为对象，无答案字段提示，温度 0，种子 42，输出上限 1800。预试上限 3000。Qwen 及 DeepSeek R1 请求关闭思考。未提取隐藏推理。

WorkBuddy、TRAE CN 与 DeepSeek Harness 各在两个新会话分别粘贴原题、补充约定后的完整题目，未强制结构化输出。名称取自界面，不掌握后台固定快照。其原题结果列在数组模式栏便于对照。执行环境不同，不按分数做厂商排名。

只有补充约定后通过的结果不可当作首轮通过。答题成功不等于能独立生成整板、通过打样或达到测量精度。
