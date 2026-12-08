# 多层板相关的公开数据与基准（本项目查过、也划了边界）

这份清单服务两件事：一是给「四层板」找参考拓扑，二是让评审看到本项目知道别人怎么做、且**没有**拿别人的板子冒充自己的产出。
检索时间 2026-12-07，全部是公开仓库/论文/索引页。

## 一、可用的公开数据

| 名称 | 里面有什么 | 许可/规模 | 本项目怎么用 | 不能怎么用 |
| --- | --- | --- | --- | --- |
| [PCBKit](https://pcbkit.io/boards) | 开源 KiCad 工程索引，可按层数、器件、封装筛（4 层、6 层、8 层都有实例，如 6 层 957 器件的 meshSat、6 层 Glasgow） | 各工程自带许可（MIT/BSD/CERN-OHL 等） | 只看**叠层习惯、平面划分、板框与安装孔位置**这类拓扑共识 | 不下载图纸改个名字当自己的案例；不把它们塞进 `cases/` |
| [PCB-Bench](https://github.com/digailab/PCB-Bench)（ICLR 2026） | 约 3,700 条专家标注文本题（1,800+ 问答 + 选择题）+ 约 500 道图文题 + 真实设计产物 | 研究基准 | 借它的**任务切分**：放置、布线、规则合规分开评，这正是本项目「闸门」拆分的依据 | 不把它的题目当作本项目的测试集去刷分 |
| [pcb-layout-vlm](https://github.com/Ssbullock/pcb-layout-vlm) | 1,000+ 块开源 KiCad 板（2L–16L）训练的布局模型 + 100 块盲测集 | 开源 | 说明「多层不等于更难评」，盲测集思路可用于本项目给四层板定验收 | 不复制模型权重与训练数据 |
| [pcbworld](https://github.com/lgai-research/pcbworld) | 合成 PCB 数据集生成器（网格 / 多引脚，2 层为主），输出 `.kicad_pcb` + 设计规则 | 开源 | 需要扩测试样本时可生成合成板，**必须标注「合成」** | 不把合成板当真实工程证据 |
| [AiEDA](https://arxiv.org/html/2511.05823v1) 提到的 CircuitNet / iDATA | 芯片后端（physical design）数据集 | 研究 | 只作方法论参考：它的「原始数据 + 特征数据分离」提示本项目报告里要保留原始输出（本项目已保留 build.log、drc-*.json） | 芯片数据集不适用于 PCB，不混用 |

## 二、本项目自己已有的「数据集」是什么

不是网上下的，是**本机跑出来的**：

- `cases/A|B|D/out/`：`.eprj3` 工程、Gerber（14 个文件）、BOM、截图、`build.log`、`drc-local.json`、`drc-client.json`、`pour-L15/L16.json`；
- `cases/*/report.json`：每道闸门的结论与耗时，报告 HTML 由它生成，数字不可手改；
- `cases/trae/*.json`：两个 Agent 宿主模型产出的契约 + 本项目方的校验结果。

这三类东西合起来才是「证据链」，公开数据集只能用来**校准判断**，不能替本项目做证。

## 三、四层板这次实测到哪一步（案例 D）

- 生成：`board.layers = 4` → 客户端确认铜层 1/2/15/16 为启用、17/18 关闭（`pcb_Layer.getAllLayers()` 实查）；
- 平面：GND@内层15、VBAT@内层16 的铺铜**边界**已写入工程（`pour-L15.json` / `pour-L16.json`）；
- 卡点：`rebuildCopperRegion()` 在当前版本（4.1.126）对纯 API 创建的覆铜返回 `undefined`（官方 API 文档也写了这一点），**填充未生成**；
- 结论：案例 D 的内层由 `tools/pour_fill.js` 填出（L15 116 块 / L16 84 块），报告里「内层铺铜」一栏显示「通过」。

## 四、下一步（如果要把四层做成 proven）

1. 在客户端里手动重建一次铜皮，把 `pouredCount > 0` 的截图与 `pcb_PrimitivePoured.getAll()` 输出存进 `cases/D/out/`；
2. 跑客户端 DRC，确认内层平面不引入新的 clearance 违规；
3. 把这套流程写成 `verify.py` 的一个可选步骤，并要求「填充数 > 0」才算过闸门；
4. 过了以上三条，才把 `compose.check_feasible` 的 4 层从「允许」升级为「proven」，README 才改口径。

## 六、已经下到本机的数据集（2026-12-08）

六个包、约 104.7 MB，全部 SHA-256 校验通过，落盘在 `$WORKSPACE\datasets\`：

| 包 | 内容 | 大小 |
| --- | --- | --- |
| PCB 缺陷分割 test/valid | 61 张板照片 + COCO 分割标注，4 类缺陷 | 3.0 MB |
| PCB-Layout | 说明 + 两张 1080p 预览（全量 3.5 GB 未下） | 9.1 MB |
| OmniLayout-Benchmark | 1,681 个 EAGLE 板布局图的预处理/评估代码（数据暂撤） | 1.6 MB |
| DeepPCB | 1,500 对图像 + 1,504 个标注，6 类缺陷 | 91.0 MB |

复现：`python tools/fetch_datasets.py --root "$WORKSPACE/datasets"`（`--verify-only` 只校验）。
细节与许可见 [`datasets-downloaded.md`](datasets-downloaded.md)。

## 2026-12-08 补读（只读卡片与规模，不下载权重）

HF 镜像 `hf-mirror.com` 上按 `pcb` 关键词检索 40 条，逐条看卡片后真正相关的只有三类：

| 数据集 | 规模 | 字段 | 能用来做什么 | 许可 |
|---|---|---|---|---|
| `keremberke/pcb-defect-segmentation` | 189 张（train 128 / valid 25 / test 36） | YOLO 分割标签，4 类：`dry_joint`、`incorrect_installation`、`pcb_damage`、`short_circuit` | 给我「外观类检查」做对照集——现有 18 条规则里 D6xx 只查铺铜/无网络，缺虚焊与元件装错 | Roboflow 导出（CC BY 4.0 系） |
| `ParsaVictor/pcb-component-detection` | 1K–10K 张 | YOLO 检测框，电阻/电容/IC/二极管等 | 训练「板上到底有没有这颗器件」的视觉复核，补位号对账之外的实物核对 | other（卡片标 other，需逐个确认） |
| `SoccerNet/SN-PCBAS-2026` | 1k+ 下载 | 足球转播 PCB 事件（pass/clear/ball 之类） | **无关**：PCB 是 pitch-control-board 的缩写，不是电路板 | — |

另外两条容易误命中的：`zpn/pcba_686978` 是 MoleculeNet 的 PubChem BioAssay 生物活性数据；`ALIENS232/PCBench` 是 LLM「前提批判」评测。
两类都与电路板无关，已从候选里剔除，避免下次重复检索。

**结论**：真正缺的不是更多图片集，而是**带网表的多层工程样本**。公开可下载的 PCB 图像数据集只覆盖「外观缺陷」，
不覆盖「原理图↔PCB 一致性」，所以我的主线仍是自己造 IR + 双 DRC；图像集只在将来做「实物复核」时才有用。
