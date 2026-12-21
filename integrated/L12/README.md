# L12 智能花盆控制器 集成版

[嘉立创原理图](review/schematic.png) · [PCB](review/pcb.jpg) · [三维](review/front.jpg) · [旋转](review/tilt.jpg) · [规则记录](review/client.json) · [钻孔及铜层](review/gerber.zip)

**6 层 · 58 个器件**　[工程目录](out/) · [板上用料](bom.csv) · [固件](../firmware/L12.hex) · [编译、串口与校准](../firmware/README.md)

## 板载功能与外接件

U1 STM32F103CBT6、U2 AP2112K-3.3TRG1、U4 ADS1115IDGSR、Q1 AO3400A、U8 SHT30-DIS-B2.5KS、Q2 AO3400A、U9 BH1750FVI-TR。

J5.2 土壤湿度输入，干 2.5 V、湿 0.8 V。J5.3 用 10 kΩ 上拉至 3.3 V，有水闭合浮球接地。BH1750 0x23、SHT30 0x44、PA8 经 1 kHz PWM 控灯，PB0 经 GPIO 控泵，均高有效。J9 接泵，J10 接灯。外接土壤探头、浮球和带保护的低压负载。定期检查软管与泵，严禁无人值守浇灌。

输出为低边开关。负载正端与独立低压电源正端同接 1 脚，负端接 2 脚，电源地接 3 脚。先用限流 3.3 V 和带串联电阻的 LED 做空载控制验证。实际负载前须核验电流、温升、续流保护和关断状态。涉及水的设备必须增加独立缺水与超时断电联锁。

## 显示与装配

屏位使用 PZ254V 四针接口，焊接 3.3 V、0.96 英寸 SSD1306 屏组件，地址 0x3C，顺序必须是 GND、VCC、SCL、SDA。屏组件另购，核对不超过 27 × 27 mm 的外廓，底面抬高至少 3 mm，避开下方电容。三维图显示连接位，未建屏体模型。

| 接口 | 规格 | 针脚与网络 |
|---|---|---|
| J1 | TYPE-C-31-M-12 | A1B12 GND · B1A12 GND · A4B9 VBUS · B4A9 VBUS · A5 CC1 · B5 CC2 · A6 NC · B6 NC · A7 NC · B7 NC · A8 NC · B8 NC · 1 GND · 2 GND · 3 GND · 4 GND |
| J2 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SWDIO · 3 SWCLK · 4 GND |
| J3 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 UART_TX · 3 UART_RX · 4 GND |
| J5 | B6B-PH-SM4-TB(LF)(SN) | 1 GND · 2 INA0 · 3 INA1 · 4 INA2 · 5 INA3 · 6 GND |
| J8 | PZ254V-11-04P | 1 GND · 2 V33 · 3 SCL · 4 SDA |
| J9 | B3B-PH-SM4-TB(LF)(SN) | 1 PPUMP · 2 DPUMP · 3 GND |
| J10 | B3B-PH-SM4-TB(LF)(SN) | 1 PLAMP · 2 DLAMP · 3 GND |

## 调试

先断开负载，J1 限流供电，核对 V33，J2 用 SWD 下载本板固件。串口 9600、8N1。J3 使用 3.3 V TTL，交叉接收发并共地，适配器电源脚悬空。

湿度下限 30/35/20%，上限 70/75/60%。单次上限 30/45/60 秒，提前 1 秒请求关断，超时锁定至有水且湿度恢复到上限。低于 500 lx 持续 2/3/5 分钟后补光，恢复 30 秒后停。这些是设计参数，尚未实板验证。打样前重查器件规格、电平、屏体高度和安装方向。
