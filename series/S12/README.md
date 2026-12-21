# S12 · 串行报文统计仪

[嘉立创原理图](review/schematic.png) · [PCB](review/pcb.jpg) · [三维](review/front.jpg) · [旋转](review/tilt.jpg) · [规则记录](review/client.json) · [钻孔及铜层](review/gerber.zip)

STM32F103C8T6　/　2 层　/　32 个器件

[嘉立创工程目录](out/) · [板上物料](bom.csv) · [固件](../firmware/S12.hex) · [程序入口](../firmware/main.c)

## 行报文统计

J5.2 接通道 A 的 RS-232 发送端，J5.3 共地。J5.6 接通道 B 的 RS-232 发送端，J5.4 共地。先发送三条带换行的短消息，从 J3 检查字节、帧和错误计数。

采用 9600、8N1。验证 CR 和 LF 边界。持续满速双向输入可能溢出，需查看错误统计。

## 接口与上电

使用嘉立创 EDA 专业版打开 out 内的 .eprj3，保留同级 pcb、sch。断电检查电源无短路，J1 通过限流 USB-C 取 5 V。先测 3.3 V，再由 J2 接 SWD 写入对应板号固件。J3.2 接 USB 转串口的 RX，J3.3 接 TX，J3.4 接地。使用 3.3 V TTL，9600、8N1。调试器和串口均不向主板供电。MP1 和 MP2 为固定片，须焊牢。

| 位号 | 器件 | 引脚与网络 |
|---|---|---|
| J1 | TYPE-C-31-M-12 | A1B12 GND · B1A12 GND · A4B9 VBUS · B4A9 VBUS · A5 CC1 · B5 CC2 · A6 NC · B6 NC · A7 NC · B7 NC · A8 NC · B8 NC · 1 GND · 2 GND · 3 GND · 4 GND |
| J2 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SWDIO · 3 SWCLK · 4 GND |
| J3 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 UART_TX · 3 UART_RX · 4 GND |
| J5 | B6B-PH-SM4-TB(LF)(SN) | 1 TXA · 2 RXA · 3 GND · 4 GND · 5 TXB · 6 RXB |

## 专用电路与验证

U5 MAX3232IPWR。由原版 37 件调整至 32 件，沿用原有位号便于比对。移除的位号为 C10、C11、J4、U3、U4。

[查看材料](bom.csv) · [核对网表](out/netcheck.txt) · [原始检查提示](out/drc.txt)

请按本版接线表使用。样机未实测，限流上电，禁止接市电。
