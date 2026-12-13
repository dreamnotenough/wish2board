# AF · STM32 环境采集与显示终端

[原理图](out/sch.png) · [PCB](out/pcb.png) · [网表比对](out/netcheck.txt) · [工艺记录](audit.json) · [固件源码](firmware/main.c) · [烧录文件](firmware/terminal.hex)

基于 Q 板的 STM32F103C8T6，增加了两组共用总线的焊线接口、两只 4.7 kΩ 上拉电阻。温湿度探头与屏幕属于外接模块，需另备。板上 22 个元件、100 个焊盘，保留 8 MHz 晶振，示例固件使用复位默认的内部 8 MHz 时钟。

## 接线

断电后按焊盘编号接线。J1 至 J5 是顶面焊盘，焊细线并固定线束，或用探针。库名中 HDR 表示逻辑接口，板上无排针钻孔。两组总线均从上到下为 1 至 4，模块端排针顺序可能不同。

| 接口 | 1 | 2 | 3 | 4 | 用途 |
|---|---|---|---|---|---|
| J1 | 5 V | GND | — | — | 限流输入 |
| J2 | 3.3 V 参考 | SWDIO | SWCLK | GND | 下载器只感知电压 |
| J3 | 3.3 V | PA9 TX | PA10 RX | GND | 3.3 V 串口，TX 接接收端 |
| J4 | 3.3 V | PB6 SCL | PB7 SDA | GND | SHT30，7 位地址 0x44 |
| J5 | 3.3 V | PB6 SCL | PB7 SDA | GND | SSD1306，128 × 64，地址 0x3C |

模块需要支持 3.3 V，禁止使用带 5 V 上拉的转接板。若模块已带上拉，核对并联等效阻值，必要时不装 R4、R5。两根总线各自需要有效上拉。外接模块各自应有近端去耦。不要通过下载器或串口模块同时供电。

## 首次测试

1. 先不接外设，断电检查电源与地之间有无短路。J1 接限流 5 V，起步限流 100 mA，测 J2 第 1 脚约 3.3 V。若进入限流或稳压器明显发热，立即断开。
2. 在 3.3 V 稳定时通过 SWD 写入 HEX，复位。串口为 9600、8N1。无传感器时预期每秒左右输出一次 `SHT30 ERR`，PC13 低电平告警。若无输出，先核对共地和 PA9 对端，再查复位与 BOOT0。
3. 断电接入 J4，读数正常后再接 J5，每次均核对总电流。正常时串口输出温度与相对湿度，显示屏上排为摄氏度，下排为相对湿度百分数。缺屏不阻断串口。若屏上横线持续出现，检查传感器地址、接线和 CRC。总线空闲应接近 3.3 V。两路共享总线，任一模块持续拉低都会影响另一模块。
4. 在安装 Arm GNU Toolchain 并将其 bin 加入 PATH 后，用 PowerShell 在此目录执行 `./firmware/build.ps1`。启动代码只支持零数据段和零 BSS，增加静态可写变量前要完善初始化。

## 核验范围

已重建铺铜并核对 73 个电气引脚、27 个空脚、6 mil 间距、铜区、成品文件和包络。原理图客户端有 21 项网格提示。生成器另报 GND 使用网络标记、未单设电源旗标及布局提示，保留[构建记录](build-check.txt)。未进行打样、下载、总线时序或温升实测。器件材料须按原厂型号配套，尤其是晶振负载和稳压器输出电容。

[STM32F103C8](https://www.st.com/en/microcontrollers-microprocessors/stm32f103c8.html) · [RM0008](https://www.st.com/resource/en/reference_manual/cd00171190.pdf) · [Sensirion SHT30](https://sensirion.com/products/catalog/SHT30-DIS-B) · [SSD1306 数据手册](https://cdn-shop.adafruit.com/datasheets/SSD1306.pdf)

