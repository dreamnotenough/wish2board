# S11 · 分压式电阻测量仪

[嘉立创原理图](review/schematic.png) · [PCB](review/pcb.jpg) · [三维](review/front.jpg) · [旋转](review/tilt.jpg) · [规则记录](review/client.json) · [钻孔及铜层](review/gerber.zip)

STM32F103C6T6A　/　2 层　/　38 个器件

[嘉立创工程目录](out/) · [板上物料](bom.csv) · [固件](../firmware/S11.hex) · [程序入口](../firmware/main.c)

## 分压法测阻

板载 R15 为 1 kΩ、0.1% 参考电阻，R16 为 0 Ω 激励采样跳线。仅把断电的待测电阻接到 J4.2 和 J4.1，J4.3 已接板上 3.3 V，严禁外部供电。用 100 Ω、1 kΩ、2 kΩ 标准件分别验证。

按 1000 × A0 / (A1 − A0) 计算，单位 Ω。先断开被测件外部电源。表笔接触电阻与参考电阻公差影响结果。

## 接口与上电

使用嘉立创 EDA 专业版打开 out 内的 .eprj3，保留同级 pcb、sch。断电检查电源无短路，J1 通过限流 USB-C 取 5 V。先测 3.3 V，再由 J2 接 SWD 写入对应板号固件。J3.2 接 USB 转串口的 RX，J3.3 接 TX，J3.4 接地。使用 3.3 V TTL，9600、8N1。调试器和串口均不向主板供电。MP1 和 MP2 为固定片，须焊牢。

| 位号 | 器件 | 引脚与网络 |
|---|---|---|
| J1 | TYPE-C-31-M-12 | A1B12 GND · B1A12 GND · A4B9 VBUS · B4A9 VBUS · A5 CC1 · B5 CC2 · A6 NC · B6 NC · A7 NC · B7 NC · A8 NC · B8 NC · 1 GND · 2 GND · 3 GND · 4 GND |
| J2 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SWDIO · 3 SWCLK · 4 GND |
| J3 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 UART_TX · 3 UART_RX · 4 GND |
| J4 | B6B-PH-SM4-TB(LF)(SN) | 1 GND · 2 INA0 · 3 INA1 · 4 INA2 · 5 INA3 · 6 GND |

## 专用电路与验证

U3 ADS1115IDGSR。由原版 41 件调整至 38 件，沿用原有位号便于比对。移除的位号为 C15、C16、J5、R14、U4。

[查看材料](bom.csv) · [核对网表](out/netcheck.txt) · [原始检查提示](out/drc.txt)

请按本版接线表使用。样机未实测，限流上电，禁止接市电。
