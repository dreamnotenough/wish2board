# S17 · 双向电流越限监视仪

[嘉立创原理图](review/schematic.png) · [PCB](review/pcb.jpg) · [三维](review/front.jpg) · [旋转](review/tilt.jpg) · [规则记录](review/client.json) · [钻孔及铜层](review/gerber.zip)

STM32F103C6T6A　/　6 层　/　29 个器件

[嘉立创工程目录](out/) · [板上物料](bom.csv) · [固件](../firmware/S17.hex) · [程序入口](../firmware/main.c)

## 电流滞回告警

J4.1 接电源正端，J4.2 接负载正端，J4.3 共地。让电流从 60 mA 升到 85 mA，再降到 75 mA 和 65 mA。核对绝对电流达到 80 mA 触发，回落到 70 mA 及以下解除。

报警只提示，不自动切断负载。反向试验仍须保证两端对地电压在允许范围。

**电流回路**　J4 测量侧与 USB 供电侧共地。只接 0 至 3.3 V 低压直流，分流器 0.10 Ω、1%，外部电源限流不超过 100 mA。禁止将 J4.1、J4.2 直接跨接在电源两端。



## 接口与上电

使用嘉立创 EDA 专业版打开 out 内的 .eprj3，保留同级 pcb、sch。断电检查电源无短路，J1 通过限流 USB-C 取 5 V。先测 3.3 V，再由 J2 接 SWD 写入对应板号固件。J3.2 接 USB 转串口的 RX，J3.3 接 TX，J3.4 接地。使用 3.3 V TTL，9600、8N1。调试器和串口均不向主板供电。MP1 和 MP2 为固定片，须焊牢。

| 位号 | 器件 | 引脚与网络 |
|---|---|---|
| J1 | TYPE-C-31-M-12 | A1B12 GND · B1A12 GND · A4B9 VBUS · B4A9 VBUS · A5 CC1 · B5 CC2 · A6 NC · B6 NC · A7 NC · B7 NC · A8 NC · B8 NC · 1 GND · 2 GND · 3 GND · 4 GND |
| J2 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SWDIO · 3 SWCLK · 4 GND |
| J3 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 UART_TX · 3 UART_RX · 4 GND |
| J4 | B3B-PH-SM4-TB(LF)(SN) | 1 SHP · 2 SHM · 3 GND |

## 专用电路与验证

U3 INA219AIDR。由原版 49 件调整至 29 件，沿用原有位号便于比对。移除的位号为 C11、C12、C13、C14、C15、C16、C17、C18、J5、J6、J7、R11、R12、R13、R14、R15、U4、U5、U6、U7。

[查看材料](bom.csv) · [核对网表](out/netcheck.txt) · [原始检查提示](out/drc.txt)

请按本版接线表使用。样机未实测，限流上电，禁止接市电。
