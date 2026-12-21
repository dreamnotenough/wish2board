# S01 · 温差越限报警器

[嘉立创原理图](review/schematic.png) · [PCB](review/pcb.jpg) · [三维](review/front.jpg) · [旋转](review/tilt.jpg) · [规则记录](review/client.json) · [钻孔及铜层](review/gerber.zip)

STM32F103CBT6　/　2 层　/　45 个器件

[嘉立创工程目录](out/) · [板上物料](bom.csv) · [固件](../firmware/S01.hex) · [程序入口](../firmware/main.c)

## 温差报警

用低温热源靠近 U3 或 U4，使两个 TMP75 的绝对温差逐渐上升。达到 5 ℃ 触发报警，降到 4 ℃ 及以下复位。核查 J3 报文和板上指示灯。

两个传感器在同一块电路板，热传导使读数互相影响。不能据此推断远端物体的绝对温差。

## 接口与上电

使用嘉立创 EDA 专业版打开 out 内的 .eprj3，保留同级 pcb、sch。断电检查电源无短路，J1 通过限流 USB-C 取 5 V。先测 3.3 V，再由 J2 接 SWD 写入对应板号固件。J3.2 接 USB 转串口的 RX，J3.3 接 TX，J3.4 接地。使用 3.3 V TTL，9600、8N1。调试器和串口均不向主板供电。MP1 和 MP2 为固定片，须焊牢。

| 位号 | 器件 | 引脚与网络 |
|---|---|---|
| J1 | TYPE-C-31-M-12 | A1B12 GND · B1A12 GND · A4B9 VBUS · B4A9 VBUS · A5 CC1 · B5 CC2 · A6 NC · B6 NC · A7 NC · B7 NC · A8 NC · B8 NC · 1 GND · 2 GND · 3 GND · 4 GND |
| J2 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SWDIO · 3 SWCLK · 4 GND |
| J3 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 UART_TX · 3 UART_RX · 4 GND |
| J4 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SCL · 3 SDA · 4 GND |
| J5 | B6B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 IN4 · 3 IN5 · 4 IN6 · 5 IN7 · 6 GND |

## 选型与验证

由 B21 布局派生，保留原网络与走线。主控采用 [STM32F103CBT6 · C8304](https://item.szlcsc.com/8796.html)，LQFP48，7 × 7 mm，0.5 mm 脚距。[原厂产品资料](https://www.st.com/en/microcontrollers-microprocessors/stm32f103cb.html)。

R10 从 1k 改为 680R、R12 从 1k 改为 680R、R14 从 1k 改为 680R、R16 从 1k 改为 680R。采购前核实阻容封装、耐压、功率和公差。通用陶瓷电容选 10 V 以上 X7R 或 X5R 并检查直流偏压影响。

[原理图与 PCB 网表](out/netcheck.txt)一致。[6 mil 静态检查](out/drc.txt)保留 USB-C 固定槽与未连接焊盘提示。焊环按实际钻槽轴向复算，未接引脚不可随意接地。尚未实物验证，打样前核对插接方向、工艺和外壳空间。
