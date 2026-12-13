> **历史记录，已由第二版替代。** 当前安装、参赛、视频和安全限制请以[项目首页](../README.md)、[实测数据](../docs/replay.md)和[硬件复查](../docs/KNOWN_ISSUES.md)为准。下文旧版参数、发布状态与下单结论均不再适用。

# 数据集：规则、案例、模型

本目录是「可核对的中间产物」——不是外部下载的数据，而是**本项目自己跑出来的**结构化结果，
每个字段都能对上仓库里的原始输出。用 `python tools/make_dataset.py` 重新生成，内容由代码与产物决定，不手填。

| 文件 | 行数 | 内容 | 来源 |
| --- | --- | --- | --- |
| [`rules.csv`](rules.csv) | 38 | 5 道闸门 + 6 个契约字段 + 14 条 DRC 规则 + 9 项电源核算 | `agent/pipeline.py`、`agent/contract.py`、`easyeda-eprj3/scripts/lib/drc.js`、`agent/power.py` |
| [`cases.csv`](cases.csv) | 4 | 四个案例的状态、耗时、模型、引脚、DRC、产物字节数 | `cases/*/report.json`、`cases/C/refusal.json` |
| [`models.csv`](models.csv) | 11 | 9 个 API 模型 + 2 个宿主（Trae）记录 | `agent/matrix/matrix.csv`、`cases/trae/*.json` |

## 字段说明

**rules.csv**

| 列 | 含义 |
| --- | --- |
| `layer` | 规则所属层：`pipeline_gate` / `contract` / `drc` / `power` |
| `code` | 规则编号（闸门 G1–G5、契约字段 CT_*、DRC 用 D001–D014、电源核算 P01–P09） |
| `level` | `error` 阻断出图；`warn` 只提示 |
| `weight` | DRC 扣分权重（仅 `drc` 层有值） |
| `title` / `description` | 规则名与判定口径 |
| `source` | 规则定义所在的文件 |

**cases.csv**

| 列 | 含义 |
| --- | --- |
| `case` | A / B / C / D |
| `status` | `ok` 生成通过（含内层已填）、`refused` 拒单；历史值 `planes-unfilled` 已不再产生 |
| `seconds` | 端到端秒数（模型解析 + 生成 + 检查 + 导出） |
| `netcheck` | 原理图 ↔ PCB 网表一致性结论 |
| `drc_errors` / `drc_warnings` / `drc_score` | 本地 6 mil 规则引擎结果 |
| `gerber_bytes` / `bom_bytes` | 产物字节数，可与 `cases/<id>/out/manufacture/` 对账 |
| `refusal_reasons` / `alternatives` | 拒单案例的理由条数与替代方案条数 |

**models.csv**

| 列 | 含义 |
| --- | --- |
| `vendor` / `model` | 厂商与模型名（含版本或倍率后缀） |
| `host` | 调用宿主：`API（OpenAI 兼容口）` 或 `Trae CN 3.4.24` |
| `case` | 跑的案例编号 |
| `latency_s` / `tokens` | 首答时延与 token 消耗（宿主侧无 token 统计，留空） |
| `verdict` | `PASS` / `FAIL`，判定口径见 [`../docs/models.md`](../docs/models.md) |
| `evidence` | 原始记录路径 |

## 复现

```bash
python tools/make_dataset.py      # 重算三个 CSV
python agent/selftest.py          # 46/46
```

## 与外部公开数据集的关系

公开数据（PCBKit、PCB-Bench、pcb-layout-vlm、pcbworld 等）解决的是「模型见过多少板」；
本目录解决的是「**这份作品到底判了什么、凭什么判**」。两者的清单与对比见
[`../docs/datasets.md`](../docs/datasets.md)。

许可：与本仓库一致（MIT）。数据由本项目实测产生，引用请注明仓库地址与运行日期。
