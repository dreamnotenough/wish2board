# Codex 桌面端 / CLI 验证记录

**时间**：2026-12-09
**客户端**：ChatGPT 桌面（Codex）`codex-cli 0.174.0-alpha.17`
**可执行文件**：`C:\Users\ASUS\AppData\Local\OpenAI\Codex\bin\79f2a96ec42073e9\codex.exe`
**配置**：`C:\Users\ASUS\.codex\config.toml` → `model = "gpt-5.6-sol"`，`model_reasoning_effort = "xhigh"`

## 一、能跑通的部分（实测输出）

```
$ codex --version
codex-cli 0.174.0-alpha.17

$ codex exec --skip-git-repo-check --cd . "只回答一行：2+2=? 不要调用工具。"
user
只回答一行：2+2=? 不要调用工具。
codex
2+2=4
tokens used 18,790
```

结论：CLI 自身可用，模型能出话，`--cd` 指到本仓库也没问题。

## 二、独立复核尝试与结果

用 `--sandbox read-only` 让它只读评审本仓库（问题：产物是否可信、最弱一环、三条风险、只改一处改哪），
它读了 `agent/`、`tools/`、`cases/` 等大量文件（累计 **121,513 tokens**），随后中断：

```
ERROR: You've hit your usage limit. Upgrade to Plus to continue using Codex
       (https://chatgpt.com/explore/plus), or try again at Jan 7th, 2027 10:59 AM.
```

再发一条 `回答一行：OK` 也是同样错误——**账号额度用尽**，不是配置问题。

## 三、结论与建议

- Codex 程序本身已验证可调用；「独立复核」这一步因**额度上限**没拿到完整报告。
- 额度到 **2027-01-07 10:59** 才恢复，或升级 Plus。
- 想现在就要第三方复核，有两个替代：
  1) 用 **Trae CN**（本机已登录，免费额度）跑同一套问题——我可以用 CDP 把问题贴进去；
  2) 把 `docs/review/` 下的报告 + `cases/*/report.json` 直接发给任何模型离线看。
- 不要为了「凑一次 Codex 结果」把额度打光：这次 121k tokens 已经烧掉大半额度上限。

## 四、没有做的事

- 没有让 Codex 修改任何文件（`--sandbox read-only`）。
- 没有把 Codex 输出当作验收依据：它的报告没生成完，本仓库所有结论仍以 `cases/*/report.json` 与 `report.html` 为准。
