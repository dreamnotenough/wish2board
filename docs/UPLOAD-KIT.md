> **历史资料。** 下方的数字、视频地址和发布步骤仅适用于早期版本。当前请使用[参赛演示](https://dreamnotenough.github.io/wish2board/)、[提交前核对](submit-checklist.md)和[视频简介](demo/upload-copy.md)。正式话题为 `#嘉立创EDA AI生态热身赛`。

# 最后一步：视频投稿与站点重部署（照抄即可）

## 1. 文件在哪

| 用途 | 文件 | 大小 | 说明 |
|---|---|---|---|
| B 站投稿（推荐） | `docs/demo/wish2board-demo.mp4` | 24.73 MB | 1080p，4:23.8，`zh-CN-XiaoxiaoNeural` 配音，QC 通过（-16 LUFS、无黑场） |
| 备用 720p | `docs/demo/wish2board-demo-720p.mp4` | 8.62 MB | 平台有大小限制时用 |
| 专题页（网页，可部署） | `blog/contest/index.html` | 2.88 MB | 含 12 板图、两种原理图、三案例表，数字现场生成 |

### 1.2 封面图（已生成，直接上传）

| 平台 | 文件 | 尺寸 | 说明 |
|---|---|---|---|
| B 站 | `docs/demo/covers/bili-1146x717.png` | 1146 × 717 | 16:9，B 站推荐尺寸 |
| 抖音 | `docs/demo/covers/douyin-1080x1440.png` | 1080 × 1440 | 3:4 竖版，抖音推荐 |

版式：深色网格底 + 两行主标题「一句话许愿，变成能打样的工程」+ 两条数字卖点 + 右侧 A 板 PCB 渲染。
生成脚本见 `docs/demo/covers/README.md`（PIL，字体用系统 `msyhbd.ttc`，可改字重排）。

## 2. B 站投稿信息（直接粘贴）

**标题**（≤80 字，建议这版）：
```
用一句话让 AI 画出 12 块能打样的 PCB｜嘉立创EDA CLI 实战
```

**简介**（含赛事标签，直接粘贴）：
```
把一个愿望写成电路：从一句需求到 12 块可打样的嘉立创EDA 工程（2 层 / 4 层 / 6 层、
16P USB-C、34 通道），全部由 Agent 生成并由「本地 DRC → 客户端 DRC → 电源预算 → 导出」五道门禁校验。

00:00 开场：一句话愿望
00:35 输入：一句话 + 契约
00:53 契约：三道门禁怎么定义
01:28 生成：52 个引脚、四道闸门
01:46 产物：能直接下单的文件
02:21 多模型：11 个模型实测
02:38 拒单：知道自已做不了什么
03:31 证据：数据与展厅
03:42 怎么看：三条路线
04:07 收尾

仓库：https://github.com/dreamnotenough/wish2board

#嘉立创EDA #AI生态热身赛 #嘉立创EDA CLI API AI硬件开发工具生态热身赛 #PCB设计 #AI硬件
```

**分区**：科技 → 计算机技术（或 科技 → 电子）　**封面**：`docs/demo/covers/bili-1146x717.png`

> 时间点是按 15 张分镜卡的顺序估算的（约 17.6s/卡），**投稿前请用播放器核对一遍**再定稿；
> 若对不上，以实际画面为准改这几个数字，其余文案不用动。

## 2.5 抖音投稿信息（直接粘贴）

**标题**（≤55 字，竖版封面用）：
```
一句话，让 AI 画出 12 块能打样的 PCB
```

**简介**：
```
从一句需求到 12 块可打样的嘉立创EDA 工程（2/4/6 层、16P USB-C、34 通道），
五道门禁：本地 DRC → 客户端 DRC → 电源预算 → 导出。仓库与在线展厅见评论区置顶。
#嘉立创EDA #AI硬件 #PCB设计 #AI生态热身赛
```

**封面**：`docs/demo/covers/douyin-1080x1440.png`　**视频**：同上（抖音单文件上限更宽，8.6 MB 的 720p 最稳）

> 抖音对 AI 生成内容要求勾选「内容由 AI 生成」声明；勾选不影响审核，未勾选才可能被限流。

## 3. 投稿后把链接发我，我核对

- 页面可打开、时长显示 4:23 左右；
- 简介里赛事标签在（`Ctrl+F` 搜「热身赛」）；
- 封面不是默认灰图。

## 3.5 专题页已上线（我操作 Trae 完成）

- 地址：**https://37ogpuyyp8kixvzb7ga.traesite.cn/contest/**
- 部署 ID：`dep_6b1cb472d70511efa3bdda6f`（2026-12-12 10:41，页面加了仓库内 720p 回退源）
- 复核实测：页面 `HTTP 200 / 2,879,216 B`、视频 `HTTP 200 / 8,620,980 B`，两者 sha256 与仓库内文件**完全一致**；
  视频支持 Range（`206`），页面里的 `<video src="wish2board-demo.mp4">` 为相对路径（已不再走 jsDelivr 旧版）。


## 3.6 站点根目录也已更新（在线展厅）

- 根地址：**https://37ogpuyyp8kixvzb7ga.traesite.cn/**
- 部署 ID：`dep_6b1cb52220faabc483b2266f`（2026-12-12 10:44）
- 形态：单文件 `index.html`（2,299,543 B），12 张缩略图已 base64 内联，不依赖其它资源；
  生成命令 `DASH_INLINE=1 python tools/make_dashboard.py`
- 与 `/contest/` 互不影响（部署时明确未动该目录）。

## 4. 专题页重部署（Trae，以后改了内容再来一遍）

1. 打开 Trae CN → 侧栏「我的站点」→ 选中该站点；
2. 发一条任务：「把 `F:/嘉立创比赛/wish2board/blog/contest/` 整个目录部署到 `/contest/`」；
3. 等它返回部署 ID 与 `https://<hash>.traesite.cn/...` 地址；
4. 把地址发我，我用 `curl -o /dev/null -w "%{http_code} %{size_download}"` 复核页面与图片字节
   （平台上单文件上限 10 MB，专题页 2.88 MB 没问题）。

## 5. 赛事要求对照（自查用）

| 要求 | 现状 |
|---|---|
| 用嘉立创EDA（专业版）产出可打开的工程 | ✅ 每块板 `cases/<id>/out/<name>.eprj3`，交付目录同步 |
| 交付制造文件 | ✅ Gerber / BOM / CPL 每板一套 |
| 有确定性校验 | ✅ 38 条规则、49 项自检，`python agent/selftest.py` 全通过 |
| 视频发布 + 带赛事标签 | ⏳ 素材齐备（`docs/demo/` + `covers/`），按本文件第 2/2.5 节投稿 |
| 代码开源 | ✅ `github.com/dreamnotenough/wish2board` |
