# S07 · 双路阶梯扫描源

[嘉立创原理图](review/schematic.png) · [PCB](review/pcb.jpg) · [三维](review/front.jpg) · [旋转](review/tilt.jpg) · [规则记录](review/client.json) · [钻孔及铜层](review/gerber.zip)

STM32F103CBT6　/　6 层　/　35 个器件

[嘉立创工程目录](out/) · [板上物料](bom.csv) · [固件](../firmware/S07.hex) · [程序入口](../firmware/main.c)

## 互补阶梯输出

J6、J7 各自 1 脚接高阻表，2 脚接地。向 J3 发送小写 g，检查两路在 0 至 3 V 间反向变化，每步约 250 mV、250 ms，共 13 个台阶。发送 x 请求停止。

电压随 3.3 V 参考变化，使用示波器或采集器检查短时台阶。不得直驱负载，停止命令不能代替独立断电。

## 接口与上电

使用嘉立创 EDA 专业版打开 out 内的 .eprj3，保留同级 pcb、sch。断电检查电源无短路，J1 通过限流 USB-C 取 5 V。先测 3.3 V，再由 J2 接 SWD 写入对应板号固件。J3.2 接 USB 转串口的 RX，J3.3 接 TX，J3.4 接地。使用 3.3 V TTL，9600、8N1。调试器和串口均不向主板供电。MP1 和 MP2 为固定片，须焊牢。

| 位号 | 器件 | 引脚与网络 |
|---|---|---|
| J1 | TYPE-C-31-M-12 | A1B12 GND · B1A12 GND · A4B9 VBUS · B4A9 VBUS · A5 CC1 · B5 CC2 · A6 NC · B6 NC · A7 NC · B7 NC · A8 NC · B8 NC · 1 GND · 2 GND · 3 GND · 4 GND |
| J2 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SWDIO · 3 SWCLK · 4 GND |
| J3 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 UART_TX · 3 UART_RX · 4 GND |
| J6 | B2B-PH-SM4-TB(LF)(SN) | 1 D0OUT · 2 GND |
| J7 | B2B-PH-SM4-TB(LF)(SN) | 1 D1OUT · 2 GND |

## 专用电路与验证

U5 DAC7571IDBVR、U6 DAC7571IDBVR。由原版 57 件调整至 35 件，沿用原有位号便于比对。移除的位号为 C10、C11、C12、C13、C14、C15、C16、C17、C18、C19、J4、J5、R10、R11、R12、R13、R14、R15、R16、R17、U3、U4。

[查看材料](bom.csv) · [核对网表](out/netcheck.txt) · [原始检查提示](out/drc.txt)

请按本版接线表使用。样机未实测，限流上电，禁止接市电。
