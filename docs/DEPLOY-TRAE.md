# 参赛演示与本地预览

当前参赛入口为[独立播放页](https://dreamnotenough.github.io/wish2board/)。页面源码和配套资源在 [docs/watch](watch/)。本地打开 docs/watch/index.html 可查看完整参赛视频与离线实验。只将这个目录的内容发布到 gh-pages 根目录，保留 .nojekyll。维护时先检查参赛页和案例，再核对在线播放、章节定位、示例下载与话题。

## 本地工程目录

当前版本的 `index.html` 使用相对路径。克隆项目后可直接打开。只上传一个 HTML 文件会缺图、视频和工程文件。

在本机预览网页版，请从仓库根目录运行 `python -m http.server 8080 --bind 127.0.0.1`，访问 http://127.0.0.1:8080/ 。工作台单独运行 `python agent/workbench.py`，仅监听本机。

上传静态展厅时请在空目录中解压 GitHub 的源码 ZIP，保留 `index.html`、`docs`、`cases` 和 `advanced` 的相对目录。不上传本地工作目录、密钥、.git 或 .env 文件。请先核对平台容量。部署后筛选 B42，检查原理图、固件和视频 03:53 章节能否打开。下载后应保留整个工程的关联目录。

以下为早期单文件页面的历史操作记录，不适用于新版。

---

# 用 Trae 部署站点（一步）

本仓库根目录的 `index.html` 是**单文件可独立部署版**（缩略图已 base64 内联，约 3.5 MB），
`blog/contest/` 是另一个已部署页面（含 720p 视频），两者互不影响。

## 操作

1. 打开 Trae CN → 左侧「SOLO」对话；
2. 新任务里粘贴下面这段，回车：

```
把 F:\\嘉立创比赛\\wish2board\\index.html 覆盖部署到站点根（保留线上 /contest/ 原样），
部署完报告：部署 ID、页面字节数、/ 与 /contest/ 的 HTTP 状态。
```

3. 它跑完会给出 `部署 ID`；用下面命令自查（字节数应等于本地 `index.html`）：

```bash
curl -s -o /dev/null -w "%{http_code} %{size_download}\n" https://37ogpuyyp8kixvzb7ga.traesite.cn/
```

## 备注

- 站点：`https://37ogpuyyp8kixvzb7ga.traesite.cn/`（根=参赛总览；`/contest/`=答辩页）
- 平台限制：**单文件 ≤ 10 MB**；当前 `index.html` 3.5 MB 无压力
- 本机 Trae 3.4.33 的 `Trae CN.exe` 是 Electron 的 node 启动器模式，
  直接加 `--remote-debugging-port` 会被当成 node 参数拒掉，所以**暂时无法脚本化部署**，
  需要人工点一次（或换一个可调试的启动方式）

## 自动化部署（2026-12-12 实测可用）

`Trae CN.exe` 本身就是 Electron 主程序，只要**先退出已开实例**再用调试口启动即可：

```powershell
Get-Process -Name 'Trae CN' -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 4
Remove-Item Env:ELECTRON_RUN_AS_NODE -ErrorAction SilentlyContinue
Start-Process -FilePath 'F:\Trae CN\Trae CN.exe' -ArgumentList '--remote-debugging-port=9223'
```

等 25 秒后 `http://127.0.0.1:9223` 可连，用 Playwright CDP 直接把部署指令打进对话输入框：

```python
with sync_playwright() as p:
    pg = p.chromium.connect_over_cdp("http://127.0.0.1:9223").contexts[0].pages[0]
    el = pg.locator(".chat-input-v2-input-box-editable").first
    el.click()
    pg.keyboard.insert_text("把 F:\\\\嘉立创比赛\\\\wish2board\\\\index.html 部署到站点根目录，/contest/ 保持不动，部署完核对线上字节数与本地一致。")
    pg.keyboard.press("Enter")
```

已成功两次：

| 时间 | 部署 ID | 根页面字节 | 说明 |
| --- | --- | --- | --- |
| 12:18 | `dep_6b1ccbfc4dac325a820b9916` | 2,300,426 | 首版（含 12 板卡片） |
| 14:24 | `dep_6b1ce8313e71b42eed5d1af8` | **3,490,552** | 加"原理图重排前后"对照区；27 s，审计通过 |

线上核对（两次都跑）：根 200 = 本地字节数；`/contest/` 2,879,216、`/contest/wish2board-demo.mp4` 8,620,980 未受影响。

> 注意：该调试口只用于本次部署；不需要时正常从开始菜单启动即可（不会再开端口）。
