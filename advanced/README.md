# STM32 采集、通信和控制实验板

[竞赛题目](https://oshwhub.com/activities/ai-hardware-tool-ecosystem) · [直流供电修订](power.md) · [全系列器件包络](assembly.json) · [生成和检查代码](../tools/pro9)

每块板都有原生工程、原理图和 PCB 预览、BOM、贴片坐标、Gerber、钻孔数据及诊断固件。下载整份目录，在嘉立创 EDA 专业版打开对应 `out` 目录中的 `.eprj3` 文件，保留同目录的 `sch`、`pcb` 子目录。先看各板接线表，特别留意调试器供电方向。

| 板号 | 层数 | 功能与主要器件 |
|---|---:|---|
| [B21](B21) | 2 | 双 TMP75 测温，TCA9534 控制四灯并读四路开关 |
| [B22](B22) | 2 | ADS1115 四路低速输入，DAC7571 单路电压输出 |
| [B23](B23) | 2 | 两路 RS232 和两个数字温度探头 |
| [B41](B41) | 4 | INA219 低压电流监测，四路电压采样与双点测温 |
| [B42](B42) | 4 | CAN 收发器、四路采样、四输入四指示 |
| [B43](B43) | 4 | CAN 物理层、双路 RS232、双温度采集 |
| [B61](B61) | 6 | 双 ADC 及双 DAC，八进两出，分时采样 |
| [B62](B62) | 6 | CAN、低压功耗及温度监测、四路采样 |
| [B63](B63) | 6 | 双串口控制接口、模拟输入输出、数字输入和状态显示 |
| [AF](AF) | 2 | 上一版环境终端，已更新接线端子和排针 |

## 从需求到改版

安装 Python、Node.js、NumPy、Shapely 和 openpyxl。在仓库根目录按顺序运行以下 PowerShell 命令。输出目录必须尚不存在。

```powershell
python tools/pro9/wish.py "四层功耗和温度监测" ../meter/B41
python tools/pro9/wish.py "六层 CAN 功率与温度监测" ../remote/B62 --source ../meter/B41 --lock U1 U2 J1 J2 J3 Y1
python tools/pro9/assembly.py
```

这条路径按关键词匹配九个固定组合，从冻结的功能块重建输入并比对已复验工程的散列。第二条命令比较两个方案，输出的 `change.json` 记录器件位号、换型、移动与重接网络。锁定项按型号、位置和旋转角检查，不能保证保留用户自行改动的布线。成本只统计 [JLCSearch](https://jlcsearch.tscircuit.com/) 查询到的部分元件单价，美元估算，未计价的位号另列，不含板费、焊接、税费和运费。

[B22 降亮度复验记录](revision.json)已核对 41 个器件和 574 个冻结对象。要在原工程上实际改版，运行 `python tools/pro9/revise.py advanced/B22 ../lowlight`。脚本复制源工程，把 PC13 指示灯 R6 从 1 kΩ 改为 2.2 kΩ，重新导出并按元件唯一标识比对位置、角度、走线、过孔和网络。需本机立创专业版 CLI，环境变量 `LCEDA_PRO_CLI` 指向程序，`EASYEDA_SKILL` 指向 easyeda-eprj3 的 scripts 目录。仓库没有打包第三方客户端和技能。该例只更改限流电阻，其他型号和布局改动应重新验算。

全量生成依赖同一套客户端和技能。用 `python tools/pro9/design.py ../work B22` 生成输入，执行 `node "$env:EASYEDA_SKILL/build.js" --design ../work/B22/design.json --dir ../work/B22/base --force --allow-drc --allow-lint` 生成未布线底稿。用 `zig cc -O3 -shared tools/pro9/grid.c -o ../work/grid.dll` 构建寻路器，依次运行下列命令。底稿告警仅允许在放置阶段记录，交付以回读检查结果为准。

```powershell
python tools/pro9/build.py ../work/B22 ../work/grid.dll
python tools/pro9/build.py ../work/B22 export
python tools/pro9/check.py ../work/B22
```

## 制板和上电边界

- 共用 STM32F103C8T6，USB-C 仅取 5 V，CC1、CC2 各接 5.1 kΩ 下拉。AP2112 输出 3.3 V。首次使用限流电源，裸板断电查短路。不要从调试器或外设反向送电。未配置 12 V 降压、反接、浪涌或隔离保护。
- 顶底层走信号并铺地。四层内层为 GND、V33，六层依次为 GND、V33、VBUS、GND。外层最小布线宽 8 mil，过孔外径 26 mil、孔径 12 mil。下单时核对[嘉立创工艺](https://www.jlc.com/portal/vtechnology.html)和实际叠层。未做阻抗控制与信号完整性仿真。
- 使用外部 8 MHz 有源振荡器，软件选择 HSE 旁路。诊断程序使用内部 8 MHz，并读取 HSERDY。J2 下载口以 3.3 V 为参考，J3 为 9600、8N1 的 3.3 V 串口。接收端接板上 TX。所有诊断程序均可用 Arm GNU Toolchain 重新编译。未实测上电、烧写、传感器精度、串口回环和 CAN 通信。
- 原理图 ATTRMATCHCODE 涉及自定义器件的商城属性匹配，按 BOM 厂家型号和封装订货。客户机导出的物料与 [立创商城](https://www.lcsc.com/) 页面逐号核对，库存和交期需下单时确认。Y1 及通用阻容不指定库存。纯电路网表检查不覆盖机械公差、返修空间和热设计。
- 本地 D007 包含刻意留空的芯片引脚及连接器机械固定片。D010 将 USB-C 槽长当作圆孔直径，实物设计按 0.60 mm 槽宽、1.40/1.70 mm 总长核对，名义端部铜环约 0.26 mm。保留工具原始提示。原理图用网络标记连接 GND、VBUS，底稿检查器另提示未单设电源旗标。量产须进行首件试装与板厂 DFM。

## 选型依据和参考资料

[STM32F103](https://www.st.com/en/microcontrollers-microprocessors/stm32f103c8.html) · [公开最小系统](https://stm32-base.org/boards/STM32F103C8T6-Blue-Pill.html) · [AP2112](https://www.diodes.com/assets/Datasheets/AP2112.pdf) · [ASFL1](https://abracon.com/Oscillators/ASFL1.pdf) · [JST PH 图纸第 5、7 页](https://www.jst.co.uk/downloads/series/ePH.pdf)

[温度](https://www.ti.com/lit/ds/symlink/tmp75.pdf) · [采样](https://www.ti.com/lit/ds/symlink/ads1115.pdf) · [输出](https://www.ti.com/lit/ds/symlink/dac7571.pdf) · [分流监测](https://www.ti.com/lit/ds/symlink/ina219.pdf) · [数字扩展](https://www.ti.com/lit/ds/symlink/tca9534.pdf) · [CAN](https://www.ti.com/lit/ds/symlink/sn65hvd230.pdf) · [RS232](https://www.ti.com/lit/ds/symlink/max3232.pdf)

[任务组织](https://v.douyin.com/Vgdz09IoFoo/) · [固件流程](https://v.douyin.com/k_cDgLsocUw/) · [命令行固件参考仓库](https://github.com/Soul454/mcu-firmware-skill) · [RK3588 图文](https://v.douyin.com/TXqkH7SXB1I/) · [立创 CLI](https://v.douyin.com/QwW2XOOoiZ4/)。视频与图文用于了解流程，尺寸和电气边界按原厂资料核对。
