# 环境搭建（干净机器可复现）

## 1. 客户端

- 下载安装嘉立创EDA专业版 ≥ 4.1.70（本项目实测 4.1.126）。客户端自带 CLI，不需要单独装命令行工具。
- 确认可连通：

```bash
"D:/lceda-pro/lceda-pro.exe" doctor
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
"D:/lceda-pro/lceda-pro.exe" open --path out/xxx.eprj3 --headless true
# 导出 Gerber + BOM（编辑器内算，shell 落盘）
tools/export.sh <sessionId> out
# 收尾一定要关掉自己建的会话
"D:/lceda-pro/lceda-pro.exe" session close --session <sessionId> --destroy
```

## 4. 易错点

- `invoke --code-file` 收的是**函数体**（语句 + `return`），不是 `function run(){}` 定义。
- `ok:true` 只代表代码跑过；业务结果看 `value`，失败要在代码里 `throw`。
- 画布/网表/DRC 类 API 要求文档已打开且激活：先 `openDocument(uuid)` + `waitForDocumentReady(tabId)`。
- `saveFile` 会弹保存对话框，CLI 环境不可用 → 用 base64 回传再落盘。
- 路径一律正斜杠。
