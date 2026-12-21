# S17 · 双向电流越限监视仪

[嘉立创原理图](review/schematic.png) · [PCB](review/pcb.jpg) · [三维](review/front.jpg) · [旋转](review/tilt.jpg) · [规则记录](review/client.json) · [钻孔及铜层](review/gerber.zip)

STM32F103C6T6A　/　6 层　/　49 个器件

[嘉立创工程目录](out/) · [板上物料](bom.csv) · [固件](../firmware/S17.hex) · [程序入口](../firmware/main.c)

## 电流滞回告警

J4.1 接电源正端，J4.2 接负载正端，J4.3 共地。让电流从 60 mA 升到 85 mA，再降到 75 mA 和 65 mA。核对绝对电流达到 80 mA 触发，回落到 70 mA 及以下解除。

报警只提示，不自动切断负载。反向试验仍须保证两端对地电压在允许范围。

**电流回路**　J4 测量侧与 USB 供电侧共地。只接 0 至 5 V 低压直流，分流器 0.10 Ω、1%，外部电源限流不超过 100 mA。禁止将 J4.1、J4.2 直接跨接在电源两端。

**预留 CAN**　当前应用不发送或接收 CAN 帧。J6 不接总线，120 Ω 终端电阻仅在后续固件启用并处于总线末端时安装。

## 接口与上电

使用嘉立创 EDA 专业版打开 out 内的 .eprj3，保留同级 pcb、sch。断电检查电源无短路，J1 通过限流 USB-C 取 5 V。先测 3.3 V，再由 J2 接 SWD 写入对应板号固件。J3.2 接 USB 转串口的 RX，J3.3 接 TX，J3.4 接地。使用 3.3 V TTL，9600、8N1。调试器和串口均不向主板供电。MP1 和 MP2 为固定片，须焊牢。

| 位号 | 器件 | 引脚与网络 |
|---|---|---|
| J1 | TYPE-C-31-M-12 | A1B12 GND · B1A12 GND · A4B9 VBUS · B4A9 VBUS · A5 CC1 · B5 CC2 · A6 NC · B6 NC · A7 NC · B7 NC · A8 NC · B8 NC · 1 GND · 2 GND · 3 GND · 4 GND |
| J2 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SWDIO · 3 SWCLK · 4 GND |
| J3 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 UART_TX · 3 UART_RX · 4 GND |
| J4 | B3B-PH-SM4-TB(LF)(SN) | 1 SHP · 2 SHM · 3 GND |
| J5 | B6B-PH-SM4-TB(LF)(SN) | 1 GND · 2 INA0 · 3 INA1 · 4 INA2 · 5 INA3 · 6 GND |
| J6 | B3B-PH-SM4-TB(LF)(SN) | 1 CAN_H · 2 CAN_L · 3 GND |
| J7 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SCL · 3 SDA · 4 GND |

## 选型与验证

由 B62 布局派生，保留原网络与走线。主控采用 [STM32F103C6T6A · C8303](https://item.szlcsc.com/8795.html)，LQFP48，7 × 7 mm，0.5 mm 脚距。[原厂产品资料](https://www.st.com/en/microcontrollers-microprocessors/stm32f103c6.html)。

C12 从 10nF 改为 47nF、C13 从 10nF 改为 47nF、C14 从 10nF 改为 47nF、C15 从 10nF 改为 47nF、R8 从 4.7k 改为 3.3k、R9 从 4.7k 改为 3.3k。采购前核实阻容封装、耐压、功率和公差。通用陶瓷电容选 10 V 以上 X7R 或 X5R 并检查直流偏压影响。

[原理图与 PCB 网表](out/netcheck.txt)一致。[6 mil 静态检查](out/drc.txt)保留 USB-C 固定槽与未连接焊盘提示。焊环按实际钻槽轴向复算，未接引脚不可随意接地。尚未实物验证，打样前核对插接方向、工艺和外壳空间。
