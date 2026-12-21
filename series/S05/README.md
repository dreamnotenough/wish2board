# S05 · 模拟量报警面板

[嘉立创原理图](review/schematic.png) · [PCB](review/pcb.jpg) · [三维](review/front.jpg) · [旋转](review/tilt.jpg) · [规则记录](review/client.json) · [钻孔及铜层](review/gerber.zip)

STM32F103C6T6A　/　4 层　/　55 个器件

[嘉立创工程目录](out/) · [板上物料](bom.csv) · [固件](../firmware/S05.hex) · [程序入口](../firmware/main.c)

## 四通道电压报警

J4.2 至 J4.5 接四路低阻信号，J4.1 接地。每路从 2.3 V 升到 2.6 V，对应指示灯应亮。降到 2.45 V 应保持，低于 2.4 V 解除。

限 0 至 3.3 V。报警阈值为高于 2.5 V，低于 2.4 V 释放，不能用作负载硬件过压保护。

**预留 CAN**　当前应用不发送或接收 CAN 帧。J6 不接总线，120 Ω 终端电阻仅在后续固件启用并处于总线末端时安装。

## 接口与上电

使用嘉立创 EDA 专业版打开 out 内的 .eprj3，保留同级 pcb、sch。断电检查电源无短路，J1 通过限流 USB-C 取 5 V。先测 3.3 V，再由 J2 接 SWD 写入对应板号固件。J3.2 接 USB 转串口的 RX，J3.3 接 TX，J3.4 接地。使用 3.3 V TTL，9600、8N1。调试器和串口均不向主板供电。MP1 和 MP2 为固定片，须焊牢。

| 位号 | 器件 | 引脚与网络 |
|---|---|---|
| J1 | TYPE-C-31-M-12 | A1B12 GND · B1A12 GND · A4B9 VBUS · B4A9 VBUS · A5 CC1 · B5 CC2 · A6 NC · B6 NC · A7 NC · B7 NC · A8 NC · B8 NC · 1 GND · 2 GND · 3 GND · 4 GND |
| J2 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SWDIO · 3 SWCLK · 4 GND |
| J3 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 UART_TX · 3 UART_RX · 4 GND |
| J4 | B6B-PH-SM4-TB(LF)(SN) | 1 GND · 2 INA0 · 3 INA1 · 4 INA2 · 5 INA3 · 6 GND |
| J5 | B6B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 IN4 · 3 IN5 · 4 IN6 · 5 IN7 · 6 GND |
| J6 | B3B-PH-SM4-TB(LF)(SN) | 1 CAN_H · 2 CAN_L · 3 GND |

## 选型与验证

由 B42 布局派生，保留原网络与走线。主控采用 [STM32F103C6T6A · C8303](https://item.szlcsc.com/8795.html)，LQFP48，7 × 7 mm，0.5 mm 脚距。[原厂产品资料](https://www.st.com/en/microcontrollers-microprocessors/stm32f103c6.html)。

C11 从 10nF 改为 47nF、C12 从 10nF 改为 47nF、C13 从 10nF 改为 47nF、C14 从 10nF 改为 47nF、R14 从 1k 改为 680R、R16 从 1k 改为 680R、R18 从 1k 改为 680R、R20 从 1k 改为 680R。采购前核实阻容封装、耐压、功率和公差。通用陶瓷电容选 10 V 以上 X7R 或 X5R 并检查直流偏压影响。

[原理图与 PCB 网表](out/netcheck.txt)一致。[6 mil 静态检查](out/drc.txt)保留 USB-C 固定槽与未连接焊盘提示。焊环按实际钻槽轴向复算，未接引脚不可随意接地。尚未实物验证，打样前核对插接方向、工艺和外壳空间。
