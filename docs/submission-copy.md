# 许愿台参赛文案

按报名记录核对项目名称和赛道，再选用下列介绍。已实现的功能与适用范围可在[验收依据](submit-one-page.md)中查阅。

## 一句话介绍

许愿台把中文需求拆成可检查的电路参数，生成可编辑的嘉立创 EDA 工程，也能锁定原板上的元件再改值。

## 作品简介

做一块定时灯，把频率从 1 Hz 改到 2 Hz，原板上的电容还想保留。许愿台先检查锁定项，再选择合适的电阻，并显示改动后的频率与占空比。若目标和约束冲突，软件会说明原因。

在支持的设计中，用户可以核对需求与选型，生成原理图和 PCB，检查网表、物料清单、坐标和 Gerber，再记录测试结果。桌面版还支持组合低通、高通和分压等无源通道。自动改版以副本输出，保留改值前后的对应关系。

仓库提供可离线运行的定时灯、增量改版和预算不足案例，以及四层与六层设计的补充案例。现有验证覆盖软件流程、工程文件和标称计算。器件额定值、负载、工艺及实板性能仍需人工复核和实测。

## 可核查的实现细节

- [案例 A 与 B](../cases/)展示从 4.7 µF 改为 10 µF、增加 TP1 后的结果。B 的板框和原器件位置保持不变。
- [案例 C](../cases/C/refusal.json)保留 3 条拒绝原因和 2 条替代建议。USB PD 与降压模块尚未实现，预算也低于初筛值。
- [多通道改版](desktop/verification-v1.2.md)展示低通、高通和分压目标的标称复算。复杂有源网络仍需单独设计。
- [模型复测](live.md)保留首轮遗漏和补充约定后的结果。建议分别报告解析结果、工程验证和实板状态。

## 视频与话题

[在线观看 · 04:22](https://dreamnotenough.github.io/wish2board/) · [章节与发布简介](demo/upload-copy.md) · [高清 MP4](https://dreamnotenough.github.io/wish2board/review.mp4) · [原实操片备用下载 · 03:53](https://github.com/dreamnotenough/wish2board/releases/download/v1.2.0/WishBoard-Demo.mp4)

```text
#嘉立创EDA AI生态热身赛

许愿台实操｜保留原板电容，怎样把定时灯调到 2 Hz？

先看频率偏差和预算如何触发提示，再锁住 C5、调整 R6，复核频率和占空比。后续演示三路信号板、嘉立创 EDA 工程与制造文件，并记录一次模拟超限。片尾补充版本与复现步骤。片中使用合成旁白，包含早期界面和测试记录重排，实板仍待验证。

源码与离线案例
https://github.com/dreamnotenough/wish2board

安装和跟做步骤
https://github.com/dreamnotenough/wish2board/tree/main/docs/desktop
```

发布时请根据实际使用的素材保留[原始示例来源与署名](demo/upload-copy.md)。[早期提交文案](https://github.com/dreamnotenough/wish2board/blob/d35a7c2dc0106159912413fab22d5fc2d3d4a26c/docs/submission-copy.md)仅供查阅。
