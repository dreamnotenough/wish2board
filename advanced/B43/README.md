# B43 双路串行与 CAN 协议网关

在嘉立创 EDA 专业版打开工程文件，保留同级 pcb 与 sch 目录。安装端子后接电，断电查短路后限流上电。

[原理图](out/sch.png) · [PCB](out/pcb.png) · [诊断源码](firmware/main.c) · [检查记录](out/finish-note.json)

J1 为 USB-C 5 V 输入。J2 接 SWD，J3 接 3.3 V 串口，均不可反送电。PH 座从板顶看，丝印折角端为 1 脚，MP1、MP2 均须焊牢。

固件用内部 8 MHz，串口 9600 8N1。HSE+ 代表外部时钟就绪。数值为原始十六进制，感叹号代表通信失败。

RS232 口禁止接 TTL。断开其他设备后分别短接 TXA/RXA、TXB/RXB 自环，固件收到 0x55 时报告 RS=55。

SN65HVD230 接 CAN_H、CAN_L 和参考地。仅在总线端点装 120 Ω，中间节点不装。固件只读 RX 静态值，未实现 CAN 协议转发。

TMP75 两路板温。温度寄存器按有符号十六位大端数除以 256 得摄氏度。外接 I²C 设备检查地址冲突。

## 选型和成本

[方案数据](contract.json)给出已知器件估价，未计价项另列。通用陶瓷电容选 0603 X7R 或 X5R，耐压至少 10 V，核实直流偏压下的有效容量。

## 接线顺序

| 位号 | 按脚号递增的网络 |
|---|---|
| J2 | 1 V33 · 2 SWDIO · 3 SWCLK · 4 GND |
| J3 | 1 V33 · 2 UART_TX · 3 UART_RX · 4 GND |
| J4 | 1 TXA · 2 RXA · 3 GND · 4 GND · 5 TXB · 6 RXB |
| J5 | 1 V33 · 2 SCL · 3 SDA · 4 GND |
| J6 | 1 CAN_H · 2 CAN_L · 3 GND |

## 复验范围

立创客户端 PCB 检查、原理图与 PCB 网表、6 mil 间距均无错误。共核对 820 对器件，最小二维包络间距 0.2854 mm，最近为 C17 与 U6。

原理图提示 {'ATTRMATCHCODE': 1}。ATTRMATCHCODE 需按物料表核实厂牌、料号和封装，NETOBJECTONGRID 涉及网格吸附。D007 含未用脚或机械固定片。D010 用槽长代替了槽宽，USB-C 安装槽按 0.60 mm 宽核验。

尚未实物试装、通电或验证量产工艺。
