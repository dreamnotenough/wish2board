> 历史记录。文中的自检次数、工程数量和版本均对应当时的提交。当前说明见[项目首页](../README.md)和[复现记录](reproducibility.md)。

# 海外同类项目与数据集：本项目看了什么、拿回什么

> 记录时间 2026-12-08。数据来自 GitHub API 与 HuggingFace 镜像检索；star 数是当时的快照。
> 目的只有两个：**对照定位**、**找可用的公开数据**。没有复制任何代码。

## 一、同类项目（按与本项目的关系排序）

| 项目 | 规模 | 它做什么 | 对本项目有用的点 | 本项目不做的点 |
| --- | --- | --- | --- | --- |
| [aklofas/kicad-happy](https://github.com/aklofas/kicad-happy) | ★1,915 | 给 KiCad 的「AI coding agent skills」：让 Claude 等 Agent 读原理图、改封装、跑检查 | 把能力做成 skill、按任务拆分，这条路和本项目给 DSH 写的 skill 一致 | 它绑定 KiCad；本项目的输入是 `.eprj3` 与嘉立创 CLI |
| [salitronic/eda-agent](https://github.com/salitronic/eda-agent) | ★456 | MCP server，让 AI 驱动一个开着 Altium 的会话 | 「宿主 + MCP + 会话」的接法可借鉴 | Altium 专有，且要人开着 GUI |
| [oaslananka/kicad-mcp-pro](https://github.com/oaslananka/kicad-mcp-pro) | ★284 | KiCad 的 MCP server（原理图/PCB 读写、DRC） | 工具面拆得细（读/写/检查分开） | 同上，不跨到嘉立创 |
| [Shaurya-Sethi/circuitron](https://github.com/Shaurya-Sethi/circuitron) | ★132 | Agentic PCB 设计加速器：生成→规划→布局 | 它的阶段划分（plan/layout/route）与本项目的「契约→生成→检查→交付」可对照 | 本项目没验证过它的产物，不引用其结论 |
| [LGAI-Research/PCBWorld](https://github.com/LGAI-Research/PCBWorld) | ★57 | 基于 KiCad 的 PCB 自动布线强化学习环境 | 「把布线当可评估环境」这个思路，用于以后做布线质量打分 | 训练 RL 不在本次范围 |
| [VLab-Software/easyeda_mcp](https://github.com/VLab-Software/easyeda_mcp) | ★55 | 把嘉立创 EDA 专业版变成 AI 原生 EDA 的 MCP 桥 | 同样做嘉立创，说明这条赛道有人认 | 本项目坚持「CLI + 文件」可复现路径，不依赖人开着 GUI |

**结论（写进定位文档的判断）**：海外这批的共性是「把 Agent 接到某个 EDA 的会话上」；本项目的差异点是**产物与判定都可离线复算**——`agent/` 49 项自检、三份 `report.json`、两套 DRC 原始输出，评审不装任何软件也能核对。这条差异在海外项目里没人做。

## 二、数据集（已下到本机）

完整清单、SHA-256、内容与许可见 [`datasets-downloaded.md`](datasets-downloaded.md)。要点：

- **DeepPCB**（91 MB）：1,500 对图像 + 1,504 个标注，6 类缺陷。用来对齐缺陷术语。
- **pcb-defect-segmentation**（3 MB）：61 张板照片 + COCO 分割标注，4 类（虚焊/装错/板损/短路）。
- **OmniLayout-Benchmark**（1.6 MB）：1,681 个 EAGLE 板布局图的预处理与几何评估代码；**数据集本身因许可复核已撤下**，只公开代码。
- **PCB-Layout**（HF，9 MB 取样）：全量 3.5 GB，先取说明与两张预览做视觉参照。

## 三、网络通道备注（给后来的人）

- `huggingface.co` 直连不通，`hf-mirror.com` 可用（需带 UA）。
- `raw.githubusercontent.com` 会被重置；`codeload.github.com` 与 `api.github.com` 可用。
- `git push` 走本机代理 `127.0.0.1:7897` 时，`http.version=HTTP/1.1` 能过，schannel 默认协商会握手失败。
