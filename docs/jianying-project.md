> **早期版本记录。** 当前版本请查看[项目首页](../README.md)、[参赛演示](https://dreamnotenough.github.io/wish2board/)与[复现步骤](reproducibility.md)。

# 剪映工程（v4，带真实转场）

这一版不是「用程序拼出来的视频」，而是**在剪映里可继续编辑的工程**：13 段画面、11 个转场材质、53 条字幕、1 条旁白音轨。打开剪映就能看到时间线上的转场标记，改字、换转场、调时长都在剪映里做。

## 工程在哪

```
$JIANYING_DRAFT_ROOT\WishBoard 演示 v4
```

剪映首页「本地草稿」里显示为 `WishBoard 演示 v4`（第一张卡）。双击打开 → 右上角「导出」。

## 工程里到底有什么

| 项 | 数量 | 说明 |
| --- | --- | --- |
| 视频段（main_video 轨） | 13 | 每段时长 = 该页旁白时长 + 0.7 s，合计 165.1 s |
| 转场（transitions 材质） | 11 | 叠化 / 左移 / 上移 / 闪白 / 右移 / 下移 / 模糊 / 翻页 循环，各 0.5 s |
| 字幕（subtitle 轨） | 53 条 | 来自 `docs/demo/vo/narration.srt`，与旁白逐句对齐 |
| 音频（audio 轨） | 1 条 | `docs/demo/vo/narration.mp3`，起点 0 |

自检方式（不打开剪映也能核对）：

```bash
export JIANYING_INSTALL_ROOT="$JIANYING_INSTALL_ROOT"
export JIANYING_DRAFT_ROOT="$JIANYING_DRAFT_ROOT"
export JY_INSTALL_DIR="$JY_INSTALL_DIR"

python -m jianying_tool.cli inspect "$JIANYING_DRAFT_ROOT/WishBoard 演示 v4" --json
# 期望：videos 13 / transitions 11 / texts 53 / audios 1，track_types = audio,text,video
```

## 怎么重建

```bash
# 1) 逐页出静帧（无转场、无进度条，转场交给剪映）
python tools/make_slides_frames.py --out "$TEMP/jyclips/frames"

# 2) 每页渲染成一个 30 fps 的 mp4（时长 = 旁白 + 0.7 s）
python tools/make_jianying_clips.py --frames "$TEMP/jyclips/frames" --out "$TEMP/jyclips"

# 3) 在剪映里建工程：13 段 + 11 转场 + 字幕 + 旁白
bash tools/make_jianying_draft.sh
```

`tools/make_jianying_draft.sh` 里写死了环境变量（`JIANYING_INSTALL_ROOT` / `JIANYING_DRAFT_ROOT` / `JY_INSTALL_DIR`），因为本机剪映装在 `$JY_INSTALL_DIR`，草稿根在 `$JIANYING_DRAFT_ROOT`，而 `jianying-tool` 默认找的是 `%LOCALAPPDATA%` 下的路径。

## 关于「自动导出」这件事

`jianying-tool` 有 `export` 子命令，会驱动剪映自己的导出对话框。本机实测两次都失败，原因是**窗口捕获不到编辑器**：

```
export failed: clicked the result card but no editor appeared within 30s
export failed: search field: the point (1215, 740) belongs to hwnd=266404,
               not the window we captured (hwnd=9376068)
```

第二次之后剪映确实能开，但工程加载慢于工具的 30 s 等待；而前台抢占又被别的窗口干扰。所以导出这一步留给人工点一次（右上角「导出」→ 1080p / 30 fps / 建议码率「推荐」）。

导出的成片和 `docs/demo/wish2board-demo.mp4`（ffmpeg 版，3:42 / 20.7 MB）应当基本一致——差别只在转场是剪映原生材质，观感更接近「真剪的」。

## 和 ffmpeg 版的关系

| | ffmpeg 版 `docs/demo/wish2board-demo.mp4` | 剪映工程 v4 |
| --- | --- | --- |
| 生成方式 | 脚本合成（xfade + 进度条 + 响度归一） | 剪映时间线（原生转场材质） |
| 时长 | 4:33.8 | 约 2:46（剪映按旁白时长排，转场重叠会再短一点） |
| 优点 | 一条命令可复现、体积小（20.7 MB）、已过 QC | 可人工继续精修、转场是平台原生效果 |
| 缺点 | 转场是 ffmpeg 实现的近似 | 需要人工点一次导出 |

两份都在，评审想看哪个都行；提交页填的是上传到视频平台的那一条。

## 本轮追加（v4 的动效层）

在已经建好的 `WishBoard 演示 v4` 上又叠了两层真实剪辑动作，全部用 `jianying-tool` 写进草稿，不是渲染后拼接：

| 动作 | 命令 | 结果 |
| --- | --- | --- |
| 逐段缓慢推拉（Ken Burns） | `jianying keyframe --property scale --time 0/尾帧 --value 1.0/1.05` | 13 段各两个关键帧，奇偶段方向相反，避免同向单调 |
| 统一调色滤镜 | `jianying filter --name 清晰 --intensity 35` | 13 段全部挂上「清晰」滤镜（`materials.effects = 13`），保证整体质感一致 |
| 转场 | `jianying transition`（11 处） | 叠化 / 左移 / 上移 / 闪白 / 右移 / 下移 / 模糊 / 翻页 循环 |

`draft_content.json` 实测：`videos 13 · transitions 11 · texts 53 · audios 1 · effects 13`，13 段均带 `common_keyframes`。

改动前把草稿备份到 `WishBoard 演示 v4-bak`（同目录），若这版动效不合口味，直接删 v4、把备份改名回来即可。

