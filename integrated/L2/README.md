# L2 比率式电阻表 集成版

[嘉立创原理图](review/schematic.png) · [PCB](review/pcb.jpg) · [三维](review/front.jpg) · [旋转](review/tilt.jpg) · [规则记录](review/client.json) · [钻孔及铜层](review/gerber.zip)

**4 层 · 50 个器件**　[工程目录](out/) · [板上用料](bom.csv) · [固件](../firmware/L2.hex) · [编译、串口与校准](../firmware/README.md)

## 板载功能与外接件

U1 STM32F103C8T6、U2 AP2112K-3.3TRG1、U3 INA219AIDR、U4 ADS1115IDGSR、U5 TMP75AIDR、U6 TMP75AIDR。

板载 1 kΩ 参考电阻，断开其他信号，被测无源电阻接 J5.2 与 J5.1，J5.3 不接外部电源。R15 装 1 kΩ、0.01% 低温漂电阻，R16 为 0 Ω。仅测断电无源器件。



## 显示与装配

屏体为汉昇 HS96L03W2C03（C5248080），3.3 V、0.96 英寸、128 × 64、SSD1315，地址 0x3C。按 1 至 4 脚依次接 GND、VCC、SCL、SDA。采用 2.54 mm 四针连接，需核实随附排针及焊接长度。屏体外廓按 27.3 × 27.8 mm 校核，三维模型抬高 3 mm，装配前核实电容、背部凸起和外壳净空。

| 接口 | 规格 | 针脚与网络 |
|---|---|---|
| J1 | TYPE-C-31-M-12 | A1B12 GND · B1A12 GND · A4B9 VBUS · B4A9 VBUS · A5 CC1 · B5 CC2 · A6 NC · B6 NC · A7 NC · B7 NC · A8 NC · B8 NC · 1 GND · 2 GND · 3 GND · 4 GND |
| J2 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SWDIO · 3 SWCLK · 4 GND |
| J3 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 UART_TX · 3 UART_RX · 4 GND |
| J4 | B3B-PH-SM4-TB(LF)(SN) | 1 SHP · 2 SHM · 3 GND |
| J5 | B6B-PH-SM4-TB(LF)(SN) | 1 GND · 2 INA0 · 3 INA1 · 4 INA2 · 5 INA3 · 6 GND |
| J6 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SCL · 3 SDA · 4 GND |
| J7 | HS96L03W2C03 | 1 GND · 2 V33 · 3 SCL · 4 SDA |

## 调试

先断开负载，J1 限流供电，核对 V33，J2 用 SWD 下载本板固件。串口 9600、8N1。J3 使用 3.3 V TTL，交叉接收发并共地，适配器电源脚悬空。

100–1000、200–1500、300–2000 Ω。八组采样求均值，按 1000 × A0 / (A1 − A0) 换算，显示 1 Ω。这些是设计参数，尚未实板验证。打样前重查器件规格、电平、屏体高度和安装方向。
