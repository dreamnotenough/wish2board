# 2026-12-13 多模型复验

原始代码基线为 fdffde3。测试输入为“做一块锂电池供电、Type-C 充电的 555 呼吸灯板，板子别太大，成本控制在 15 元以内”。预期识别 USB-C 取电、锂电充电、555 定时、LED 驱动，预算 15 元。校验程序检查契约结构，未核算采购价格。

| 厂商 | Ollama 标签 | 本机模型 ID 前缀 | 首次调用秒数 |
|---|---|---|---:|
| Mistral AI | ministral-3:8b | 1922accd5827 | 21.68 |
| 阿里 | qwen3.5:9b-q4_K_M | 56671c2ab938 | 23.28 |
| DeepSeek | deepseek-r1:8b | 6995872bfe4c | 49.13 |
| 智谱 | glm4:9b | 5b699761eca5 | 12.21 |
| 阿里 | qwen3:8b | 500a1f067a9f | 19.43 |
| Google | gemma3:4b | a2af6cc3eb7f | 10.81 |

[六次本地调用](../datasets/local-recheck.csv)均首次通过，五家厂商。日志保留了四个功能块的数量、1 Hz 和 15 元，未留每个块的原始名称。复现时在仓库根目录执行以下命令。

~~~powershell
python agent/matrix_local.py --models ministral-3:8b,qwen3.5:9b-q4_K_M,deepseek-r1:8b,glm4:9b,qwen3:8b,gemma3:4b --out datasets/local-repeat.csv
~~~

OpenAI Codex 在当前工作区解析相同输入，生成[契约](../datasets/codex-case-a.json)，并实际修改六层板、运行检查和导出。会话可见历史上下文，未独立调用 OpenAI API，不计入上述五家盲测统计。复核已保存的契约可执行以下命令。

~~~powershell
python -c "import json,sys;sys.path.insert(0,'agent');from contract import validate;print(validate(json.load(open('datasets/codex-case-a.json',encoding='utf8'))['contract']))"
~~~

预期输出为空列表。上述验证只涵盖需求解析，不能证明各模型都能独立完成电路设计。
## 第二轮新题

这次不使用提示词里已有的测试句。输入为“我需要一块四层的小板，外形别超过 50 mm × 35 mm，预算 23 元。用 USB-C 给一节锂电池充电，靠电池带动 555 定时器和 LED，灯光每两秒呼吸一次。”

| 模型 | 六项符合 | 额外观察 |
|---|---|---|
| [Ministral 3 8B](../datasets/unseen/ministral-3-8b.json) | 6/6 | 通过 |
| [Qwen 3.5 9B](../datasets/unseen/qwen3.5-9b-q4_K_M.json) | 6/6 | 通过 |
| [DeepSeek R1 8B](../datasets/unseen/deepseek-r1-8b.json) | 6/6 | 另加了板框及安装孔锁定 |
| [GLM-4 9B](../datasets/unseen/glm4-9b.json) | 6/6 | 通过 |
| [Qwen 3 8B](../datasets/unseen/qwen3-8b.json) | 5/6 | 增加了未要求的测试点和改版操作 |
| [Gemma 3 4B](../datasets/unseen/gemma3-4b.json) | 5/6 | 将 2 秒周期写成 2 Hz，正确为 0.5 Hz，后续频率校验未通过 |

六项依次为功能块集合、外形上限、层数、预算、频率、LED 行为。4/6 个模型六项全部符合。若还要求没有额外锁定和改版，仅 3/6 符合。每个模型只有一份样本，不能据此排名。第一轮与提示示例同句，只能说明能按格式返回，视频中六次结构通过指的是第一轮。

~~~powershell
python agent/recheck_unseen.py scratch/repeat
~~~

此命令需要本地 Ollama 已安装表中六款模型。保留最终契约、尝试记录与检查结果，不上送其他云端服务。
