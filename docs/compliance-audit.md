> **历史资料。** 下方的数字、视频地址和发布步骤仅适用于早期版本。当前请使用[参赛演示](https://dreamnotenough.github.io/wish2board/)、[提交前核对](submit-checklist.md)和[视频简介](demo/upload-copy.md)。正式话题为 `#嘉立创EDA AI生态热身赛`。

# 赛规逐条对照（2026-12-07 复核）

来源：<https://oshwhub.com/activities/ai-hardware-tool-ecosystem> 的「作品提交要求」「参赛须知」「模型接入与兼容性」三块。
结论：**交付物层面已齐，缺口只有视频与提交动作**；但有三处「评审会盯」的地方需要补强，列在本页最后。

## 一、作品提交要求

| # | 官方要求（原意） | 本项目的证据 | 状态 |
| --- | --- | --- | --- |
| 1 | GitHub 公开仓库，公开源码与开发记录 | `https://github.com/dreamnotenough/wish2board`，`public:true`，默认分支 `main` | ✅ |
| 2 | 中文 README + 目标验收表 | `README.md` 含「目标验收表」8 行；三案例结果表、已知限制、安装步骤 | ✅ 补齐于 2026-12-07 |
| 3 | 从启动起真实、连续 Commit / PR，不得临近截止一次性上传 | 33 次提交（`git rev-list --count HEAD`，截至 2026-12-07）：`3898f45`（12-05 骨架）→ … → `daf956c`（Trae 双模型实测）；每天都有提交 | ✅ |
| 4 | 仓库含**至少 3 个可运行测试案例** | `cases/A`（合规生成）、`cases/B`（增量改版）、`cases/C`（拒单），每个都有 `wish.md`、`report.json`、`out/` 产物 | ✅ |
| 5 | README 写明安装步骤 | 新增「安装步骤（干净机器照这个走）」6 步：clone → Python → 客户端 docter → 4 个 Skill → 环境变量 → `selftest.py` | ✅ 补齐于 2026-12-07 |
| 6 | README 写明运行命令 | 「一句话跑一个案例」4 条命令 + 每个案例一条完整命令 | ✅ |
| 7 | README 写明各案例预期结果 | 新增「三个案例的预期结果」表：A 52 pins/0 error/passed/14 Gerber；B diff 两项/53 pins/lock 0 违规；C 4 理由+3 替代且不生成工程 | ✅ 补齐于 2026-12-07 |
| 8 | 项目演示视频，评审期间可看，展示真实输入、操作、异常处理、完成情况 | **已渲染** `docs/demo/wish2board-demo.mp4`（1920×1080、4:23.8、24.7 MB，`python tools/make_voiced_video.py --voice edge:zh-CN-XiaoxiaoNeural` 一条命令重建），画面数字全部取自 `cases/*/report.json`；仍缺「上传到平台拿链接」这一步 | ✅ 文件已就绪 / ⬜ 待上传 |
| 9 | README 与视频话题保留 `#嘉立创EDA AI生态热身赛 #嘉立创EDA CLI API AI硬件开发工具生态热身赛` | README 首屏第 8 行有；视频简介模板在 `docs/submission-copy.md` | ✅（视频侧录完要带上） |

## 二、模型接入与兼容性（兼容性加分）

| # | 官方要求（原意） | 本项目的证据 | 状态 |
| --- | --- | --- | --- |
| 1 | 至少验证一家厂商；每家注明模型名称及版本 | `agent/matrix/matrix.md`（9 API / 7 厂商）+ `docs/models.md`（宿主 7 个）+ `datasets/local-models.csv`（本地 6 个），总计 22 个模型，逐行含厂商、模型 id（带倍率后缀即版本标识）、时延、tokens | ✅ 超出要求 |
| 2 | 附测试样例、预期结果及运行命令 | `cases/A/wish.md`（样例）+ `docs/models.md`（预期与判定）+ `python agent/matrix.py --case cases/A`（命令） | ✅ |
| 3 | 同一作品版本 + 同一组测试样例，只统计实测通过的厂商，同一家只计一次 | 同一解析器、同一校验、同一 `wish.md`；矩阵按厂商去重计数 | ✅ |
| 4 | 支持云端 API / Agent 宿主 / 本地模型接入 | 主路径是 OpenAI 兼容云端 API；Trae 宿主内已补两个模型的实测记录（`cases/trae/`） | ✅ |
| 5 | 实测通过的厂商越多，加分越多 | 7 家：阿里通义、智谱 GLM、月之暗面 Kimi、DeepSeek、MiniMax、小米 Mimo、Prime | ✅ |

> **关于「官方端点直连」**：目前全部记录走 OpenAI 兼容口（宝猫 API / 阿里云百炼兼容口），没有厂商官方计费账户。2026-12-07 实测：百炼兼容口 `GET /models` 返回 200，`chat/completions` 返回 `Arrearage`（账户欠费），故官方直连未完成。这一点如实写在 `docs/models.md`，不冒充直连；若评审要求直连记录，需要先开通对应厂商的付费账户。

## 三、参赛须知里的硬规则

| 规则 | 现状 |
| --- | --- |
| 每人只报名一次、只提交一个项目、只选一个赛道 | 已报名：AI Agent 赛道，项目名「DreamEDA 许愿台：把愿望变成工程」 |
| 项目须赛事期间新立项、仓库赛事期间新建 | 仓库建于 2026-12-05（赛事窗口内） |
| 作品原创、材料真实、不得虚构 | 所有数字来自 `cases/*/report.json` 与原始 DRC 输出；未做的写在「已知限制」 |
| 配合主办方功能测试与真实性审查 | README 给了完整复现路径；`selftest.py` 49 项、干净克隆验证过 |
| 评审公示 2027-03-01 至 03-08 | 提交后保持仓库可访问、视频不设私密 |
| 特/金/银须到 2027 星火会现场领奖 | 心里有数即可 |

## 四、评审会盯的三处（本轮补强项）

1. **「至少 3 个可运行案例」的「可运行」证据**：README 现在给了每案例的预期结果与命令，但**没有一条命令能让人在 2 分钟内自查**。补 `python agent/check_contract.py`——不调模型、不装客户端，只校验外部产出（也供 Trae 验证用）。
2. **Agent 宿主接入**：官方明确列出 DSH / QoderWork / **Trae** / Codex / Claude Code / Antigravity / WorkBuddy。本项目只有 DSH 侧记录，Trae 侧留一份「同一样例、同一校验、可复现」的记录，等于把「Agent 宿主」这条也补上。步骤见 `docs/trae-validation.md`。
3. **视频里的「异常处理」**：赛规原文要求「演示条件变化或出现异常时如何处理」。脚本里已经安排案例 C 的拒单，但没演「没有 EDA 客户端会怎样」——`docs/video-script.md` 第 7 页念稿已含一句，录的时候补一个 `--skip-llm` 的 12 秒拒单画面即可。

## 五、待办清单（按性价比排序）

| 优先级 | 事项 | 谁做 |
| --- | --- | --- |
| P0 | 上传 `docs/demo/wish2board-demo.mp4` 到 B 站/小红书，带话题；想更好就补画外音 | 待办（外部动作） |
| P0 | 报名页提交仓库地址 + 视频链接 | 待办（外部动作） |
| P1 | Trae 上跑两个模型的记录（见 `docs/trae-validation.md`） | 脚本已跑通，在 Trae 里点两下即可复现 |
| P2 | 仓库 About 的 description / topics（文案已备） | 待办（外部动作） |
| P3 | 若想冲更高名次：把视频里补一段「改版前后 Gerber 对比」 | 本项目出分镜 |
