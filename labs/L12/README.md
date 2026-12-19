# L12 · 智能花盆控制器

[嘉立创三维](review/front.jpg) · [旋转视角](review/tilt.jpg) · [原理图](review/schematic.png) · [PCB 视图](review/pcb.jpg) · [客户端记录](review/client.json)

水泵与补光分路控制，水位输入采用有水接地、断线按缺水处理。

**STM32F103CBT6　·　6 层　·　170 引脚 / 32 网络 / 49 器件**

[打开工程目录](out/) · [引脚接线图](sch.png) · [顶层走线示意](pcb.png) · [板上用料](bom.csv) · [固件与命令](../firmware/README.md) · [下载 L12.hex](../firmware/L12.hex)

请先下载完整目录。保留 out 里的 pcb 和 sch 两个子目录，用嘉立创 EDA 专业版打开 `L12 智能花盆控制器.eprj3`。使用 J2 的 SWD 接口写入本板固件，下载器只检测目标电压，不要反向供电。

## 需要另配的模块

- **检测与控制**　电容土壤探头、浮球、10 kΩ 上拉、BH1750 0x23、SHT30 0x44、PCA9685 0x41、低压泵和补光驱动。
- **显示**　3.3 V SSD1306 128×64 OLED，地址 0x3C。
- **总线**　J7 从 1 到 4 脚依次为 3.3 V、SCL、SDA、GND。外设并联，地址均按七位表示。板上 R8、R9 均为 2.2k。5 V 外设独立低压供电，经过双向 I²C 电平转换后再接入。核对模块上拉并联值，低压侧不能上拉到 5 V。短线连接，先共地后供电。

## 接线与验证

J5.2 接土壤探头输出，J5.3 以 10 kΩ 上拉至 J7.1，浮球有水时将 J5.3 接至 J5.1。J7 接 I²C。CH0 经恒流驱动补光，CH1 经带续流保护的驱动控制泵，两路均为高有效。

J3.2 接 USB 转串口模块的 RX，J3.3 接 TX，J3.4 共地，使用 3.3 V TTL 电平。 串口为 9600、8N1。先用假负载校验干土 2.50 V、湿土 0.80 V 假设，换探头后必须标定。OE 上拉默认禁用，水泵独立串接浮球联锁、限流和硬件超时断电。测试断线、缺水、总线锁死和重启，故障时不得继续供水。

**上电前**　J1 仅输入 5 V。断电量测 3.3 V 对地阻值，先限流单板上电，确认电源正常后断电加接外设。扩展口仅接信号和小电流逻辑，不为泵、灯、继电器或雾化片供电。尚未完成整机实测。

![基于实际引脚网络的分块接线图](sch.png)

## 板上连接器

| 位号 | 型号 | 引脚与网络 |
|---|---|---|
| J2 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SWDIO · 3 SWCLK · 4 GND |
| J3 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 UART_TX · 3 UART_RX · 4 GND |
| J4 | B3B-PH-SM4-TB(LF)(SN) | 1 SHP · 2 SHM · 3 GND |
| J5 | B6B-PH-SM4-TB(LF)(SN) | 1 GND · 2 INA0 · 3 INA1 · 4 INA2 · 5 INA3 · 6 GND |
| J6 | B3B-PH-SM4-TB(LF)(SN) | 1 CAN_H · 2 CAN_L · 3 GND |
| J7 | B4B-PH-SM4-TB(LF)(SN) | 1 V33 · 2 SCL · 3 SDA · 4 GND |

## 设计与复核

沿用 B62 的器件位置、铜线和叠层。U1 从 STM32F103C8T6 调至 STM32F103CBT6、R8 从 4.7k 调至 2.2k、R9 从 4.7k 调至 2.2k、C12 从 10nF 调至 470nF、C13 从 10nF 调至 100nF。模块单独购买，板上物料表不包括外部接线、模块及其保护电路。

[立创商城 C8304](https://item.szlcsc.com/8796.html) · [核对封装与引脚](https://easyeda.com/api/products/C8304/components?version=6.5.22) · [ST 产品页](https://www.st.com/en/microcontrollers-microprocessors/stm32f103cb.html)

[网表比对](out/netcheck.txt)通过。[6 mil 静态检查](out/drc.txt)为 0 错误、5 条提示。D007 涉及未连接焊盘，D010 涉及 J1 的四个固定槽。已保留原始提示，对照底板的无网络引脚和槽孔复核记录，未改动这些焊盘。下单前仍需在客户端重新检查规则、槽孔焊环、插接方向和装配干涉，重导制造文件。不能用底板的物料清单下单。

![顶层焊盘与铜线坐标示意，省略覆铜与部分丝印](pcb.png)
