# S13 · 低压导线压降测试仪

[嘉立创原理图](review/schematic.png) · [PCB](review/pcb.jpg) · [三维](review/front.jpg) · [旋转](review/tilt.jpg) · [规则记录](review/client.json) · [钻孔及铜层](review/gerber.zip)

STM32F103C8T6　/　4 层　/　45 个器件

[嘉立创工程目录](out/) · [板上物料](bom.csv) · [固件](../firmware/S13.hex) · [程序入口](../firmware/main.c)

## 导线压降

将电源正端接 J4.1，J4.2 经被测导线串入负载正端，负端共地。J5.2 和 J5.3 用独立细线引至被测导线的高端和低端，J5.1 接地。先用 1 Ω 标准件在约 50 mA 下检验 50 mV 压降。

两只采样端对地均须在 0 至 3.3 V。正向电流 10 至 100 mA。毫欧为显示单位，125 µV 量化、异步采样与偏置使结果不具备毫欧级精度。

**电流回路**　J4 测量侧与 USB 供电侧共地。只接 0 至 5 V 低压直流，分流器 0.10 Ω、1%，外部电源限流不超过 100 mA。禁止将 J4.1、J4.2 直接跨接在电源两端。

## 接口与上电

使用嘉立创 EDA 专业版打开 out 内的 .eprj3，保留同级 pcb、sch。断电检查电源无短路，J1 通过限流 USB-C 取 5 V。先测 3.3 V，再由 J2 接 SWD 写入对应板号固件。J3.2 接 USB 转串口的 RX，J3.3 接 TX，J3.4 接地。使用 3.3 V TTL，9600、8N1。调试器和串口均不向主板供电。MP1 和 MP2 为固定片，须焊牢。

| 位号 | 器件 | 引脚与网络 |
|---|---|---|
| J1 | TYPE-C-31-M-12 | A1B12 GND · B1A12 GND · A4B9 VBUS · B4A9 VBUS · A5 CC1 · B5 CC2 · A6 NC · B6 NC · A7 NC · B7 NC · A8 NC · B8 NC · 1 GND · 2 GND · 3 GND · 4 GND |
| J2 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SWDIO · 3 SWCLK · 4 GND |
| J3 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 UART_TX · 3 UART_RX · 4 GND |
| J4 | B3B-PH-SM4-TB(LF)(SN) | 1 SHP · 2 SHM · 3 GND |
| J5 | B6B-PH-SM4-TB(LF)(SN) | 1 GND · 2 INA0 · 3 INA1 · 4 INA2 · 5 INA3 · 6 GND |
| J6 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SCL · 3 SDA · 4 GND |

## 选型与验证

由 B41 布局派生，保留原网络与走线。主控采用 [STM32F103C8T6 · C8734](https://item.szlcsc.com/9243.html)，LQFP48，7 × 7 mm，0.5 mm 脚距。[原厂产品资料](https://www.st.com/en/microcontrollers-microprocessors/stm32f103c8.html)。

R11 从 1k 改为 100R、R12 从 1k 改为 100R、C12 从 10nF 改为 220nF、C13 从 10nF 改为 220nF。采购前核实阻容封装、耐压、功率和公差。通用陶瓷电容选 10 V 以上 X7R 或 X5R 并检查直流偏压影响。

[原理图与 PCB 网表](out/netcheck.txt)一致。[6 mil 静态检查](out/drc.txt)保留 USB-C 固定槽与未连接焊盘提示。焊环按实际钻槽轴向复算，未接引脚不可随意接地。尚未实物验证，打样前核对插接方向、工艺和外壳空间。
