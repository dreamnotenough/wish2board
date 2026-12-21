# S06 · 双口温度巡检仪

[嘉立创原理图](review/schematic.png) · [PCB](review/pcb.jpg) · [三维](review/front.jpg) · [旋转](review/tilt.jpg) · [规则记录](review/client.json) · [钻孔及铜层](review/gerber.zip)

STM32F103CBT6　/　4 层　/　36 个器件

[嘉立创工程目录](out/) · [板上物料](bom.csv) · [固件](../firmware/S06.hex) · [程序入口](../firmware/main.c)

## 远程查询

J4.1 发、J4.2 收、J4.3 地为通道 A。J4.5 发、J4.6 收、J4.4 地为通道 B。分别从 USB 转 RS-232 适配器送入单字节问号，检查所选串口返回两路板温。

采用 9600、8N1。每次收到回复后才发下一个请求。J4 不接 TTL。



## 接口与上电

使用嘉立创 EDA 专业版打开 out 内的 .eprj3，保留同级 pcb、sch。断电检查电源无短路，J1 通过限流 USB-C 取 5 V。先测 3.3 V，再由 J2 接 SWD 写入对应板号固件。J3.2 接 USB 转串口的 RX，J3.3 接 TX，J3.4 接地。使用 3.3 V TTL，9600、8N1。调试器和串口均不向主板供电。MP1 和 MP2 为固定片，须焊牢。

| 位号 | 器件 | 引脚与网络 |
|---|---|---|
| J1 | TYPE-C-31-M-12 | A1B12 GND · B1A12 GND · A4B9 VBUS · B4A9 VBUS · A5 CC1 · B5 CC2 · A6 NC · B6 NC · A7 NC · B7 NC · A8 NC · B8 NC · 1 GND · 2 GND · 3 GND · 4 GND |
| J2 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SWDIO · 3 SWCLK · 4 GND |
| J3 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 UART_TX · 3 UART_RX · 4 GND |
| J4 | B6B-PH-SM4-TB(LF)(SN) | 1 TXA · 2 RXA · 3 GND · 4 GND · 5 TXB · 6 RXB |

## 专用电路与验证

U3 MAX3232IPWR、U4 TMP75AIDR、U5 TMP75AIDR。由原版 41 件调整至 36 件，沿用原有位号便于比对。移除的位号为 C17、J5、J6、R10、U6。

[查看材料](bom.csv) · [核对网表](out/netcheck.txt) · [原始检查提示](out/drc.txt)

请按本版接线表使用。样机未实测，限流上电，禁止接市电。
