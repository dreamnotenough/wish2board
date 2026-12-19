# L6 · 恒照度台灯控制器

[嘉立创三维](review/front.jpg) · [旋转视角](review/tilt.jpg) · [原理图](review/schematic.png) · [PCB 视图](review/pcb.jpg) · [客户端记录](review/client.json)

在工作面放置照度探头，以实际光照反馈调整 PWM。人体存在与计时分开测试。

**STM32F103CBT6　·　4 层　·　158 引脚 / 36 网络 / 41 器件**

[打开工程目录](out/) · [引脚接线图](sch.png) · [顶层走线示意](pcb.png) · [板上用料](bom.csv) · [固件与命令](../firmware/README.md) · [下载 L6.hex](../firmware/L6.hex)

请先下载完整目录。保留 out 里的 pcb 和 sch 两个子目录，用嘉立创 EDA 专业版打开 `L6 恒照度台灯控制器.eprj3`。使用 J2 的 SWD 接口写入本板固件，下载器只检测目标电压，不要反向供电。

## 需要另配的模块

- **检测与控制**　BH1750 0x23、DS3231 0x68、PCF8574 0x21、可限定感应距离的低有效存在传感器、PCA9685 0x41、低压恒流调光驱动。
- **显示**　LCD1602 配 PCF8574 背包 0x27，P0 接 RS、P1 接 RW、P2 接 EN、P3 控背光、P4 至 P7 接 D4 至 D7。
- **总线**　J5 从 1 到 4 脚依次为 3.3 V、SCL、SDA、GND。外设并联，地址均按七位表示。板上 R8、R9 均为 2.2k。5 V 外设独立低压供电，经过双向 I²C 电平转换后再接入。核对模块上拉并联值，低压侧不能上拉到 5 V。短线连接，先共地后供电。

## 接线与验证

J5 接总线。PCF8574 的 P0 接开漏存在信号。PCA9685 的 CH0 接高电平有效 PWM 输入。执行器独立供电，OE 上拉默认禁用，外部使能及过温保护正常后再允许输出。时钟先校时，检查掉电标志。

J3.2 接 USB 转串口模块的 RX，J3.3 接 TX，J3.4 共地，使用 3.3 V TTL 电平。 串口为 9600、8N1。以照度计对齐受光面，在目标距离内外静坐和移动，核对有人、无人延时和不可达照度下的限幅。关闭多块模块的冗余上拉，5 V 模块使用电平转换。传感器检测范围须按实物标定。

**上电前**　J1 仅输入 5 V。断电量测 3.3 V 对地阻值，先限流单板上电，确认电源正常后断电加接外设。扩展口仅接信号和小电流逻辑，不为泵、灯、继电器或雾化片供电。尚未完成整机实测。

![基于实际引脚网络的分块接线图](sch.png)

## 板上连接器

| 位号 | 型号 | 引脚与网络 |
|---|---|---|
| J2 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SWDIO · 3 SWCLK · 4 GND |
| J3 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 UART_TX · 3 UART_RX · 4 GND |
| J4 | B6B-PH-SM4-TB(LF)(SN) | 1 TXA · 2 RXA · 3 GND · 4 GND · 5 TXB · 6 RXB |
| J5 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SCL · 3 SDA · 4 GND |
| J6 | B3B-PH-SM4-TB(LF)(SN) | 1 CAN_H · 2 CAN_L · 3 GND |

## 设计与复核

沿用 B43 的器件位置、铜线和叠层。U1 从 STM32F103C8T6 调至 STM32F103CBT6、R8 从 4.7k 调至 2.2k、R9 从 4.7k 调至 2.2k。模块单独购买，板上物料表不包括外部接线、模块及其保护电路。

[立创商城 C8304](https://item.szlcsc.com/8796.html) · [核对封装与引脚](https://easyeda.com/api/products/C8304/components?version=6.5.22) · [ST 产品页](https://www.st.com/en/microcontrollers-microprocessors/stm32f103cb.html)

[网表比对](out/netcheck.txt)通过。[6 mil 静态检查](out/drc.txt)为 0 错误、5 条提示。D007 涉及未连接焊盘，D010 涉及 J1 的四个固定槽。已保留原始提示，对照底板的无网络引脚和槽孔复核记录，未改动这些焊盘。下单前仍需在客户端重新检查规则、槽孔焊环、插接方向和装配干涉，重导制造文件。不能用底板的物料清单下单。

![顶层焊盘与铜线坐标示意，省略覆铜与部分丝印](pcb.png)
