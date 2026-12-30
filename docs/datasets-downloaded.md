> 历史记录。文中的自检次数、工程数量和版本均对应当时的提交。当前说明见[项目首页](../README.md)和[复现记录](reproducibility.md)。

# 已经下到本机的公开数据集

> 数据不进仓库（体积大、许可各不相同），只把**下载器、校验和、来源与内容**留在这里。
> 落盘目录：`$WORKSPACE\datasets\`；清单：`$WORKSPACE\datasets\manifest.json`。

## 一、总表

| 数据集 | 来源 | 本机文件 | 大小 | SHA-256（前 16） | 许可 |
| --- | --- | --- | --- | --- | --- |
| PCB 缺陷分割（test） | HF `keremberke/pcb-defect-segmentation` | `hf/pcb-defect-segmentation/test.zip` | 1.72 MB | `fcbbfde72b63afe9` | CC BY 4.0 |
| PCB 缺陷分割（valid） | 同上 | `hf/pcb-defect-segmentation/valid.zip` | 1.28 MB | `abd5cf5ff9e276f2` | CC BY 4.0 |
| PCB-Layout（说明 + 预览） | HF `Warren-wzw/PCB-Layout` | `hf/PCB-Layout/` | 9.1 MB | `0397aeed8f8a1d2c` / `d66199307fa778dc` | 见数据集卡片 |
| OmniLayout-Benchmark（代码与清单） | GitHub `AAAAAiden/OmniLayout-Benchmark` | `github/OmniLayout-Benchmark.zip` | 1.56 MB | `4fc68f4d3b0134a9` | MIT（代码） |
| DeepPCB（经典缺陷集） | GitHub `tangsanli5201/DeepPCB` | `github/DeepPCB.zip` | 91.0 MB | `188ce2f58e0d5308` | 见仓库 LICENSE |

合计 **约 104.7 MB**。全部经 SHA-256 校验通过（`--verify-only` 可随时复验）。

## 二、每个包里到底是什么

**PCB 缺陷分割（`keremberke/pcb-defect-segmentation`）**
- `test/`：36 张 `.jpg` + `_annotations.coco.json`（79 个标注）；`valid/`：25 张 + 同格式标注。
- 四类缺陷：`dry_joint`（虚焊）、`incorrect_installation`（装错）、`pcb_damage`（板损）、`short_circuit`（短路）。
- 用途：可用来核对「外观类缺陷」的判定边界——不过它是**成品板照片**，不是设计文件，和本项目「出图前判定」是两件事，文档里已区分。

**PCB-Layout（`Warren-wzw/PCB-Layout`）**
- 仓库 61 个文件，全量 `PCB-Layout.zip` / `ORI.zip` 各约 3.5 GB（未下），本机只取 `README.md` 与两张 1080p 级预览图。
- 用途：作为「真实板子长什么样」的视觉参照，不参与判定。

**OmniLayout-Benchmark（`AAAAAiden/OmniLayout-Benchmark`）**
- 42 个条目：17 个 `.py`（预处理、渲染、几何评估）、7 个 `.json`、5 个 `.md`。
- 作者说明里写得很清楚：**1,681 个 EAGLE 板派生图，但数据集因许可复核暂时撤下**，公开的只有代码。
- 用途：借鉴它的「布局质量怎么量化」思路（重叠、线长、拥挤度），本项目 `docs/pcb-layout.md` 里的评估口径可对齐。

**DeepPCB（`tangsanli5201/DeepPCB`）**
- 4,593 个条目：3,017 张 `.jpg`（模板图 + 待检图）、1,504 个标注 `.txt`、4 个 `.png` 示意、`evaluation/` 与 `tools/` 代码。
- 1,500 对图像，6 类缺陷：开路、短路、鼠咬、毛刺、余铜、针孔。
- 用途：缺陷**定义**的权威参照（本项目的 DRC 规则文案可以对齐这些术语）。

## 三、怎么复现下载

```bash
# 下载缺失的（已存在且哈希对得上就跳过）
python tools/fetch_datasets.py --root "$WORKSPACE/datasets"

# 只校验，不联网下载
python tools/fetch_datasets.py --root "$WORKSPACE/datasets" --verify-only
```

- 脚本里每个条目都写了 `url / path / sha256 / bytes / license / note`，改地址只需改 `SOURCES`。
- 国内直连 HuggingFace 不通，脚本走 `hf-mirror.com`；GitHub 用 `codeload.github.com`（`raw.githubusercontent.com` 在部分网络下会被重置）。
- 解压：`python -c "import zipfile;zipfile.ZipFile('github/DeepPCB.zip').extractall('github/DeepPCB')"`。

## 四、和本项目的关系（诚实说明）

- **没有**把任何外部数据塞进判定链路：`agent/` 里的 49 项自检、14 条 DRC、9 项电源核算，都是本机对 `cases/*/design.json` 实算出来的。
- 这些数据集目前的作用是**参照与对标**：缺陷术语对齐 DeepPCB、布局量化对齐 OmniLayout、外观缺陷边界对齐 pcb-defect-segmentation。
- 如果后续要把「缺陷图像识别」接进来，正确做法是单独一个可选模块（输入 Gerber 渲染图 + 规则输出），不改变现有「确定性判定」的定位。

## 五、许可与再分发

- 每个包的许可见总表；**再分发前请回到原始页面核对**（尤其 HF 数据集卡片与 DeepPCB 的 LICENSE 文件）。
- 本仓库只提交下载器与说明，不提交数据本体；`datasets/manifest.json` 也在仓库之外。

## 读到的内容（2026-12-08 第二轮）

| 数据集 | 规模 | 读到的关键事实 | 对本项目有用吗 |
|---|---|---|---|
| `Warren-wzw/PCB-Layout`（HF） | **668 对**「实物照 ↔ 布局图」，人工做过空间对齐 | 论文 CDPM（arXiv 2610.03167），把「照片域 → 版图域」当图像翻译做；配套 Space 有在线 demo | 用不上做判定，但**印证了「照片和版图对不上」是普遍痛点**，正好是我们「DRC 与工艺约束」那条叙事的旁证 |
| `pcb-defect-segmentation`（HF，Roboflow 导出） | valid/test 各若干张，带分割掩膜 | 只标「焊点/走线缺陷」的像素级掩膜，YOLO 格式 | 可用于讲「缺陷检测靠视觉模型 + 数据」，与我们的规则判定互为补充 |
| `DeepPCB`（GitHub） | 1500 对模板图/测试图 | 6 类缺陷：开路、短路、毛刺、缺口、铜渣、针孔 | 同上，是「视觉质检」路线的代表数据 |
| `OmniLayout-Benchmark`（GitHub） | 布局基准 + 评测脚本 | 关注「布局合理性」的基准，不是制造可行性 | 说明业界在做「布局评分」，我们做的是「可制造性判定」，边界不同 |

**结论**：这些公开数据集解决的是「看图找缺陷 / 布局好不好看」，本项目解决的是「这份工程能不能下单」——
两者互补，不重复。这也是 `docs/positioning.md` 里那句「判定不交给模型」的行业背景。
