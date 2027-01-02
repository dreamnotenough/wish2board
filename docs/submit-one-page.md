# 许愿台参赛资料速查

[主赛要求](https://oshwhub.com/activities/ai-hardware-tool-ecosystem) · [开源仓库](https://github.com/dreamnotenough/wish2board) · [在线观看 · 04:22](https://dreamnotenough.github.io/wish2board/) · [高清 MP4](https://dreamnotenough.github.io/wish2board/review.mp4) · [原实操片备用下载 · 03:53](https://github.com/dreamnotenough/wish2board/releases/download/v1.2.0/WishBoard-Demo.mp4)

完整话题为 `#嘉立创EDA AI生态热身赛`。请在仓库 README 和视频发布话题或简介中保留原文，EDA 和 AI 之间有一个半角空格。

## 对照目标查看成果

| 想核实什么 | 从哪里开始 | 验收依据 |
|---|---|---|
| 需求如何变成设计 | [三个入门案例和两个补充案例](../cases/) | A 的定时电容为 4.7 µF，标称 1.021 Hz。B 降至 0.480 Hz 并加输出测试点 |
| 无法满足的需求如何处理 | [C 的拒绝记录](../cases/C/refusal.json) | 5 元预算、功能未实现和链路不完整共触发 3 条原因，附 2 条替代建议。没有生成工程 |
| 能否在 EDA 继续编辑 | [原生工程](../cases/A/out/)与[制造资料](../cases/A/out/manufacture/) | 用专业版打开完整工程，核对原理图、PCB、物料清单、坐标和 Gerber |
| 旧工程改动能否追踪 | [桌面版复现步骤](desktop/) | 在 A 上锁定 C5 后改 C5 会提示冲突。清空手动改值，自动调频到 2 Hz，R6 从 100 kΩ 变为 27 kΩ，标称约 1.989 Hz |
| v1.3.0 如何发现错版 | [桌面验收](desktop/verification-v1.3.md) · [模型复算](parts/agent-check-v1.3.md) | 同名 ZIP 被替换或 BOM 被修改时暂停保存，恢复原件后可继续 |
| v1.2.0 增加了什么 | [三路板改版与新板复核](desktop/verification-v1.2.md) | 锁住 C1、R2、R3，只改 R1、C2、R4。可检查输出文件与复算结果 |
| 有哪些限制 | [硬件复查](KNOWN_ISSUES.md)与[模型复测](live.md) | 仅在支持的电路和约束范围内自动生成或改版。模型结果需复核，效果与可靠性仍待实板测试 |

## 复现与提交

1. 按[项目首页](../README.md)安装环境，执行自检与三个主案例。预期自检 60/60，A、B 返回 `composed`，C 返回 `refused`。另可运行 D 和 E 验证四层、六层设计。
2. 打开[演示说明](demo/)对照真实操作、异常与工程记录。主片使用 v1.1.0 和部分早期界面。参赛版从约 03:53 开始补充版本与操作说明，另附 [v1.2.0 复现步骤](desktop/verification-v1.2.md)。
3. 按[字段说明](submission-fields.md)和[文案](submission-copy.md)整理材料，对照本人立项原文逐项确认，再看[提交前核对](submit-checklist.md)。

[旧版速查表](https://github.com/dreamnotenough/wish2board/blob/d35a7c2dc0106159912413fab22d5fc2d3d4a26c/docs/submit-one-page.md)仅作为历史记录。
