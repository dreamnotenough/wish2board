# 剪映可编辑工程（配音 + 字幕，11 段时间线）

成片已经在仓库里：[`wish2board-demo.mp4`](wish2board-demo.mp4)（3 分 0 秒，配音 + 硬字幕）。
这一页是**可编辑版**：同样的 11 段画面、旁白、字幕全部在剪映时间线上，改词、换画面、加转场都不用从头做。

## 工程在哪

| 项 | 值 |
| --- | --- |
| 草稿名 | `WishBoard 演示 v3` |
| 路径 | `E:\剪映\JianyingPro Drafts\WishBoard 演示 v3`（`F:\yingyin\剪映\JianyingPro Drafts` 是同一处的另一条路径） |
| 剪映版本 | 11.6.0.14552（`F:\JianyingPro\11.6.0.14552`） |
| 画布 | 1920×1080 / 30 fps |
| 时长 | 180.38 s（主轨 11 段，与成片一致） |
| 画面版本 | 控制台 HUD 风格（2026-12-07 改版后的 11 页，旧草稿 v2 是改版前的画面） |
| 轨道 | `main_video` 11 段 · `subtitle` 53 条 · `bgm` 1 段 |
| 素材 | 已复制进草稿的 `media/` 目录，**草稿可整体拷走**，不依赖临时目录 |

## 怎么重新生成

```bash
python tools/make_voiced_video.py        # 先出 clips/s01..s11.mp4、vo/narration.mp3|srt
bash tools/make_jianying_draft.sh "WishBoard 演示 v3"   # 建草稿：11 段画面 + 旁白 + 字幕
```

脚本用的是 [jianying-tool](https://pypi.org/project/jianying-tool/) 0.5.0（11.x 原生封装草稿）。
它靠环境变量认安装位置，本机必须显式指定，否则会去找 `%LOCALAPPDATA%\JianyingPro\Apps` 而扑空：

```bash
export JIANYING_INSTALL_ROOT="F:/JianyingPro"
export JIANYING_DRAFT_ROOT="E:/剪映/JianyingPro Drafts"
export JY_INSTALL_DIR="F:/JianyingPro/11.6.0.14552"
```

## 导出这一步为什么要你点一下

`jianying export` 会驱动剪映自己的导出对话框，但它要求剪映窗口在前台且可捕获；
这台机器上当时前台是别的窗口（WPS/浏览器），工具拒绝点到别的窗口上：

```
export failed: first result card: the point (699, 809) belongs to hwnd=..., not the window we captured
```

所以自动导出停在「差点就能点」的位置。**手动只要三步**：

1. 打开剪映 → 首页「最近项目」里找到 `WishBoard 演示 v3`
2. 双击打开 → 右上角「导出」
3. 分辨率 1080P / 帧率 30 / 格式 mp4 → 导出到任意目录

导出的文件与仓库里的 `wish2board-demo.mp4` 内容一致（同一批画面、同一段旁白、同一份字幕），
区别只是剪映会重新编码一次。想直接用，下载仓库里那个就行，不必重导。

## 改内容怎么改

| 想改什么 | 改哪里 | 之后跑什么 |
| --- | --- | --- |
| 旁白措辞 | `docs/demo/vo/script.json` 里对应页的 `text` | `python tools/make_voiced_video.py` |
| 画面文字/表格 | `docs/demo-slides.html`（`python tools/make_slides.py` 从 `cases/*/report.json` 生成） | 同上 |
| 只调剪辑（顺序、时长、转场） | 直接在剪映里拖 | 不用跑脚本 |

改完旁白后，`vo/narration.srt` 会按新文本重排——字幕是**按旁白正文**生成的，不是语音识别，
所以不会出现「嘉立创 EDA」被听成「家里创意带」这类错字。
