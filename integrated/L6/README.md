# L6 恒照度台灯控制器 集成版

[嘉立创原理图](review/schematic.png) · [PCB](review/pcb.jpg) · [三维](review/front.jpg) · [旋转](review/tilt.jpg) · [规则记录](review/client.json) · [钻孔及铜层](review/gerber.zip)

**4 层 · 47 个器件**　[工程目录](out/) · [板上用料](bom.csv) · [固件](../firmware/L6.hex) · [编译、串口与校准](../firmware/README.md)

## 板载功能与外接件

U1 STM32F103CBT6、U2 AP2112K-3.3TRG1、U4 TMP75AIDR、U5 TMP75AIDR、U7 BH1750FVI-TR、Q1 AO3400A、U8 DS3231SN#。

BH1750 0x23，PA8 输出 1 kHz 高有效 PWM，PB1 接 2 m 内有人拉低的存在传感器，DS3231 0x68 须先设为 24 小时制、校时并清 OSF。人体感应器仍需外接，输出须兼容 3.3 V。灯应带限流。

输出为低边开关。负载正端与独立低压电源正端同接 1 脚，负端接 2 脚，电源地接 3 脚。先用限流 3.3 V 和带串联电阻的 LED 做空载控制验证。实际负载前须核验电流、温升、续流保护和关断状态。涉及水的设备必须增加独立缺水与超时断电联锁。

## 显示与装配

屏体为汉昇 HS96L03W2C03（C5248080），3.3 V、0.96 英寸、128 × 64、SSD1315，地址 0x3C。按 1 至 4 脚依次接 GND、VCC、SCL、SDA。采用 2.54 mm 四针连接，需核实随附排针及焊接长度。屏体外廓按 27.3 × 27.8 mm 校核，三维模型抬高 3 mm，装配前核实电容、背部凸起和外壳净空。

| 接口 | 规格 | 针脚与网络 |
|---|---|---|
| J1 | TYPE-C-31-M-12 | A1B12 GND · B1A12 GND · A4B9 VBUS · B4A9 VBUS · A5 CC1 · B5 CC2 · A6 NC · B6 NC · A7 NC · B7 NC · A8 NC · B8 NC · 1 GND · 2 GND · 3 GND · 4 GND |
| J2 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SWDIO · 3 SWCLK · 4 GND |
| J3 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 UART_TX · 3 UART_RX · 4 GND |
| J5 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SCL · 3 SDA · 4 GND |
| J7 | HS96L03W2C03 | 1 GND · 2 V33 · 3 SCL · 4 SDA |
| J8 | B3B-PH-SM4-TB(LF)(SN) | 1 PLAMP · 2 DLAMP · 3 GND |
| J9 | B3B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 NEAR · 3 GND |

## 调试

先断开负载，J1 限流供电，核对 V33，J2 用 SWD 下载本板固件。串口 9600、8N1。J3 使用 3.3 V TTL，交叉接收发并共地，适配器电源脚悬空。

① 有人即调至 1000 lx，离开 10 分钟关。②③ 连续有人 5 分钟且低于 1500 lx 后才开始调光，离开 15 分钟关。② 三档，①③ 连续调光。这些是设计参数，尚未实板验证。打样前重查器件规格、电平、屏体高度和安装方向。
