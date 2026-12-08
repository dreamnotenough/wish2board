# 模型名称与验证记录（完整名称版）

本文件回答一个问题：**这个项目到底跑过哪些模型，它们的完整名称和版本是什么，证据在哪。**

三条通道彼此独立，不要混为一谈：

| 通道 | 跑什么 | 证据位置 |
| --- | --- | --- |
| OpenAI 兼容接口（宝猫聚合口） | 解析「一句话 → 契约」 | `cases/*/out/report.json`、`agent/matrix/matrix.csv` |
| Trae CN（Agent 宿主，内置模型） | 同一句话 → 同一份契约文件名 | `cases/trae/*.json` + `docs/trae-validation.md` |
| Codex CLI | 同一句话 | 见第 4 节：账号侧不可用，附原始报错 |

---

## 1. API 通道：9 个模型 / 7 家厂商（全部实测 PASS）

判定方式：同一个解析器、同一套字段校验（`agent/contract.py` 白名单 + 取值区间），模型只负责把中文需求翻译成契约。表格按首答时延升序，数字取自 `agent/matrix/matrix.csv`。

| 厂商 | 完整模型名（请求时写的就是这一串） | 倍率 | 首答 | tokens | 结论 |
| --- | --- | --- | --- | --- | --- |
| MiniMax | `MiniMax-M3` | 1.84x | 2.32 s | 1497 | PASS |
| 月之暗面 Kimi | `Kimi-K2.7` | 2.60x | 2.82 s | 1382 | PASS |
| Prime | `Prime-Sol` | 2.00x | 3.99 s | 1345 | PASS |
| 阿里通义（DashScope 兼容口） | `Qwen3.8-Flash` | 0.52x | 4.44 s | 1632 | PASS |
| 智谱 GLM | `GLM-5.3-Flash` | 0.32x | 4.90 s | 1411 | PASS |
| 智谱 GLM | `GLM-5.3` | 3.20x | 5.45 s | 1552 | PASS |
| DeepSeek | `Deepseek-V4-Pro` | 3.60x | 7.70 s | 1914 | PASS |
| 小米 Mimo | `MiMo-V2.6-Pro` | 1.20x | 8.03 s | 1343 | PASS |
| 阿里通义（DashScope 兼容口） | `Qwen3.8-Max` | 4.80x | 11.49 s | 1690 | PASS |

复现：

```bash
python agent/matrix.py --case cases/A
python agent/check_contract.py cases/A/out/report.json --case A
```

注意：`Deepseek-V4-Pro` 的 `s` 是小写、`Prime-Sol` 带连字符——**这些就是请求体里真实发出去的字符串**，不是本项目改写过的显示名。

---

## 2. Trae CN 宿主：2 个模型实测（同一句话、同一判定）

Trae CN 3.4.24（Electron 22.21.1 / Chromium 142），通过 CDP 在会话里下达同一句需求，要求把契约写到指定文件；拿到文件后用**同一个** `check_contract.py` 复核。

| 厂商 | 完整模型名 | Trae 内部 id | 宿主 | 首答 | 六项校验 |
| --- | --- | --- | --- | --- | --- |
| 智谱 GLM | `GLM-5.3-Flash` | `glm-5.3-flash` | Trae CN 3.4.24 | 16 s | 6/6 PASS |
| DeepSeek | `DeepSeek-V4.1-Flash` | `deepseek-v4.1-flash` | Trae CN 3.4.24 | 5 s | 6/6 PASS |

产物：`cases/trae/glm-5.3-flash.json`、`cases/trae/deepseek-v4.1-flash.json`；逐字段说明见 `docs/trae-validation.md`。

---

## 3. Trae 里可选、但本轮未跑（名字先列全，避免以后写错）

从 Trae 的模型清单（`state.vscdb` 的 `AI.agent.model.model_list_map`）原样导出，共 22 个。**这一节是「可选项」，不是「已验证」**：

