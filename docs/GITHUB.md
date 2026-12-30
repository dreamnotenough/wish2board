> **早期仓库设置记录。** 下方的站点地址、版本号和操作命令均为历史示例。当前资料请查看[播放页](https://dreamnotenough.github.io/wish2board/)、[桌面版发行说明](https://github.com/dreamnotenough/wish2board/releases/tag/v1.2.0)、[提交前核对](submit-checklist.md)和[硬件复查](KNOWN_ISSUES.md)。

# GitHub 仓库设置（一次性，需有 push 权限的账号执行）

仓库内容已就绪；只剩「仓库资料」是网页/API 才能改的，本机 agent 的写 API 被安全策略挡住，请手动跑一次：

## 1. 仓库简介 / 主页 / 话题

```bash
gh repo edit dreamnotenough/wish2board \
  --description "一句话许愿 → 可直接打样的嘉立创EDA 工程：Agent 生成 .eprj3 + Gerber/BOM/CPL，五道确定性门禁（生成/本地 DRC/客户端 DRC/电源预算/导出）。12 块板，2/4/6 层。" \
  --homepage "https://37ogpuyyp8kixvzb7ga.traesite.cn/contest/" \
  --add-topic easyeda,jlcpcb,pcb-design,gerber,eda,ai-agent,llm,hardware-design,python,automation
```

没有 `gh` 的话，在网页 **Settings → General** 里填同样三项（话题在 About 右侧齿轮里）。

## 2. 发布 v1.0.0（可选，但评审喜欢）

```bash
gh release create v1.0.0 --title "v1.0.0 · 12 块可打样板 + 五道门禁" --notes-file docs/release-notes-v1.0.0.md
```

`docs/release-notes-v1.0.0.md` 已按「做了什么 / 怎么复核 / 已知限制」写好。

## 3. 仓库瘦身（可选）

`.git` 约 970 MB，历史里有早期视频与 Gerber 包。不影响 clone 后使用，但想干净可以：

```bash
# 只拉最近一次提交（评审场景够用）
git clone --depth 1 https://github.com/dreamnotenough/wish2board.git
```

## 4. 当前仓库内容（已就绪）

| 内容 | 位置 | 状态 |
|---|---|---|
| 12 块可打开工程 + 制造文件 | `cases/<id>/out/` | ✅ |
| 逐板交付清单与哈希 | `docs/DELIVERY.md`、`tools/check_delivery.py` | ✅ |
| 已知残余与判定依据 | `docs/KNOWN_ISSUES.md` | ✅ |
| 决策记录 | `docs/PROGRESS.md §3.45` | ✅ |
| 里程碑 | `CHANGELOG.md` | ✅ |
| CI（selftest 49 项 + 语法检查） | `.github/workflows/selftest.yml` | ✅ 最近 3 次全绿 |
| 专题页 / 在线展厅 | https://37ogpuyyp8kixvzb7ga.traesite.cn/contest/ | ✅ |
