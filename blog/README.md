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
