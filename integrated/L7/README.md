# L7 称重计数仪 集成版

[嘉立创原理图](review/schematic.png) · [PCB](review/pcb.jpg) · [三维](review/front.jpg) · [旋转](review/tilt.jpg) · [规则记录](review/client.json) · [钻孔及铜层](review/gerber.zip)

**2 层 · 56 个器件**　[工程目录](out/) · [板上用料](bom.csv) · [固件](../firmware/L7.hex) · [编译、串口与校准](../firmware/README.md)

## 板载功能与外接件

U1 STM32F103CBT6、U2 AP2112K-3.3TRG1、U3 TMP75AIDR、U4 TMP75AIDR、U5 TCA9534PWR、U6 NAU7802SGI。

NAU7802 0x2A，通道一接足量程桥式应变传感器，增益 128、10 次/秒、内部稳压 3 V。外接桥式称重传感器。先空载去皮，再标定。



## 显示与装配

屏体为汉昇 HS96L03W2C03（C5248080），3.3 V、0.96 英寸、128 × 64、SSD1315，地址 0x3C。按 1 至 4 脚依次接 GND、VCC、SCL、SDA。采用 2.54 mm 四针连接，需核实随附排针及焊接长度。屏体外廓按 27.3 × 27.8 mm 校核，三维模型抬高 3 mm，装配前核实电容、背部凸起和外壳净空。

| 接口 | 规格 | 针脚与网络 |
|---|---|---|
| J1 | TYPE-C-31-M-12 | A1B12 GND · B1A12 GND · A4B9 VBUS · B4A9 VBUS · A5 CC1 · B5 CC2 · A6 NC · B6 NC · A7 NC · B7 NC · A8 NC · B8 NC · 1 GND · 2 GND · 3 GND · 4 GND |
| J2 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SWDIO · 3 SWCLK · 4 GND |
| J3 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 UART_TX · 3 UART_RX · 4 GND |
| J4 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SCL · 3 SDA · 4 GND |
| J5 | B6B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 IN4 · 3 IN5 · 4 IN6 · 5 IN7 · 6 GND |
| J6 | HS96L03W2C03 | 1 GND · 2 V33 · 3 SCL · 4 SDA |
| J7 | B4B-PH-SM4-TB(LF)(SN) | 1 AVDD · 2 SGP · 3 SGN · 4 GND |

## 调试

先断开负载，J1 限流供电，核对 V33，J2 用 SWD 下载本板固件。串口 9600、8N1。J3 使用 3.3 V TTL，交叉接收发并共地，适配器电源脚悬空。

0–5、1–6、0.5–5.5 kg。空秤发 t，放 1 kg 标准砝码稳定后发 c，移除后放单件发 p。五次平均，正反接信号均可算，断电后重校。这些是设计参数，尚未实板验证。打样前重查器件规格、电平、屏体高度和安装方向。
