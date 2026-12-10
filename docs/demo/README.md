
## 线上更新（2026-12-10）
- 展厅页 `blog/contest/index.html` 的视频用 jsDelivr CDN（`@main`），换配音后不需要重新部署页面：
  `curl -s "https://purge.jsdelivr.net/gh/dreamnotenough/wish2board@main/docs/demo/wish2board-demo-720p.mp4"`
  实测 purge 后 CDN `Content-Length` 由 8,844,411 → **8,596,756**（云健新配音 720p）。
