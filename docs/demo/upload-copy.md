# 许愿台 · 参赛视频发布简介

[在线观看参赛片](https://dreamnotenough.github.io/wish2board/) · [下载完整视频](https://dreamnotenough.github.io/wish2board/review.mp4) · [查看章节和旧版](README.md)

下方正文可直接复制，保留第一行话题中的半角空格。片中已有字幕，上传时请关闭重复字幕，并按平台要求说明合成旁白。

---

#嘉立创EDA AI生态热身赛

想让定时灯从 1 Hz 变成 2 Hz，换完电容却超出了 8% 的偏差限制。锁住电容，改换电阻，频率能接近目标吗？这次用许愿台演示一次真实改版，再组一块带低通、高通和采样分压的板子。

00:13 核对需求，试算频率和预算

00:42 锁定 C5，验证冲突和自动调频

01:08 设计三路信号板，核对原理图和用料

02:26 逐条复核五条提示

03:30 核对打样文件，记录一次模拟超限

03:53 查看新版能力、安装步骤和改版结果

仓库与案例　https://github.com/dreamnotenough/wish2board

演示与示例下载　https://dreamnotenough.github.io/wish2board/

复现时请安装 Node.js，启动嘉立创 EDA 专业版和许愿台桌面版。导入示例 A 并锁住 C5，手动改 C5 应被拦截。清空手动改值后自动调频至 2 Hz，预期只换 R6，标称频率约 1.989 Hz。

主体使用 v1.1.0 和早期录屏，片尾补充 v1.2.0 操作说明。旁白由剪映“曼波讲故事”合成，配乐为原创。画面含工程实录、分层示意和测试记录重排。自动设计与改版仅覆盖已支持的电路和可识别的工程。3.68 V 是模拟输入，实板仍待焊接上电。

换料与料号核对引用以下公开样例，第三方内容权利归原作者。

- JLC-DFM-Agent　https://github.com/zhu778/jlc-dfm-agent
- OhmWatch　https://github.com/Austin176/ohmwatch
