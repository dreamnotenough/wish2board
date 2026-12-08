# 干净机器复跑实录（2026-12-08）

目的：证明「不是只能在我这台机器上跑」。做法是从 GitHub 全新克隆到一个空目录，只跑不依赖客户端的部分。

```bash
git clone --depth 1 https://github.com/dreamnotenough/wish2board /tmp/clonecheck
cd /tmp/clonecheck
python agent/selftest.py            # 不需要联网、不需要 EDA 客户端
python agent/pipeline.py --case cases/C --skip-llm
```

实测结果（Windows 11 / Python 3.14.5 / 无客户端会话）：

| 命令 | 输出 |
|---|---|
| `python agent/selftest.py` | **46/46 通过**（最后几条：`ok C 的 refusal.json 存在`） |
| `python agent/pipeline.py --case cases/C --skip-llm` | 生成 `refusal.json`：`status: refused`、4 条理由（`NOT_IMPLEMENTED` / `INCOMPLETE_CHAIN` / `LAYERS` / `BUDGET`）、3 条替代方案、`sec: 0.0` |

说明：
- `--skip-llm` 跳过模型调用，只用规则判定，因此**断网也能复现拒单**；
- 需要客户端的部分（生成工程、DRC、出 Gerber）在 `docs/setup.md` 里有前置条件；
- CI（`.github/workflows/`）每次 push 都跑 `selftest` + 案例 C 离线拒单，运行记录在 GitHub Actions。
