# 在干净环境里复现

2026 年 12 月 29 日，从[受检提交](https://github.com/dreamnotenough/wish2board/commit/d35a7c2dc0106159912413fab22d5fc2d3d4a26c)导出文件，在 Windows x64 和没有安装第三方包的 Python 3.14.5 虚拟环境中复跑。下载代码后，以下命令无需模型或 EDA 客户端。

## 运行方法

安装 Git 和 Python 3.11 或更高版本。使用 Windows PowerShell，在空目录里执行。

```powershell
git clone --depth 1 --branch v1.2.0 https://github.com/dreamnotenough/wish2board.git
Set-Location wish2board
python -m venv --without-pip .venv
.\.venv\Scripts\python.exe agent/selftest.py
.\.venv\Scripts\python.exe agent/pipeline.py --case cases/A --skip-llm --no-verify
.\.venv\Scripts\python.exe agent/pipeline.py --case cases/B --skip-llm --no-verify
.\.venv\Scripts\python.exe agent/pipeline.py --case cases/C --skip-llm --no-verify
.\.venv\Scripts\python.exe agent/pipeline.py --case cases/D --skip-llm --no-verify
.\.venv\Scripts\python.exe agent/pipeline.py --case cases/E --skip-llm --no-verify
```

## 结果

| 复查项 | 预期及本次运行记录 |
|---|---|
| 自检 | 60/60 通过 |
| A 原板 | `composed`，C5 为 4.7 µF，标称 1.021 Hz |
| B 增量改版 | `composed`，C5 为 10 µF，标称 0.480 Hz，TP1 接 OUT，板框和原器件位置保持不变 |
| C 不可行需求 | `refused`，3 条原因、2 条替代建议，输出拒绝说明页，未生成板卡 |
| D 和 E 多层设计 | 均返回 `composed`，`board.layers` 分别为 4 和 6 |

检查各案例 `replay` 目录里的 JSON。C 在预期拒绝时也返回退出码 0。详细原因、查阅路径和完整生成条件见[案例复现](../cases/)。

上述复跑只读取已保存的需求契约并检查规则与设计数据。生成原生工程、检查客户端规则与导出制造文件请见[完整回放](replay.md)。焊接、上电及实物性能仍需验证。

[2026 年 12 月 8 日的早期复跑记录](https://github.com/dreamnotenough/wish2board/blob/d35a7c2dc0106159912413fab22d5fc2d3d4a26c/docs/reproducibility.md)保留当时的自检结果与拒绝规则。
