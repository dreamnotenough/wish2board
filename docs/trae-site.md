# Trae CN 的站点与模型（本机实测）

## 〇、已经上线了（2026-12-08 20:45 实测）

- 站点根：**https://37ogpuyyp8kixvzb7ga.traesite.cn/**（200，内容就是参赛专题页）
- 专题页：**https://37ogpuyyp8kixvzb7ga.traesite.cn/contest/**（200，含五道闸门/三案例/2·4·6 层/多模型表）
- 演示片：**https://37ogpuyyp8kixvzb7ga.traesite.cn/contest/wish2board-demo.mp4**（206，可拖动播放）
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


## 四、2026-12-10：部署包已就绪，等一次重新部署

- `blog/contest/` 已是新版本：`index.html`（统计 **8 个可跑板**）+ `wish2board-demo.mp4`（**720p / 8.2 MB / 4:33**，符合站点 10 MB 单文件上限）。
- 线上 `https://37ogpuyyp8kixvzb7ga.traesite.cn/contest/` 已于 2026-12-10 重新部署并逐字节核对：页面 200 / **1,339,622 B**（与本地 `blog/contest/index.html` 一致，含「8 个可跑案例」），视频 200 / **8,630,985 B**（与本地 720p 一致）；部署 ID `dep_6b1a0e53b9720c6ba7b996a9`，耗时 1m29s。
- 根页面 `https://37ogpuyyp8kixvzb7ga.traesite.cn/` 仍是旧版 `site/index.html`（435,667 B，含旧文案「3 分 42 秒」）；需要时在 Trae 发一句「把 F:\嘉立创比赛\wish2board\site 部署为站点根页面」。
- 本轮尝试用 `--remote-debugging-port=9223` 拉起 `F:\Trae CN\Trae CN.exe` 走 CDP 自动提交，25 s 后 `127.0.0.1:9223/json/version` 无响应（进程已在跑，调试口未开），故未完成。
- 手动一步：Trae →「我的站点」→ 选 wish2board → 发「把 F:\嘉立创比赛\wish2board\blog\contest 重新部署到 /contest/」，完成后 `curl -o /dev/null -w "%{http_code} %{size_download}"` 复核页面与视频。
