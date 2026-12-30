# 集成版 L4 · 温湿度报警固件

[浏览器试跑](https://dreamnotenough.github.io/wish2board/lab.html#climate) · [原生图板](../../integrated/L4/out/) · [接线与检查记录](../../integrated/L4/) · [原板物料清单](../../integrated/L4/bom.csv) · [固件](climate.hex)

本例复用集成版 L4 的 STM32F103C8T6 和 SHT30。只替换应用程序，原有加湿控制固件单独保留。**断开 J7，不接雾化器或其他执行器。** PB0 在初始化后保持低电平。请按 L4 原图复核供电、极性和芯片型号，再限流试机。不要烧写到其他同名板型。

- PB6 和 PB7 连接 I²C 总线。SHT30 地址为 0x44，温度和湿度各校验一次 CRC。可选 OLED 显示读数。
- 上电时报警关闭。温度严格超过 30.0 ℃ 时 PC13 拉低，D1 红灯亮。回落至 29 ℃ 仍亮，降至 27.0 ℃ 或更低时熄灭。湿度仅显示。
- 读数无效时清除报警状态，D1 闪烁提示故障。恢复后以新读数判断。此逻辑不适合安全联锁。
- J3.2 的 PA9 TX 接 3.3 V TTL 接收端，连接公共地，使用 9600 8N1。不要接 RS-232 电平。保存纯文本行，例如 `WB,301,652,1,0` 表示 30.1 ℃、65.2% RH、报警、无故障。故障行是 `WB,0,0,0,1`。用手机打开上述页面，选择日志文件回放。此方式不含无线通信或实时推送。

## 编译与验证

从仓库根目录运行，使用 Python 3.11+、ARM GNU 工具链。脚本会更新本目录的 climate.hex，保留原板固件。第二、三行使用电脑端 GCC 验证相同的状态转换函数。

~~~powershell
python examples/climate/build.py
gcc -std=c11 -Wall -Wextra -Werror examples/climate/test.c -o "$env:TEMP/wish-climate.exe"
& "$env:TEMP/wish-climate.exe"
~~~

测试程序退出码应为 0，覆盖阈值、保持、解除、读数越界、掉线和恢复。固件编译与逻辑测试不代表已验证实物传感器、串口或指示灯。
