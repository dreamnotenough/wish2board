# 视频工具调研：素材、配音、字幕、剪辑宿主

这一页记录「做演示视频时到底能用什么」，以及每个选项**实测到哪一步**。
只写跑过的和查过文档的，没验证的一律标「未验证」。

## 1. 直接结论

| 环节 | 用的什么 | 状态 |
| --- | --- | --- |
| 画面 | `docs/demo-slides.html` 11 页 → 无头 Edge 截图 1920×1080 | 已用，可重建 |
| 配音 | `edge-tts`（微软 Edge TTS，`zh-CN-YunxiNeural`，语速 +6%） | 已用，11 段 179.6 s |
| 字幕 | 按旁白原文切句 + 实测配音时长排轴（**不用语音识别**） | 已用，53 条 |
| 合成 | `ffmpeg` 7.1（`imageio_ffmpeg` 自带）+ `loudnorm -16 LUFS` | 已用，QC 五项全过 |
| 剪辑宿主 | **剪映专业版 11.6 + `jianying-tool` 0.5.0** 生成可编辑草稿 | 草稿已建，导出需人工点一次 |
| 素材库 | Pexels / Pixabay API（免费 key） | 未用，需你申请 key |

## 2. 剪映自动化：四条路，只有一条对得上 11.6

| 方案 | 支持版本 | 实测结论 |
| --- | --- | --- |
| [pyJianYingDraft](https://github.com/GuanYixuan/pyJianYingDraft) ★5.2k | 草稿生成 ≤5.9 模板模式；批量导出到 6 | **不能用**：剪映 6+ 起 `draft_content.json` 加密，11.6 打不开 |
| **[jianying-tool](https://pypi.org/project/jianying-tool/) 0.5.0** | 宣称 11.x 原生封装草稿，基线 11.4.2 | **已用**：本机 11.6.0.14552 建草稿成功，主轨/字幕/音频都对 |
| jy-draftc + [jianying-edit-mcp](https://lobehub.com/zh/mcp/g-ggbond-jianying-edit-mcp) | 版本锁 11.6.0.14552 | 未试：要先下 exe 并配 MCP，属于备选 |
| [EastMG/dsh-jianying-mcp](https://github.com/EastMG/dsh-jianying-mcp) | 要求剪映 **11.9.1+** | 不能用：版本不够，升级要你同意 |

`jianying-tool` 的两个坑：

1. **会猜错安装目录**。默认找 `%LOCALAPPDATA%\JianyingPro\Apps`，本机实际在 `F:\JianyingPro`，必须给环境变量：

   ```bash
   export JIANYING_INSTALL_ROOT="F:/JianyingPro"
   export JIANYING_DRAFT_ROOT="E:/剪映/JianyingPro Drafts"
   export JY_INSTALL_DIR="F:/JianyingPro/11.6.0.14552"
   jianying probe    # installed_version 11.6.0.2f57466b453 才算认到
   ```

2. **`append-video` 不给 `--track` 会另起一条 `overlay` 轨**。第一版草稿就是这么废掉的：11 段画面被拆成 `main_video` 1 段 + `overlay` 10 段。加上 `--track main_video` 才是单轨顺序排。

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
