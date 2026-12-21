# 仪器与通信

下载并解压完整仓库。进入对应板号，保留 out 目录结构，用嘉立创 EDA 专业版打开其中的 .eprj3。先核对接线图，断开负载后限流上电，经 SWD 写入同名 HEX。

[固件与调试](firmware/) · [全部工程](../docs/boards.md) · [装配检查](../docs/fab/stm40.csv)

这 18 个应用复用九种硬件布局，按测量任务选择固件。串口报文见板号说明，请用串口终端查看。

| 应用 | 主控 | 铜层 | 三维预览 | 固件 |
|---|---|---:|---|---|
| [S01 温差越限报警器](S01/) | STM32F103CBT6 | 2 | [旋转图](S01/review/tilt.jpg) | [S01.hex](firmware/S01.hex) |
| [S02 四路直流电压统计仪](S02/) | STM32F103C6T6A | 2 | [旋转图](S02/review/tilt.jpg) | [S02.hex](firmware/S02.hex) |
| [S03 双口串行回环测试仪](S03/) | STM32F103CBT6 | 2 | [旋转图](S03/review/tilt.jpg) | [S03.hex](firmware/S03.hex) |
| [S04 低压电量积分仪](S04/) | STM32F103CBT6 | 4 | [旋转图](S04/review/tilt.jpg) | [S04.hex](firmware/S04.hex) |
| [S05 模拟量报警面板](S05/) | STM32F103C6T6A | 4 | [旋转图](S05/review/tilt.jpg) | [S05.hex](firmware/S05.hex) |
| [S06 双口温度巡检仪](S06/) | STM32F103CBT6 | 4 | [旋转图](S06/review/tilt.jpg) | [S06.hex](firmware/S06.hex) |
| [S07 双路阶梯扫描源](S07/) | STM32F103CBT6 | 6 | [旋转图](S07/review/tilt.jpg) | [S07.hex](firmware/S07.hex) |
| [S08 功率峰值记录仪](S08/) | STM32F103C6T6A | 6 | [旋转图](S08/review/tilt.jpg) | [S08.hex](firmware/S08.hex) |
| [S09 按键选档电压源](S09/) | STM32F103CBT6 | 6 | [旋转图](S09/review/tilt.jpg) | [S09.hex](firmware/S09.hex) |
| [S10 四路消抖事件计数器](S10/) | STM32F101C8T6 | 2 | [旋转图](S10/review/tilt.jpg) | [S10.hex](firmware/S10.hex) |
| [S11 分压式电阻测量仪](S11/) | STM32F103C6T6A | 2 | [旋转图](S11/review/tilt.jpg) | [S11.hex](firmware/S11.hex) |
| [S12 串行报文统计仪](S12/) | STM32F103C8T6 | 2 | [旋转图](S12/review/tilt.jpg) | [S12.hex](firmware/S12.hex) |
| [S13 低压导线压降测试仪](S13/) | STM32F103C8T6 | 4 | [旋转图](S13/review/tilt.jpg) | [S13.hex](firmware/S13.hex) |
| [S14 四路触点状态监测仪](S14/) | STM32F103C6T6A | 4 | [旋转图](S14/review/tilt.jpg) | [S14.hex](firmware/S14.hex) |
| [S15 双口定时温度广播器](S15/) | STM32F103C8T6 | 4 | [旋转图](S15/review/tilt.jpg) | [S15.hex](firmware/S15.hex) |
| [S16 八路信号极差分析仪](S16/) | STM32F101CBT6 | 6 | [旋转图](S16/review/tilt.jpg) | [S16.hex](firmware/S16.hex) |
| [S17 双向电流越限监视仪](S17/) | STM32F103C6T6A | 6 | [旋转图](S17/review/tilt.jpg) | [S17.hex](firmware/S17.hex) |
| [S18 串口可编程电压源](S18/) | STM32F103C8T6 | 6 | [旋转图](S18/review/tilt.jpg) | [S18.hex](firmware/S18.hex) |
