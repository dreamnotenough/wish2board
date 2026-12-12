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