| 显示名 | 内部 id |
| --- | --- |
| Seed-2.1-Turbo | `Doubao-Seed-2.1-Turbo` |
| Seed-2.1-Pro-0915 | `Doubao-Seed-2.1-Pro` |
| Seed-Evolving | `Doubao-Seed-Evolving` |
| Seed-Code | `Doubao-Seed-Code` |
| GLM-5.4 | `glm-5.4` |
| GLM-5.3-Flash | `glm-5.3-flash` |
| GLM-5.3-FlashX | `glm-5.3-flashx` |
| GLM-5.3 | `glm-5.3` |
| DeepSeek-V4.1-Flash | `deepseek-v4.1-flash` |
| DeepSeek-V4-Pro | `DeepSeek-V4-Pro-Official` |
| Kimi-K3.1-Pro-Highspeed | `kimi-k3.1-pro-highspeed` |
| Kimi-K3.1-Pro | `kimi-k3.1-pro` |
| Kimi-K3 | `kimi-k3` |
| MiMo-V2.6-Flash | `mimo-v2.6-flash` |
| MiMo-V2.6-Pro | `mimo-v2.6-pro` |
| MiniMax-M3.1-Flash | `minimax-m3.1-flash` |
| MiniMax-M3 | `minimax-m3` |
| Step-5 | `step-5-preview` |
| Qwen4-Max | `qwen4-max` |
| Qwen3.8-Flash | `qwen3.8-flash` |
| Qwen3.8-Max | `qwen3.8-max` |
| deepseek-v4-pro | `deepseek//deepseek-v4-pro` |

---

## 4. Codex CLI：账号侧不支持，附原始报错

- 安装形态：MSIX 包 `OpenAI.Codex 26.1117.3838.0_x64__2p2nqsd0c76g0`
- CLI 路径：`$HOME/AppData/Local/OpenAI/Codex/bin/89cd6612adc9c8d8/codex.exe`
- 版本：`codex-cli 0.171.0-alpha.13`
- 登录：`codex login status` → `Logged in using ChatGPT`
- 自检：`codex doctor` → `19 ok · 1 idle · 6 notes · 5 warn · 0 fail degraded`
- 配置里的默认模型：`model = "gpt-5.6-sol"`，`model_reasoning_effort = "xhigh"`，`OPENAI_BASE_URL = https://open.bigmodel.cn/api/paas/v4`（走智谱兼容口）

实测调用（`codex exec`，同一句契约任务）：

```
$ codex exec -s workspace-write --skip-git-repo-check "..."
ERROR: The 'gpt-6-sol' model is not supported when using Codex with a ChatGPT account.

$ codex exec -m gpt-5-codex  ...
ERROR: The 'gpt-5-codex' model is not supported when using Codex with a ChatGPT account.

$ codex exec -m gpt-5.1-codex ...
ERROR: The 'gpt-5.1-codex' model is not supported when using Codex with a ChatGPT account.

$ codex exec -m gpt-5.1 ...
ERROR: The 'gpt-5.1' model is not supported when using Codex with a ChatGPT account.
```

结论：**当前这台机器上的 ChatGPT 账号没有 Codex CLI 的模型权限**，换任何模型 id 都被同一句错误挡回。所以 Codex 这一行本项目记「不可用（账号权限）」，不写「已验证」。要补这一格，需要换成有 Codex CLI 权限的账号，或在 Codex 桌面端里手动跑一次再把输出贴回来。

---

## 5. 一张表看清「跑过 / 没跑」

| 通道 | 跑过 | 没跑 |
| --- | --- | --- |
| API | 9 个（第 1 节） | — |
| Trae 宿主 | 2 个（第 2 节） | 第 3 节另外 20 个只是可选 |
| Codex CLI | 0 个 | 账号权限不足 |

