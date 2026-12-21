# 集成测控

下载并解压完整仓库。进入对应板号，保留 out 目录结构，用嘉立创 EDA 专业版打开其中的 .eprj3。先核对接线图，断开负载后限流上电，经 SWD 写入同名 HEX。

[屏座与外接件装配表](assembly.html) · [固件与调试](firmware/) · [全部工程](../docs/boards.md) · [装配检查](../docs/fab/stm40.csv)

屏幕采用可直插的 3.3 V OLED 模组。三维预览已绑定汉昇 C5248080 屏体，装屏前须核实排针顺序、支撑高度及外壳空间。L9 仍需外接 MCP9600，L10 需外接键盘扩展，L11 需外接测距探头。涉及水泵等负载须另设硬件保护。

| 应用 | 主控 | 铜层 | 三维预览 | 固件 |
|---|---|---:|---|---|
| [L1 水位监测仪 集成版](L1/) | STM32F103CBT6 | 6 | [旋转图](L1/review/tilt.jpg) | [L1.hex](firmware/L1.hex) |
| [L2 比率式电阻表 集成版](L2/) | STM32F103C8T6 | 4 | [旋转图](L2/review/tilt.jpg) | [L2.hex](firmware/L2.hex) |
| [L3 精密数字温度计 集成版](L3/) | STM32F103CBT6 | 2 | [旋转图](L3/review/tilt.jpg) | [L3.hex](firmware/L3.hex) |
| [L4 湿度联锁控制器 集成版](L4/) | STM32F103C8T6 | 2 | [旋转图](L4/review/tilt.jpg) | [L4.hex](firmware/L4.hex) |
| [L5 串口数字电压表 集成版](L5/) | STM32F103C8T6 | 2 | [旋转图](L5/review/tilt.jpg) | [L5.hex](firmware/L5.hex) |
| [L6 恒照度台灯控制器 集成版](L6/) | STM32F103CBT6 | 4 | [旋转图](L6/review/tilt.jpg) | [L6.hex](firmware/L6.hex) |
| [L7 称重计数仪 集成版](L7/) | STM32F103CBT6 | 2 | [旋转图](L7/review/tilt.jpg) | [L7.hex](firmware/L7.hex) |
| [L8 数字照度计 集成版](L8/) | STM32F103C8T6 | 4 | [旋转图](L8/review/tilt.jpg) | [L8.hex](firmware/L8.hex) |
| [L9 热电偶测温仪 集成版](L9/) | STM32F103CBT6 | 4 | [旋转图](L9/review/tilt.jpg) | [L9.hex](firmware/L9.hex) |
| [L10 矩阵密码锁 集成版](L10/) | STM32F103CBT6 | 2 | [旋转图](L10/review/tilt.jpg) | [L10.hex](firmware/L10.hex) |
| [L11 超声测距仪 集成版](L11/) | STM32F103C8T6 | 2 | [旋转图](L11/review/tilt.jpg) | [L11.hex](firmware/L11.hex) |
| [L12 智能花盆控制器 集成版](L12/) | STM32F103CBT6 | 6 | [旋转图](L12/review/tilt.jpg) | [L12.hex](firmware/L12.hex) |
