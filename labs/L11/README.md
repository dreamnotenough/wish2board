# L11 · 超声测距仪

[嘉立创三维](review/front.jpg) · [旋转视角](review/tilt.jpg) · [原理图](review/schematic.png) · [PCB 视图](review/pcb.jpg) · [客户端记录](review/client.json)

定时器输出占用 PA9，数据改由独立 RS232 通道发送。

**STM32F103C8T6　·　2 层　·　142 引脚 / 32 网络 / 37 器件**

[打开工程目录](out/) · [引脚接线图](sch.png) · [顶层走线示意](pcb.png) · [板上用料](bom.csv) · [固件与命令](../firmware/README.md) · [下载 L11.hex](../firmware/L11.hex)

请先下载完整目录。保留 out 里的 pcb 和 sch 两个子目录，用嘉立创 EDA 专业版打开 `L11 超声测距仪.eprj3`。使用 J2 的 SWD 接口写入本板固件，下载器只检测目标电压，不要反向供电。

## 需要另配的模块

- **检测与控制**　SRF08 超声模块 0x70、无源蜂鸣器和独立 3.3 V 输入驱动、USB 转 RS232 适配器。
- **显示**　LCD1602 配 PCF8574 背包 0x27，P0 接 RS、P1 接 RW、P2 接 EN、P3 控背光、P4 至 P7 接 D4 至 D7。
- **总线**　J4 从 1 到 4 脚依次为 3.3 V、SCL、SDA、GND。外设并联，地址均按七位表示。板上 R8、R9 均为 3.3k。5 V 外设独立低压供电，经过双向 I²C 电平转换后再接入。核对模块上拉并联值，低压侧不能上拉到 5 V。短线连接，先共地后供电。

## 接线与验证

SRF08 经电平转换接 J4，J3.2 仅接蜂鸣器驱动输入。驱动输入外加下拉；磁性蜂鸣器使用带续流保护的驱动。J5.1 接 PC 的 RX，J5.2 接 PC 的 TX，J5.3 共地。

J5 通道 A 为 RS232 电平，J3.2 已改作蜂鸣驱动信号。 串口为 9600、8N1。用平整垂直靶板比较近、中、远三点。示波器核对 PA9 频率及进入、退出阈值。检查超量程和无回波时的提示。J5 是 RS232 电平，不接 TTL 转换线。

**上电前**　J1 仅输入 5 V。断电量测 3.3 V 对地阻值，先限流单板上电，确认电源正常后断电加接外设。扩展口仅接信号和小电流逻辑，不为泵、灯、继电器或雾化片供电。尚未完成整机实测。

![基于实际引脚网络的分块接线图](sch.png)

## 板上连接器

| 位号 | 型号 | 引脚与网络 |
|---|---|---|
| J2 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SWDIO · 3 SWCLK · 4 GND |
| J3 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 UART_TX · 3 UART_RX · 4 GND |
| J4 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SCL · 3 SDA · 4 GND |
| J5 | B6B-PH-SM4-TB(LF)(SN) | 1 TXA · 2 RXA · 3 GND · 4 GND · 5 TXB · 6 RXB |

## 设计与复核

沿用 B23 的器件位置、铜线和叠层。R8 从 4.7k 调至 3.3k、R9 从 4.7k 调至 3.3k、R6 从 1k 调至 2.2k。模块单独购买，板上物料表不包括外部接线、模块及其保护电路。

[立创商城 C8734](https://item.szlcsc.com/9243.html) · [核对封装与引脚](https://easyeda.com/api/products/C8734/components?version=6.5.22) · [ST 产品页](https://www.st.com/en/microcontrollers-microprocessors/stm32f103c8.html)

[网表比对](out/netcheck.txt)通过。[6 mil 静态检查](out/drc.txt)为 0 错误、5 条提示。D007 涉及未连接焊盘，D010 涉及 J1 的四个固定槽。已保留原始提示，对照底板的无网络引脚和槽孔复核记录，未改动这些焊盘。下单前仍需在客户端重新检查规则、槽孔焊环、插接方向和装配干涉，重导制造文件。不能用底板的物料清单下单。

![顶层焊盘与铜线坐标示意，省略覆铜与部分丝印](pcb.png)
