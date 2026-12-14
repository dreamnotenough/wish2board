# B63 串口控制混合信号实验台

在嘉立创 EDA 专业版打开工程文件，保留同级 pcb 与 sch 目录。安装端子后接电，断电查短路后限流上电。

[原理图](out/sch.png) · [PCB](out/pcb.png) · [诊断源码](firmware/main.c) · [检查记录](out/finish-note.json)

J1 为 USB-C 5 V 输入。J2 接 SWD，J3 接 3.3 V 串口，均不可反送电。PH 座从板顶看，丝印折角端为 1 脚，MP1、MP2 均须焊牢。

固件用内部 8 MHz，串口 9600 8N1。HSE+ 代表外部时钟就绪。数值为原始十六进制，感叹号代表通信失败。

ADS1115 逐路单端采样。输入 0 至 3.3 V，串联 1 kΩ、对地 10 nF。按 125 µV/LSB 换算。先接公共地，切勿输入负压。

DAC7571 输出接高阻仪表，诊断程序写入零码。100 Ω 串阻，禁止直接带负载或与外部电源相连。

RS232 口禁止接 TTL。断开其他设备后分别短接 TXA/RXA、TXB/RXB 自环，固件收到 0x55 时报告 RS=55。

TCA9534 的 P0 到 P3 轮流吸电流点灯，P4 到 P7 有 47 kΩ 上拉，开关闭合接地。

## 选型和成本

[方案数据](contract.json)给出已知器件估价，未计价项另列。通用陶瓷电容选 0603 X7R 或 X5R，耐压至少 10 V，核实直流偏压下的有效容量。

## 接线顺序

| 位号 | 按脚号递增的网络 |
|---|---|
| J2 | 1 V33 · 2 SWDIO · 3 SWCLK · 4 GND |
| J3 | 1 V33 · 2 UART_TX · 3 UART_RX · 4 GND |
| J4 | 1 GND · 2 INA0 · 3 INA1 · 4 INA2 · 5 INA3 · 6 GND |
| J5 | 1 D0OUT · 2 GND |
| J6 | 1 TXA · 2 RXA · 3 GND · 4 GND · 5 TXB · 6 RXB |
| J7 | 1 V33 · 2 IN4 · 3 IN5 · 4 IN6 · 5 IN7 · 6 GND |

## 复验范围

立创客户端 PCB 检查、原理图与 PCB 网表、6 mil 间距均无错误。共核对 1953 对器件，最小二维包络间距 0.4017 mm，最近为 C9 与 Y1。

原理图提示 {'ATTRMATCHCODE': 1}。ATTRMATCHCODE 需按物料表核实厂牌、料号和封装，NETOBJECTONGRID 涉及网格吸附。D007 含未用脚或机械固定片。D010 用槽长代替了槽宽，USB-C 安装槽按 0.60 mm 宽核验。

尚未实物试装、通电或验证量产工艺。
