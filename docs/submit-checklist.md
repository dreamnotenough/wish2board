# 提交清单：赛规要求 → 证据 → 还差什么

按 2026-12-03 官方活动页逐条对照。表格里的「状态」只写实际做到的，没做到的写「待做」。

## 一、作品要求

| 赛规要求 | 本项目的证据 | 状态 |
| --- | --- | --- |
| GitHub 公开仓库 | https://github.com/dreamnotenough/wish2board | 已完成 |
| 中文 README | `README.md`：一句话跑案例、三案例结果、架构、已知限制 | 已完成 |
| 目标验收表 | `README.md` 「目标验收表」一节，8 行全部可对照 | 已完成，已填实测值 |
| ≥3 个可运行测试案例 | **12 块板 + 1 个拒单**：A/B/D/E/K/L/M/N/P/Q/R/T 与 C，块库与脚本可复跑（`agent/pipeline.py`、`agent/matrix.py`） | 已完成（12 块，远超 3） |
| 从启动起连续 commit | 从 `3898f45` 起持续提交，最新见 `git log`（评审可核对日期分布） | 已完成 |
| 项目演示视频（3–5 分钟） | 已渲染 `docs/demo/wish2board-demo.mp4`（**4:24 / 1080p / 24.7 MB**，Edge 晓晓配音、字幕、QC 五项全过）；720p 8.6 MB 在 `docs/demo/wish2board-demo-720p.mp4`；上传步骤见 `docs/video-script.md` 开头 | 文件已就绪，**待上传拿链接** |
| README 与视频话题 `#嘉立创EDA AI生态热身赛 #嘉立创EDA CLI API AI硬件开发工具生态热身赛` | README 首屏已带话题 | 已完成；视频发布时别忘了 |

## 二、评审关心的四件事

| 维度 | 本项目做到什么 | 证据位置 |
| --- | --- | --- |
| AI 评审：对照立项目标逐项核验 | 立项写的「一句话 → 可打样工程 + 增量改版 + 拒单」三件事都有可跑的命令 | `agent/pipeline.py`、`cases/*/report.json` |
| 代码 | 契约校验、拒单规则、块库、改版 lock 比对、双道 DRC、导出 | `agent/*.py`，49 项自检 `python agent/selftest.py` 全过（含 7 条证据完整性回归） |
| 测试记录 | 三个案例的 build/DRC/导出原始输出全部入库 | `cases/*/out/*.json`、`build.log` |
| 视频 | 脚本已写，含每条命令的预期输出 | `docs/video-script.md` |

## 三、模型兼容加分

| 厂商 | 模型（含倍率） | 结论 | 证据 |
| --- | --- | --- | --- |
| 阿里通义（DashScope 兼容口） | `Qwen3.8-Flash (0.52x)` | PASS 4.44 s | `agent/matrix/matrix.csv` |
| 阿里通义（DashScope 兼容口） | `Qwen3.8-Max (4.80x)` | PASS 11.49 s | `agent/matrix/matrix.csv` |
| 智谱 GLM | `GLM-5.3-Flash (0.32x)` | PASS 4.9 s | `agent/matrix/matrix.csv` |
| 智谱 GLM | `GLM-5.3 (3.20x)` | PASS 5.45 s | `agent/matrix/matrix.csv` |
| 月之暗面 Kimi | `Kimi-K2.7 (2.60x)` | PASS 2.82 s | `agent/matrix/matrix.csv` |
| DeepSeek | `Deepseek-V4-Pro (3.60x)` | PASS 7.7 s | `agent/matrix/matrix.csv` |
| MiniMax | `MiniMax-M3 (1.84x)` | PASS 2.32 s | `agent/matrix/matrix.csv` |
| 小米 Mimo | `Mimo-V2.6-Pro (1.20x)` | PASS 8.03 s | `agent/matrix/matrix.csv` |
| Prime | `Prime-Sol (2.00x)` | PASS 3.99 s | `agent/matrix/matrix.csv` |

复跑：`python agent/matrix.py --case cases/A`。

> 说明：本轮走的是同一 OpenAI 兼容通道（换厂商与模型名），题库与校验脚本完全一致。若评委要求「厂商官方端点直连」，把 `agent/llm.py` 的 `base_url` 换成各家官方地址、`model` 换成官方 id 即可，判定逻辑不变——这一点在 `docs/models.md` 里已写明，没做的部分不假装做了。

## 四、提交前还要做的三件事

1. **上传视频**（约 5 分钟）：把 `docs/demo/wish2board-demo.mp4` 传到 B 站/小红书，简介带 `#嘉立创EDA AI生态热身赛 #嘉立创EDA CLI API AI硬件开发工具生态热身赛`，把链接填进提交页；想更有说服力就按 `docs/video-script.md` 补一遍带画外音的录屏。
2. **提交作品**：在报名页的作品提交入口填仓库地址 + 视频链接；提交前确认仓库是 Public、话题正确。
3. **（可选）上云**：想让工程出现在自己的嘉立创账号里，照 `docs/setup.md` 第 6 节的三条 GUI 路径操作；CLI 建不了云工程，这不是没做，是客户端没开放这个接口。

## 五、已知边界（写在前面，免得被当成隐瞒）

- 只跑通「Type-C 取电 + TP4056 充电 + 555 定时 + LED 驱动」这条链路；PD、DCDC 只在库里登记，遇到就拒单。
- 不做自动布线：生成的是放置完的板，布线用客户端 `autoRouting`，本地 6 mil 复核 0 error，但这是「工具链跑通」，不是「随手出可量产的板」。
- 铺铜未填充：CLI 能放区域不能重建铜皮，需要 GUI。
- 原理图 lint 50–52 分：24 条是「桩线 + 网络标签」画法的固有告警，网表正确。
- 不能建云工程：客户端没提供接口（`SYS_Project`/`EDA_Project`/`SYS_Cloud` 都查不到）。

---

> 填表时直接照 [`submit-one-page.md`](submit-one-page.md)：字段对照、可复制文案、点提交前 5 项核对都在那一页。
