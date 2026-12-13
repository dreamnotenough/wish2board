> **历史记录，已由第二版替代。** 当前安装、参赛、视频和安全限制请以[项目首页](../README.md)、[实测数据](../docs/replay.md)和[硬件复查](../docs/KNOWN_ISSUES.md)为准。下文旧版参数、发布状态与下单结论均不再适用。

# 环境搭建（干净机器可复现）

## 1. 客户端

- 下载安装嘉立创EDA专业版 ≥ 4.1.70（本项目实测 4.1.126）。客户端自带 CLI，不需要单独装命令行工具。
- 确认可连通：

```bash
"$LCEDA_PRO_CLI" doctor
# {"ok":true,"value":{"endpoint":"...","connected":true,"bridgeVersion":"4.1.126...","versionMatch":true,"resultChannel":true}}
```

- 运行模式：`lceda-pro mode query`。在线模式不能切成半离线；离线/半离线之间可互切（`mode switch`）。

## 2. Skill 包

```bash
tools/install-skills.sh            # 默认装到 ~/.claude/skills
```

四个包：`easyeda-cli`（CLI 用法与 API 查询）、`easyeda-eprj3`（生成/校验 .eprj3）、`easyeda-format`（格式数据生成）、`easyeda-schematic-net-fanout`（放置 + 拉线出网络标号）。

## 3. 生成与导出

```bash
# 生成工程
node ~/.claude/skills/easyeda-eprj3/scripts/build.js --design design.json --dir out --report out/build.json
# 打开（无窗口）
"$LCEDA_PRO_CLI" open --path out/xxx.eprj3 --headless true
# 导出 Gerber + BOM（编辑器内算，shell 落盘）
tools/export.sh <sessionId> out
# 收尾一定要关掉自己建的会话
"$LCEDA_PRO_CLI" session close --session <sessionId> --destroy
```

## 4. 易错点

- `invoke --code-file` 收的是**函数体**（语句 + `return`），不是 `function run(){}` 定义。
- `ok:true` 只代表代码跑过；业务结果看 `value`，失败要在代码里 `throw`。
- 画布/网表/DRC 类 API 要求文档已打开且激活：先 `openDocument(uuid)` + `waitForDocumentReady(tabId)`。
- `saveFile` 会弹保存对话框，CLI 环境不可用 → 用 base64 回传再落盘。
- 路径一律正斜杠。

## 5. 网络：github.com 直连不通时

本机实测（2026-12-05）：`api.github.com` 直连正常（200，0.3 s），但 `github.com:443` 直连超时，表现为：

```
fatal: unable to access 'https://github.com/...': Failed to connect to github.com:443 after 22125 ms
```

排查顺序：先确认 `api.github.com` 是否也失败（能通说明不是整体断网，是本域被拦/被降速）；再找本机代理端口（Clash 类常见 7890/7897）。本机 7897 可用，按仓库作用域配代理即可，不动全局配置：

```bash
git config http.proxy  http://127.0.0.1:7897
git config https.proxy http://127.0.0.1:7897
HTTPS_PROXY=http://127.0.0.1:7897 GIT_TERMINAL_PROMPT=0 git push -u origin main
```

`git config` 写在 `.git/config`（仓库本地），换机器/换网络不受影响。不要用 `--global`，否则离开这个网络后所有仓库都会绕代理。


## 6. 把工程放进自己的嘉立创账号

CLI 侧**没有**创建/上传「账号云工程」的接口（`SYS_Project`、`EDA_Project`、`SYS_Cloud` 查询均失败，`dmt_Project.getAllProjectsUuid()` 在 CLI 会话里返回 0），所以这一步必须靠 GUI。三条路按可行性排序：

1. **客户端内另存（推荐）**：
   ```bash
   "$LCEDA_PRO_CLI" open --path <repo>/cases/A/out/wishboard-A.eprj3
   ```
   客户端弹出工程后：文件 → 另存为 → 选择「云端/账号工程」→ 起名保存。之后在「所有工程」里就能看到，能继续手工改、也能直接下单。
2. **网页端导入**：登录嘉立创EDA → 工作区 → 导入 → 选择本地 `.eprj3`，相当于在云端新建一份。
3. **拷进账号同步目录**：`sys_FileSystem.getProjectsPaths()` 返回本地工程根，把 `.eprj3` 放进去后重开客户端，会出现在本地工程列表（仍是本地工程，不自动上云）。

注意：CLI 会话通常是**半离线**（`mode query` 报 `HALF_OFFLINE`），客户端标题栏可能显示「全在线」——两者不是同一处状态，判断登录态要看 GUI，不要拿 CLI 的 mode 当账号状态。

## 7. 跑 Agent 需要的环境变量

```bash
export LCEDA_PRO_CLI="$LCEDA_PRO_CLI"      # 生成工程时解析系统库器件要用
export EASYEDA_SKILL="$DSH_HOME/skills/easyeda-eprj3"
export BAOMIAO_API_KEY="..."                            # 或写进 DSH 的 .credentials.yaml，仓库不存明文
```

`agent/verify.py` 会依次调用 skill 的 `build.js`（生成）、`drc.js`（本地 6 mil）、`eda.js run`（客户端 DRC + 导出）、`eda.js screenshot`（截图）。任何一步失败都会把原始输出留在 `cases/<id>/out/`。
