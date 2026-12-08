# 用本机 Codex 做一次独立验证（2026-12-08）

## 一、本机装的是什么

| 项 | 值 |
|---|---|
| 应用 | MSIX 包 `OpenAI.Codex` 26.1201.5006.0（`C:\Program Files\WindowsApps\OpenAI.Codex_26.1201.5006.0_x64__2p2nqsd0c76g0`） |
| 可执行 | `app\Codex.exe`（GUI，进程名 `ChatGPT`）+ `app\resources\codex.exe`（CLI） |
| CLI 版本 | `codex-cli 0.174.0-alpha.17` |
| 配置 | `~/.codex/config.toml`：`model = "gpt-5.6-sol"`、`model_reasoning_effort = "xhigh"`、`OPENAI_BASE_URL = https://open.bigmodel.cn/api/paas/v4` |
| 登录 | ChatGPT 账号（OAuth），`~/.codex/auth.json` 在 |

## 二、试过的三种调用

1. **GUI**：`Start-Process shell:AppsFolder\OpenAI.Codex_2p2nqsd0c76g0!App` 能起来（PID 31924，窗口句柄 132846）。
2. **CLI 用配置里的模型**：`codex exec` → `ERROR: The 'gpt-6-sol' model is not supported when using Codex with a ChatGPT account.`
3. **CLI 换模型**：`-m gpt-5.1` / `-m gpt-5.1-codex` / `-m codex-mini-latest` 全部同样报
   `is not supported when using Codex with a ChatGPT account.` —— 说明这个账号走 OAuth 时只认它自己的模型清单，
   而 `config.toml` 里写的是智谱端点的模型名（`gpt-5.6-sol`），两者对不上。

## 三、结论

- **Codex 的 GUI 能用**（手动开会话、跑任务），但**命令行这条非交互路走到头了**：模型名与账号类型不匹配；
- 想让我用 Codex 做自动验证，两条路：① 你在 GUI 里选一个可用模型开一次会话，我接着用键盘/截图跟进；
  ② 把 `~/.codex/config.toml` 的 `model` 改成你账号支持的名字（如界面上显示的），我再跑 `codex exec`。

## 四、我没做的事

没有改 `~/.codex/config.toml`（那是你的全局配置，属于「对电脑文件不好的操作」边界），也没有替你登录/切账号。

## 五、2026-12-08 23:10 再试：自定义 provider

- 用临时 `CODEX_HOME` 定义 `model_providers.zhipu`（`base_url=https://open.bigmodel.cn/api/paas/v4`，`env_key=OPENAI_API_KEY`）：
  - `wire_api = "chat"` → 这版 CLI 不再支持（要求 `responses`）；
  - 改 `wire_api = "responses"` → `unexpected status 404 Not Found: …/api/paas/v4/responses`，智谱端点没有 Responses 接口。
- 结论：**本机 Codex CLI 无法接智谱跑非交互任务**；GUI（ChatGPT.exe）可用，但需要人工在界面里开会话。
- 备注：操作 GUI 时我只做聚焦/点击，不再移动或缩放你的窗口。
