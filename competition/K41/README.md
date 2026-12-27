# K41 · 照度窗跟踪与在位联锁控制板

由 L6 原生工程增量派生，保留基线布局与网络，工程标题可能仍显示原板号，按本目录与 patch.json 识别版本。只刷 firmware/K41.hex。未实板验证。

R12 为 330 Ω 门极串阻，3.3 V 理想驱动的初始电流上限约 10 mA。R13 为 47 kΩ 下拉，复位时保持关断。相较 100 Ω 基线须额外检查开关沿和温升。只接限流 3.3 V 的小电流指示灯，串联 330 Ω，不用于大功率开关。
PB1 低有效，有人持续 2 秒后启用调光，离开立即在下一次采样关闭。两档目标为 350 和 550 lx，±15 lx 死区，单次 PWM 改变不超过 3 个百分点。BH1750 与 RTC 必须正常。用照度计核准误差，记录遮光前后读数和恢复时间，检查无人及传感器断线时关断。关断是软件动作，不能取代独立保护。

先断电查短路，J1 限流 USB-C 供电，J2 接 SWD，J3 为 3.3 V TTL 串口 9600、8N1，交叉连接并共地，禁止反送电。核对物料耐压和方向后再打样。

| 接口 | 规格 | 针脚与网络 |
|---|---|---|
| J1 | TYPE-C-31-M-12 | A1B12 GND · B1A12 GND · A4B9 VBUS · B4A9 VBUS · A5 CC1 · B5 CC2 · A6 NC · B6 NC · A7 NC · B7 NC · A8 NC · B8 NC · 1 GND · 2 GND · 3 GND · 4 GND |
| J2 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SWDIO · 3 SWCLK · 4 GND |
| J3 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 UART_TX · 3 UART_RX · 4 GND |
| J5 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SCL · 3 SDA · 4 GND |
| J7 | HS96L03W2C03 | 1 GND · 2 V33 · 3 SCL · 4 SDA |
| J8 | B3B-PH-SM4-TB(LF)(SN) | 1 PLAMP · 2 DLAMP · 3 GND |
| J9 | B3B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 NEAR · 3 GND |