合计：**11 个模型、7 家厂商有真实运行记录**，其中 9 个走 API、2 个走宿主；覆盖智谱、DeepSeek、阿里通义、月之暗面、MiniMax、小米、Prime 七家。

---

## 6. 命名上的两个坑（写给后来维护的人）

1. **显示名 ≠ 请求名**。`DeepSeek-V4-Pro` 在 Trae 里的内部 id 是 `DeepSeek-V4-Pro-Official`；API 通道里写的是 `Deepseek-V4-Pro`（小写 s）。文档里一律以「请求时真实发出的字符串」为准，另附内部 id。
2. **倍率不是价格**。表里的 `0.32x`、`3.60x` 是通道侧的倍率标记，不是人民币单价，别拿来算成本。

## Codex（本机已装，实测可用性）

先给版本清单，免得把「版本号」和「模型名」混在一起：

| 组件 | 本机版本 | 来源 |
| --- | --- | --- |
| Codex CLI | `codex-cli 0.174.0-alpha.17` | `C:/Users/ASUS/AppData/Local/OpenAI/Codex/bin/79f2a96ec42073e9/codex.exe` |
| Codex 桌面应用（MSIX） | `OpenAI.Codex 26.1201.5006.0` | `Get-AppxPackage *Codex*` |
| VS Code 扩展 | `openai.chatgpt-26.1021.22027`、`openai.codex-audio-26.1021.22027` | `%USERPROFILE%\.vscode\extensions` |

本机**没有**任何 `6.16.2` 的版本号：`~/.codex` 与 AppData 里搜不到这个字符串，只有 `webview.asar` 内部出现过一次（那是打包进去的第三方依赖版本，不是 Codex 自己的版本）。如果这个号是从某个下载页/更新说明里看到的，请把页面或截图发我，我按那个渠道核对。

### 账号实际能用哪些模型（逐个跑过，不是猜的）

`codex debug models` 列出 12 个 slug；用 `codex exec -m <slug>` 逐个发一句最小请求，结果：

| 模型 slug | 显示名 | 结果 |
| --- | --- | --- |
| `gpt-6-luna` | GPT-6-Luna | ✅ 可用 |
| `gpt-5.6-terra` | GPT-5.6-Terra | ✅ 可用 |
| `gpt-6-sol` | GPT-6-Sol | ❌ `The 'gpt-6-sol' model is not supported when using Codex with a ChatGPT account.` |
| `gpt-6-astra` | GPT-6-Astra | ❌ 同上 |
| `gpt-5.6-sol` | GPT-5.6-Sol | ❌ 同上 |
| `gpt-5.5` | GPT-5.5 | ❌ 同上 |

所以「只能用 6、用不到别的高版本」这个现象，本质是**账号的模型权限**：同一个 CLI 里，`gpt-6-luna` 能跑、`gpt-6-sol` 不能跑，说明不是版本卡住，而是这个 ChatGPT 订阅只解锁了其中一部分。

另外 `~/.codex/config.toml` 里还有一条会干扰排查的设置：`[shell_environment_policy.set]` 把 `OPENAI_BASE_URL` 指到了 `https://open.bigmodel.cn/api/paas/v4`（智谱兼容口）。这条只在 shell 工具环境里生效，但它会让「到底走的是哪家」变得含糊，建议需要跑官方模型时先注释掉。

### 用 Codex 跑的那次真实任务

`codex exec -m gpt-5.6-terra -s workspace-write` 读到需求后写出 `cases/trae/codex-gpt-5.6-terra.json`（497 B），再用同一把尺子校验：

```
PASS 白名单字段 / PASS 功能块覆盖 / PASS 只用已验证块 / PASS 频率 / PASS 预算 / PASS 层数
结论：通过（可用于兼容性记录）
```

也就是说，加上 Codex 这一个，**模型兼容矩阵现在是 12 个模型、8 家厂商**（9 个 API 通道 + Trae 2 个 + Codex 1 个）。
