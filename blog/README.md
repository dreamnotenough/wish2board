> **早期博客部署记录。** 下方的站点和操作步骤仅供回顾。当前参赛视频请打开[播放页](https://dreamnotenough.github.io/wish2board/)，发布材料见[提交前核对](../docs/submit-checklist.md)。

# 复盘文章（发布说明）

- `wish2board-retro.md`：正文源文件，带 Hexo front-matter（title/date/tags/categories），可直接放进 Hexo 的 `source/_posts/`。
- `wish2board-retro.html`：自包含单页（图片已内嵌 base64，约 145 KB），可直接部署为静态页。
- 重新生成 HTML：`python tools/make_blog_post.py`

## 发布到 blackcore-blog.traesite.cn

站点是 Hexo 生成的（首页 `/2026/12/08/...html`、`/archives/`、`/atom.xml`）。

**路径 A：Trae Work 部署（推荐，群友验证可行）**

1. 打开 Trae Work → 进入站点项目（`blackcore-blog`）；
2. 把 `wish2board-retro.md` 放进 `source/_posts/`，或把 `wish2board-retro.html` 放进 `source/`；
3. 生成并部署：`hexo clean && hexo g && hexo d`，或在 Trae Work 的「部署」面板点一次发布；
4. 打开 <https://blackcore-blog.traesite.cn/> 核对首页出现新文章。

**路径 B：直接上传单页**

若站点只接受静态产物，把 `wish2board-retro.html` 改名为 `2026/12/08/wish2board-retro.html`
并同步 `index.html` 的文章列表；图片不必单独传（已内嵌）。

> 发布后建议在文末补一句参赛话题：`#嘉立创EDA AI生态热身赛 #嘉立创EDA CLI API AI硬件开发工具生态热身赛`。

## 发布通道（2026-12-08 实测）

本机**没有装 Trae Work 桌面版**（只有安装包 `F:/xiazai/TraeWork_CN-Setup-x64.exe`，429 MB）；装的是 `TRAE CN 3.4.24`（IDE，`F:/Trae CN/`），它的侧栏有「我的站点」入口，但点击后需要登录，自动化点不进去。

三条可走的路：

1. **Trae CN 的「我的站点」**（最贴合，域名就是 `*.traesite.cn`）
   打开 Trae CN → 左侧「我的站点」→ 用同一账号登录 → 选择 `blackcore-blog` → 新建文章，把 `blog/wish2board-retro.html` 的正文粘进去（或上传 HTML）。
2. **Trae Work 网页版**
   `https://work.trae.cn/` → 左下角 `Log in` → 登录后进入站点管理 → 上传 `blog/contest/`（目录里的 `index.html` + `wish2board-demo.mp4`）。
3. **GitHub Pages**（不依赖 Trae）
   Settings → Pages → Source: `Deploy from a branch`、分支 `main`、目录 `/ (root)`，约 1 分钟后 `https://dreamnotenough.github.io/wish2board/` 可访问；专题页会以 `blog/contest/index.html` 形式出现在 `.../blog/contest/`。

> 三种方式都需要账号动作，所以这一步留给人工；页面内容已全部生成完毕，不需要再改代码。
