# 许愿台在线实验

[打开定时灯](https://dreamnotenough.github.io/wish2board/lab.html#timer) · [温湿度监测](https://dreamnotenough.github.io/wish2board/lab.html#climate) · [逐脚对照](https://dreamnotenough.github.io/wish2board/audit.html)

浏览器内试算无需安装 EDA、配置密钥或上传工程。完整下载源码后也可直接打开 `docs/watch/lab.html`。导出需要支持 DecompressionStream 与 Web Crypto 的新版浏览器，可使用 HTTPS 页面或 localhost。

## 一次改值，需要保留什么？

示例 A 固定 R5 为 100 kΩ，在 13 个 R6 与 7 个 C5 标称值间搜索。遵循桌面版相同的候选顺序与 8% 偏差上限，优先保留原件，然后比较绝对相对误差。原频率已在允许范围内时不导出。波形仅为理想输出，不能预测实际 LED 亮度。

1. 选择 2 Hz，锁定 C5。检查 R6 为 27 kΩ，标称 1.989 Hz，高电平占比 82.5%。
2. 试一次冲突，同时锁定两件，应禁止导出。撤回后可重新导出。
3. 改试 0.5 Hz，保留 R6，C5 变成 10 µF，标称 0.480 Hz。这里仅调频，和额外添加 TP1 的案例 B 有区别。

下载包保留索引、sch 和 pcb，附改版记录。解压到新目录，先关闭同名工程。各候选值由 [生成脚本](../tools/build_timer_lab.py)在原生图板上生成获准的记录差异，再通过逆向还原核对。浏览器在内存中组合变更，逐文件核对 SHA-256 后输出副本。只适用于固定示例 A，未在浏览器中调用 EDA 运行 DRC 或生成生产文件。请核对[手册及工作条件](parts/)，在专业版重新检查后再决定是否打样。

维护时在仓库根目录运行 `python -m pip install openpyxl` 和 `python tools/build_timer_lab.py --check`。原工程变化时应重新审查候选表、示例包和手册。

## 从板上数据到手机查看

[集成版 L4 的独立固件](../examples/climate/)按传感器有效值控制报警。先按“演示完整回差”观察八个读数，再模拟掉线。也可以导出模拟日志，或导入固件输出的纯文本记录。日志模式保留设备发来的状态位，不拿本地算法替换它。改动滑块后回到模拟模式。手机端仅做本地试算和文件回放。

## 进一步复核

[逐焊盘核查](review-demo.md)使用实际 A、B 文件，与在线定时灯的参数试算分开验证。完整设计和任意受支持工程的改版请使用[桌面版](desktop/)。
