> **历史资料。** 下方的数字、视频地址和发布步骤仅适用于早期版本。当前请使用[参赛演示](https://dreamnotenough.github.io/wish2board/)、[提交前核对](submit-checklist.md)和[视频简介](demo/upload-copy.md)。正式话题为 `#嘉立创EDA AI生态热身赛`。

# Trae CN 的站点与模型（本机实测）

## 〇、已经上线了（2026-12-10 15:41 复核）

- 站点根：**https://37ogpuyyp8kixvzb7ga.traesite.cn/**（200，内容就是参赛专题页）
- 专题页：**https://37ogpuyyp8kixvzb7ga.traesite.cn/contest/**（200，**3,638,640 B**，12 块板口径，含「04 十二块可跑板」）
- 演示片：**https://37ogpuyyp8kixvzb7ga.traesite.cn/contest/wish2board-demo.mp4**（200，**8,630,985 B**，720p / 4:33，可拖动播放）
- 本次部署 ID：`dep_6b1a57744dfaa11f495c51e6`（状态 succeeded；站点 `37ogpuyyp8kixvzb7ga`）
- 部署路径：`blog/contest/`（自包含 HTML + 视频）→ `/contest/`；页面与视频都按原字节上传，未改 HTML。
- 部署方式：把 `blog/contest/`（自包含 HTML + 视频）作为静态源交给 Trae CN 的「站点部署」，它自己复制到站点目录并发布。
- 另有一个 Hexo 站点 `https://blackcore-blog.traesite.cn/`（根 200 但归档为空），那是之前部署的空骨架，不作为交付入口。


## 一、站点

`https://blackcore-blog.traesite.cn/` **根路径返回 200**（Hexo 骨架：`/css/aze-spec.css`、`/archives/`、`/tags/`、`/atom.xml`），
但 `/archives/index.html` 里 **一篇文章都没有**，`/2026/12/08/wish2board-retro.html` 返回 404。

结论：Trae CN 里那个「Deploy site / as wish2board」任务部署的是**空站点**，我的复盘文章还没发上去。
下一步二选一：

1. 在 Trae CN 里把 `blog/wish2board-retro.html` 交给它，让它按 Hexo 的 `source/_posts/<slug>.md` 结构写进站点仓库再部署；
2. 直接把 `blog/contest/index.html`（自包含单页，图片内嵌）作为静态站点根部署——不依赖 Hexo 的 front-matter，最省事。

## 二、模型切换

- Trae CN 3.4.24 的模型入口是左下角 `GLM-5.3-Flash ⌄`；点开后右侧出现「模型 / 模型管理」面板。
- 面板里能看到：`Kuka-T`、`Seed-2.1-Turbo/Pro-0915/Evolving/Code`、`GLM-5.4 / 5.3-Flash / 5.3-FlashX / 5.3`、
  `MiniMax-M4 / M3.1-Flash / M3`、`DeepSeek-V4.1-Flash / V4-Pro`、`Kimi-K3.1-Pro / K3`、`MiMo-V2.6-Flash / Pro`、`Step-5`。
- **点行没有切换**（实测点了 `MiniMax-M4` 那行，footer 仍显示 `GLM-5.3-Flash`）。要么在面板里还有确认按钮，
  要么得用 footer 的下拉。我没有继续盲点，避免把会话弄乱。
- 因此这轮**没有**产出 MiniMax / MiMo 的适配 JSON。两份适配的现成做法是：
  - 在 Trae CN 里切到该模型，把 `cases/A/wish.md` 那段话发过去，让它把结果写成 `cases/trae/minimax-m4.json`（字段与 `glm-5.3-flash.json` 一致）；
  - 或等网关额度恢复后 `python agent/matrix.py --models "MiniMax-M4 (2.00x)" "Mimo-V2.6-Flash (0.40x)"`。

## 三、本机到底有哪些 Agent 应用

| 应用 | 路径 | 状态 |
|---|---|---|
| Trae CN（SOLO） | `F:\Trae CN\Trae CN.exe`（CDP 9223） | 已登录，可跑任务、可写仓库文件 |
| WorkBuddy AI | `E:\WorkBuddyAI\WorkBuddyAI.exe` | 已安装，未登录 |
| Codex CLI | `%LOCALAPPDATA%\OpenAI\Codex\bin\...\codex.exe` 0.171.0-alpha.13 | ChatGPT 账号登录；`gpt-5-codex/gpt-5.1` 报 not supported，`gpt-5.6-sol` 可试 |
| 浏览器版 Trae Work | `https://work.trae.cn/` | 未登录（本机无桌面版） |

没有「TraeWork」桌面安装包；本机能直接打开的是上表前三个。


## 四、2026-12-10：CDP 直连 Trae，自己把 `/contest/` 重新部署了（已成功）

结论：不需要人点。Trae CN 拉起时**必须清掉 `ELECTRON_RUN_AS_NODE`**，否则它按 Node 跑、不开窗口也不开调试口。

```bash
cd "/f/Trae CN"
nohup env -u ELECTRON_RUN_AS_NODE "./Trae CN.exe" --remote-debugging-port=9223 --remote-allow-origins=* > out 2>&1 &
curl -s http://127.0.0.1:9223/json/version     # 看到 TraeCN/1.107.1 / Chrome/142 才算成功
```

驱动方式（`C:\Users\ASUS\AppData\Local\Temp\tjdeploy\cdp.py`，`websocket-client`）：

1. `GET /json/list` 取第一个 `type=page` 的 `webSocketDebuggerUrl`；
2. `Runtime.evaluate`（`returnByValue:true`）读 DOM、定位控件：左上 `新任务` 是 `SPAN.index-module__new-task-text___jMn82`，输入框是页面里唯一的 `[contenteditable="true"]`，模型选择器是 composer 底部 `GLM-5.3-Flash` 的 SPAN；
3. `Input.dispatchMouseEvent`（moved→pressed→released）点控件，`Input.insertText` 填中文，`Input.dispatchKeyEvent`（rawKeyDown/char/keyUp，Enter，`windowsVirtualKeyCode=13`）提交；
4. 轮询 `document.body.innerText`，等出现 `部署完成 / traesite.cn / Content-Length`；
5. 最后用 `curl -sI` 自己复核，不听 Trae 单方面结论。

本次结果：部署 ID `dep_6b1a57744dfaa11f495c51e6`，`succeeded`；页面 200 / 3,638,640 B，视频 200 / 8,630,985 B。

坑与对策：

- 直接 `SetForegroundWindow` + `SendKeys` 不可靠：会把中文粘到微信/其他窗口，还触发过 Trae 安装包窗口。**所有键盘输入都走 CDP `Input.insertText`**，不要用系统级模拟键盘。
- Trae 自定义模型的 `GLM-5.3-Flash` 可能排队（实测回过「排队 186 位」）。先在模型菜单里换成 `DeepSeek-V4.1-Flash`（0.12x）再发任务，或直接重发同一句。
- 别用 `Stop-Process` 杀 Trae：会留坏状态，恢复要靠重新拉起（见上）。

旧记录（2026-12-08）：当时页面 1,339,622 B、视频 8,630,985 B；根页面 `https://37ogpuyyp8kixvzb7ga.traesite.cn/` 仍为 `site/index.html`（435,667 B，旧文案「3 分 42 秒」），需要时再把 `site/` 当根页部署一次。
