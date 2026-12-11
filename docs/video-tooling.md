# 视频工具调研：素材、配音、字幕、剪辑宿主

这一页记录「做演示视频时到底能用什么」，以及每个选项**实测到哪一步**。
只写跑过的和查过文档的，没验证的一律标「未验证」。

## 1. 直接结论

| 环节 | 用的什么 | 状态 |
| --- | --- | --- |
| 画面 | `docs/demo-slides.html` 11 页 → 无头 Edge 截图 1920×1080 | 已用，可重建 |
| 配音 | Kokoro v1.0（`zm_yunxi` 云希，Apache-2.0）+ edge-tts 备选 | 已用；样音 `docs/demo/voice-samples/` |
| 字幕 | 按旁白原文切句 + 实测配音时长排轴（**不用语音识别**） | 已用，53 条 |
| 合成 | `ffmpeg` 7.1（`imageio_ffmpeg` 自带）+ `loudnorm -16 LUFS` | 已用，QC 五项全过 |
| 剪辑宿主 | **剪映专业版 11.6 + `jianying-tool` 0.5.0** 生成可编辑草稿 | 草稿已建，导出需人工点一次 |
| 素材库 | Pexels / Pixabay API（免费 key） | 未用，需自行申请 key |

## 2. 剪映自动化：四条路，只有一条对得上 11.6

