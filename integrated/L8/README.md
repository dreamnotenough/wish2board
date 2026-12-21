# L8 数字照度计 集成版

[嘉立创原理图](review/schematic.png) · [PCB](review/pcb.jpg) · [三维](review/front.jpg) · [旋转](review/tilt.jpg) · [规则记录](review/client.json) · [钻孔及铜层](review/gerber.zip)

**4 层 · 52 个器件**　[工程目录](out/) · [板上用料](bom.csv) · [固件](../firmware/L8.hex) · [编译、串口与校准](../firmware/README.md)

## 板载功能与外接件

U1 STM32F103C8T6、U2 AP2112K-3.3TRG1、U3 INA219AIDR、U4 ADS1115IDGSR、U5 TMP75AIDR、U6 TMP75AIDR、U7 BH1750FVI-TR。

BH1750 0x23 高分辨率模式，按默认 MTreg 返回值除以 1.2 得 lx。光敏窗口不得被屏幕、外壳或排线遮挡；显示屏漏光需校准。



## 显示与装配

屏位使用 PZ254V 四针接口，焊接 3.3 V、0.96 英寸 SSD1306 屏组件，地址 0x3C，顺序必须是 GND、VCC、SCL、SDA。屏组件另购，核对不超过 27 × 27 mm 的外廓，底面抬高至少 3 mm，避开下方电容。三维图显示连接位，未建屏体模型。

| 接口 | 规格 | 针脚与网络 |
|---|---|---|
| J1 | TYPE-C-31-M-12 | A1B12 GND · B1A12 GND · A4B9 VBUS · B4A9 VBUS · A5 CC1 · B5 CC2 · A6 NC · B6 NC · A7 NC · B7 NC · A8 NC · B8 NC · 1 GND · 2 GND · 3 GND · 4 GND |
| J2 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SWDIO · 3 SWCLK · 4 GND |
| J3 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 UART_TX · 3 UART_RX · 4 GND |
| J4 | B3B-PH-SM4-TB(LF)(SN) | 1 SHP · 2 SHM · 3 GND |
| J5 | B6B-PH-SM4-TB(LF)(SN) | 1 GND · 2 INA0 · 3 INA1 · 4 INA2 · 5 INA3 · 6 GND |
| J6 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SCL · 3 SDA · 4 GND |
| J7 | PZ254V-11-04P | 1 GND · 2 V33 · 3 SCL · 4 SDA |

## 调试

先断开负载，J1 限流供电，核对 V33，J2 用 SWD 下载本板固件。串口 9600、8N1。J3 使用 3.3 V TTL，交叉接收发并共地，适配器电源脚悬空。

500–600、450–500、480–600 nm 为要求覆盖的波段，三档用同一宽带光敏器件，不分光。超过 1000 lx 报警。这些是设计参数，尚未实板验证。打样前重查器件规格、电平、屏体高度和安装方向。
