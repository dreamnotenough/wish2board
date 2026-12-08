# 看过哪些公开数据集（读完即删）

比赛群允许「下载数据集阅览，看完删除」。这份是**读过的清单与结论**，数据本身已按约定删除。
复现：`python tools/fetch_datasets.py --root <目录>` 会按 `docs/datasets-manifest.json` 重新拉一份。

## 一、读过的

| 数据集 | 来源 | 规模 | 里面是什么 | 我拿它做了什么 |
|---|---|---|---|---|
| `keremberke/pcb-defect-segmentation` | HF（CC BY 4.0） | 36 张训练 / 若干验证，带 COCO 分割标注 | 四类缺陷：`dry_joint` 虚焊、`incorrect_installation` 装错、`pcb_damage` 板损、`short_circuit` 短路 | 对照出我的 DRC 规则缺口：**虚焊/装错属于贴装与工艺，不是几何 DRC**，所以我没有硬塞进规则表，而是在 README 的「已知限制」里写清：几何 DRC 管不到虚焊 |
| `PCB-Layout`（image-to-image, paired） | HF | 成对图像（原理图→布局 / 布局→渲染） | 同一块板的「原理图页 ↔ 布局页」配对 | 确认了一件事：**配对图数据集适合学画风，不适合学报约束**（尺寸、间距、网络都对不上），所以布局仍由我的 `place` + 布线器算，不拿它训练 |
| `OmniLayout-Benchmark` | GitHub | 基准代码与少量样例 | 布局基准的组织方式（case 目录 + 指标脚本） | 借了它的「每个 case 一个目录 + 一份指标」结构，落到我的 `cases/<id>/report.json` |
| `DeepPCB` | GitHub | 缺陷检测数据说明 | 老牌 PCB 缺陷数据集（开源版多为说明页） | 只做资料核对，没进流程 |

## 二、读出来的三条结论

1. **缺陷数据集和几何 DRC 是两条线**：前者看图判「焊得对不对」，后者算「线距够不够」。
   我的五道闸门只覆盖后者；前者我明确写进「已知限制」，没有假装能做。
2. **布局不能靠配对图学**：配对图能学配色与密度，学不到「这条线必须连到那个 pad」。所以本项目的布局是
   确定性脚本 + 客户端布线器，模型只负责把愿望翻成契约。
3. **基准的组织方式值得抄**：一个 case 一个目录、一份 JSON 指标、一条复现命令——这条已经是我仓库的骨架
   （`cases/A|B|C|D|E`、`report.json`、`python agent/pipeline.py --case ...`）。

## 三、处置

- 数据目录 `F:\嘉立创比赛\datasets` 已整目录删除（125 MB）；
- 只留下 `docs/datasets-manifest.json`（下载地址、sha256、许可证、每份的说明）与本文；
- 仓库里没有任何数据集文件。