| 方案 | 支持版本 | 实测结论 |
| --- | --- | --- |
| [pyJianYingDraft](https://github.com/GuanYixuan/pyJianYingDraft) ★5.2k | 草稿生成 ≤5.9 模板模式；批量导出到 6 | **不能用**：剪映 6+ 起 `draft_content.json` 加密，11.6 打不开 |
| **[jianying-tool](https://pypi.org/project/jianying-tool/) 0.5.0** | 宣称 11.x 原生封装草稿，基线 11.4.2 | **已用**：本机 11.6.0.14552 建草稿成功，主轨/字幕/音频都对 |
| jy-draftc + [jianying-edit-mcp](https://lobehub.com/zh/mcp/g-ggbond-jianying-edit-mcp) | 版本锁 11.6.0.14552 | 未试：要先下 exe 并配 MCP，属于备选 |
| [EastMG/dsh-jianying-mcp](https://github.com/EastMG/dsh-jianying-mcp) | 要求剪映 **11.9.1+** | 不能用：版本不够，升级要读者同意 |

`jianying-tool` 的两个坑：

1. **会猜错安装目录**。默认找 `%LOCALAPPDATA%\JianyingPro\Apps`，本机实际在 `$JIANYING_INSTALL_ROOT`，必须给环境变量：

   ```bash
   export JIANYING_INSTALL_ROOT="$JIANYING_INSTALL_ROOT"
   export JIANYING_DRAFT_ROOT="$JIANYING_DRAFT_ROOT"
   export JY_INSTALL_DIR="$JY_INSTALL_DIR"
   jianying probe    # installed_version 11.6.0.2f57466b453 才算认到
   ```

2. **`append-video` 不给 `--track` 会另起一条 `overlay` 轨**。第一版草稿就是这么废掉的：13 段画面被拆成 `main_video` 1 段 + `overlay` 10 段。加上 `--track main_video` 才是单轨顺序排。

`jianying export` 是驱动剪映自己的导出对话框，要求剪映在**前台且可捕获**；当时前台是 WPS/浏览器，工具拒绝点：
`export failed: ... the point (699, 809) belongs to hwnd=..., not the window we captured`。
所以导出这一步留给人工点一次，见 [`jianying-project.md`](jianying-project.md)。

## 3. 万兴喵影（Filmora）：有 skill，但版本对不上

[github798383392/dsh-skill-filmora-2026](https://github.com/github798383392/dsh-skill-filmora-2026)（MIT，2026-10）
是给 DSH 的 Filmora 计划驱动剪辑 skill：GUI 自动化 + 截图核对 + `qc_export.py`（时长/分辨率/帧率/音轨电平/黑场/冻帧 + 9 帧接触表）+ `wfp_probe.py` 读 `.wfp/.wfpx`。
它面向 **Filmora 15 / 万兴喵影 2026**，本机是 **2025（14.11.1.15301）**，UI 不一致，未验证；
喵影本身没有公开 API，只能靠 GUI 自动化。

## 4. 素材自动获取 / 生成

| 类型 | 工具 | 说明 |
| --- | --- | --- |
| 免版权图/视频 | [Pexels API](https://www.pexels.com/api/)、[Pixabay API](https://pixabay.com/api/docs/) | 免费 key，可搜图/视频，带 license 与 credit 要求；未申请，未用 |
| 聚合封装 | `@lacspace/stockmedia`（npm） | 一个接口同时查 Pexels + Pixabay，支持方向/分辨率/时长过滤；未验证 |
| skill | `video-asset-sources` | 97 个素材库的可用性/许可测试，含 37 个免 key 查询；未在本项目使用 |
| 生成图 | 本机 `generate_image`（gemini-3.1-flash-image） | 可用于封面/示意图；本项目封面用的是真实截图，没生成 |
| 配音 | `edge-tts`（本机已装） | 免费、中文音色多；要真人声得上 CosyVoice/Fish-Speech（需权重） |
| 字幕 | `faster-whisper`（本机已装） | 只用作复核；**正式字幕按旁白原文排**，避免把「嘉立创 EDA」听成「家里创意带」 |

> 本项目最终**没用外部素材**：所有画面都是自己写的放映页 + 真实截图（产物、报告、PCB），
> 因为评审要核对的正是这些原始产物，套用库存素材反而降低可信度。
> 素材库留给「片头/转场/背景」这类纯装饰位，需要 key 时再接。

## 5. 这一套的复现命令

```bash
python tools/make_voiced_video.py    # 画面 + 配音 + 字幕 + 合成
python tools/qc_video.py             # 五项质检 -> docs/demo/qc-report.json + contact-sheet.png
bash tools/make_jianying_draft.sh    # 同内容生成为剪映可编辑草稿
```

## 6. 参考风格：控制台直播（视频号那条片子）

用户给过一条参考片（微信视频号，`weixin.qq.com/sph/AmF91EEsdw`，浏览器抓不到内容，是在他电脑上逐帧看的）。
它讲的是同一类事——CLI 全自动画板——风格是「控制台直播 + HUD」，拆开看是这几个元素：

| 元素 | 参考片里的样子 | 本片怎么落地 |
| --- | --- | --- |
| 底与卡片 | 近黑底 + 一张圆角控制台卡片 | `--bg:#05080E` / `--card:#0B1420` / 1px `#1B2A3E` 描边 |
| 顶栏 | 品牌 + 小字元信息 + 琥珀色实时计数 | `DREAMEDA·WISHBOARD` + `CLI 4.1.126 \| …` + `NN.Ns \| NN%` |
| 步骤标签 | `1 API / 2 原理图 / 3 12层PCB / 4 制造包 / 5 3D预览`，当前项胶囊高亮 | `1 契约 / 2 生成 / 3 体检 / 4 交付 / 5 边界`，按页分组高亮 |
| 标题 | 步骤号 + 一句话结论 | `01_`…`11_` 前置琥珀数字 |
| 底栏 | 一行 `$ lceda-pro invoke …` 日志 + 着色结果 | 每页一条真实命令 + 同页关键产物数字 |
| 数据卡 | 三张 `8 SHEETS / 12 LAYERS / 0 CLICKS` | 封面 `52 引脚 / 4 道闸门 / 9 模型` |
| 动 | 计数在跑、进度条在走 | 每段底部青绿进度条（ffmpeg `drawbox w=iw*t/hold`）+ 缓推 |
| 异常节拍 | 红色告警条 + 「AI 如何自救」 | 案例 C 拒单页：4 条理由 + 3 条替代，12.4 秒出结论 |

没有照搬的部分：参考片全程是「成功流水账」，本片保留一条**拒单**主线（做不了就说做不了），
以及「模型只负责听、判定交给规则」的立场——这是评分里更难被替代的点。


---

## 附：2026-12 这轮全网再扫一遍（skill / 插件）

目标是把「视频要真剪」这件事尽量自动化。下面这些是这轮新查到、并且和本机条件相关的。**没有一条是照抄的，列在这里是为了说明为什么最后选 jianying-tool。**

| 项目 | 是什么 | 与本机的关系 |
| --- | --- | --- |
| [isYangs/jianying-editor-skill](https://github.com/isYangs/jianying-editor-skill) ★577 | 剪映 AI 自动化 Skill：写文案→配音→字幕→选音乐→特效→导出全流程 | 思路一致，但它按 `%LOCALAPPDATA%` 路径找剪映；本机装在 `$JIANYING_INSTALL_ROOT`，需要改配置 |
| [GuanYixuan/pyJianYingDraft](https://github.com/GuanYixuan/pyJianYingDraft) ★5,118 | 剪映草稿生成/导出库，451 个转场枚举 | 已装（`pyJianYingDraft`），`jianying-tool` 的转场名就来自它 |
| [EastMG/dsh-jianying-mcp](https://github.com/EastMG/dsh-jianying-mcp) | 剪映 MCP 桥（27 工具），真开剪映、真改工程、真导出 | **要求剪映 11.9.1+**，本机 11.6.0.14552，升级需用户同意，本轮不动 |
| [Xanthus-Sanslab/jianying-ai-mcp](https://github.com/Xanthus-Sanslab/jianying-ai-mcp) | 剪辑规划与草稿执行分离，`build_draft` 默认 dry-run | 基线是剪映 10.0.5，版本对不上 |
| [qingpingwang/capcut-agent](https://github.com/qingpingwang/capcut-agent) ★58 | LangGraph + Flask 的对话式剪映助手，草稿同步路径按 macOS 写的 | 架构可借鉴，Windows 路径要改 |
| [Takumi500/ffmpeg-skill](https://github.com/Takumi500/ffmpeg-skill) / [ffmpeg-skill (npm)](https://www.npmjs.com/package/ffmpeg-skill) | 给 agent 用的 ffmpeg skill：42 个工具 + MCP + 自检报告页 | 本项目这一版 `make_voiced_video.py` 就是同类思路的轻量实现，暂不引入第二套 |
| [browser-use/video-use](https://github.com/browser-use/video-use) | 把剪辑拆成 agent 可调用的工程步骤（转写→切分→调色→字幕→自评） | 依赖 ElevenLabs key，本项目不需要 |

结论没变：**剪映 11.6 这条线，`jianying-tool` 是唯一能把「13 段 + 11 个原生转场 + 字幕 + 音轨」写进真实草稿的现成方案**；导出那一步本机自动化不稳，留人工点一次。等哪天剪映升到 11.9.1+，`dsh-jianying-mcp` 可以整条接进 DSH（含导出）。

## 拼接事故与修法（2026-12）

成片从 222 s 被截成 51.57 s，只留下前三页。原因是 `xfade` 链的 `offset` 正好落在上一段
的最后一帧：没有余帧可混合，第三处拼接后图就停了。

修法在 `tools/make_voiced_video.py:render_clips()` —— 给除最后一段外的每段尾部用
`tpad=stop_mode=clone:stop_duration=XFADE+0.3` 克隆 0.85 s 静止帧，再把 `-frames:v`
按 `hold+tail` 重算。改完后 `video_only.mp4` 与成片都是 4:33.80，QC 五项仍全过。

> 排查顺序（下次照这个走）：先 `ffmpeg -i` 看每段 clip 时长 → 再单独跑拼接命令看
> `video_only.mp4` 的时长 → 最后才怀疑字幕/混音。

## 本地自建 skill：`video-ai-edit`

四条抖音参考片（dsh-drawai 演示、WorkRally 插件、必装 skill、AI 剪视频）看完后，把可复用的做法沉淀成本机 skill：

- 位置：`D:/DeepSeekHarness/dsh-home/skills/video-ai-edit/`
- 内容：`SKILL.md`（六步流水线 + 踩过坑的参数默认值 + 自检清单）、`scripts/check_env.py`（ffmpeg / PIL / edge-tts / faster-whisper 自检）
- 参考实现：本仓库 `tools/make_voiced_video.py`、`tools/qc_video.py`
- 学到并写进 skill 的四条：顶部章节进度条、重点高亮字幕（不是整句同色）、卡点音效只放开场/转折/结论、双版封面（16:9 + 9:16）

## 2026-12-08 第三轮：按「AI 剪视频」那套结构升级

| 改动 | 做法 | 位置 |
|---|---|---|
| 顶部章节条 | 13 段（页数）横条，当前段琥珀、段内青色进度随时间填充 | `tools/make_voiced_video.py:render_clips` 的 `drawbox` 链 |
| 字幕高亮 | 改烧 `.ass`，用正则把数字/英文/单位染成琥珀 `#F2B33C`，其余白色；字号 20→62 | `build_ass()` |
| 卡点音效 | 只放三处：开场 0.05 s、拒单页起点、结论页起点 | `build_audio()` 的 `beat` |
| 双版封面 | `docs/images/cover-16x9.png`（1920×1014，取自放映页首页并裁掉提示条）、`cover-9x16.png`（1080×1920，PIL 合成） | 同目录 |

重建后：3:44.43 / 1920×1080 / 30 fps / 20.7 MB，QC 五项全过。

## 30 秒动效样片（2026-12-08）

`docs/demo/motion-30s.mp4` 是「每帧重画」的版本，不是幻灯片加转场：

| 项 | 值 |
|---|---|
| 生成脚本 | `tools/make_motion_sample.py`（PIL 逐帧 900 帧，无 numpy） |
| 规格 | 1920×1080 / 30 fps / 30.00 s / 1.98 MB / H.264 + AAC |
| 场景 | 标题左入 → 契约六字段依次弹入 → 五道闸门点亮 + 进度条 → 板子滑入 + 标注线生长 → 三张数字卡 |
| 动效 | ease-out 位移、背景网格缓慢滚动、顶栏页码与百分比、底部全宽进度条；**不做缩放抖动** |
| 音轨 | Cipher2 片段，淡入 1.2 s / 淡出 2.5 s，音量 0.5 |

为什么不用 drawai 的 `motion_render`：本机到它的 CDN 被限速（`motion_setup prepare` 明确报「下载 FFmpeg 超过 10 分钟仍未完成（已收到 17.8 MB）」），260 MB 的 Remotion 运行时下不来。等运行时装好（或换 `DRAWAI_RUNTIME_REGISTRY` 镜像）后，可以再用它的镜头卡重做真三维/Stripe 级动效。
