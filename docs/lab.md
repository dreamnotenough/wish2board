[本版供电及排针变更优先于下列旧版接口描述](../advanced/power.md)

# 三十份工程的选择与测量
按编号打开目录，在嘉立创 EDA 专业版中打开其中的 eprj3 文件。保持 pcb 和 sch 子目录相对位置不变。所有电压与频率都是计算或预期值，未进行实物测试。

| 编号 | 工程与检查文件 | 层数 | 6 mil 错误 / 警告 |
|---|---|---:|---:|
| A | [锂电呼吸灯-布局A](../cases/A/out/) | 2 | 0 / 5 |
| B | [呼吸灯改版](../cases/B/out/) | 2 | 0 / 5 |
| D | [锂电呼吸灯-4层](../cases/D/out/) | 4 | 0 / 5 |
| E | [锂电呼吸灯-6层](../cases/E/out/) | 6 | 0 / 5 |
| K | [锂电呼吸灯-16P-v2](../cases/K/out/) | 2 | 0 / 5 |
| N | [锂电呼吸灯-16P-N](../cases/N/out/) | 2 | 0 / 5 |
| L | [3通道低压调光](../cases/L/out/) | 2 | 0 / 5 |
| M | [4通道低压调光](../cases/M/out/) | 2 | 0 / 5 |
| P | [TB6612 双路电机驱动模块](../cases/P/out/) | 2 | 0 / 1 |
| R | [双路电源与压降测量](../cases/R/out/) | 2 | 0 / 5 |
| Q | [STM32 最小系统板（LQFP-48 + 8MHz + LDO）](../cases/Q/out/) | 2 | 0 / 1 |
| F | [WB-F 双级脉宽平滑](../cases/F/out/) | 2 | 0 / 1 |
| G | [WB-G 交流耦合与隔直](../cases/G/out/) | 2 | 0 / 1 |
| H | [WB-H 语音频带无源滤波](../cases/H/out/) | 2 | 0 / 1 |
| I | [WB-I 低压 ADC 分压前端](../cases/I/out/) | 2 | 0 / 1 |
| J | [WB-J 双级高通实验](../cases/J/out/) | 2 | 0 / 1 |
| O | [WB-O 双路音频无源混合](../cases/O/out/) | 2 | 0 / 1 |
| S | [WB-S 四位加权电阻数模转换](../cases/S/out/) | 2 | 0 / 1 |
| U | [WB-U 三色逻辑电平指示](../cases/U/out/) | 2 | 0 / 1 |
| V | [WB-V 双通道差分采样滤波](../cases/V/out/) | 2 | 0 / 1 |
| W | [WB-W 双路串口交叉适配](../cases/W/out/) | 2 | 0 / 1 |
| X | [WB-X 电阻编码按键采样](../cases/X/out/) | 2 | 0 / 1 |
| Y | [WB-Y 双通道开漏接口](../cases/Y/out/) | 2 | 0 / 1 |
| Z | [WB-Z 电流环采样转电压](../cases/Z/out/) | 2 | 0 / 1 |
| T | [WB-T 热敏电阻与参考电压比较](../cases/T/out/) | 2 | 0 / 1 |
| AA | [WB-AA 双输入或非门](../cases/AA/out/) | 2 | 0 / 1 |
| AB | [WB-AB 双输入与非门](../cases/AB/out/) | 2 | 0 / 1 |
| AC | [WB-AC 微电流输入指示灯](../cases/AC/out/) | 2 | 0 / 1 |
| AD | [WB-AD 慢沿延时反相](../cases/AD/out/) | 2 | 0 / 1 |
| AE | [WB-AE 五伏逻辑转三伏三反相](../cases/AE/out/) | 2 | 0 / 1 |

## 复现方法
主案例及拒单测试按[首页](../README.md)复现。F 至 J、O、S 至 Z、AA 至 AE 为参数化设计。在已经配置专业版工具链的仓库根目录运行以下示例。输出到新的空目录，保留原工程。

~~~powershell
python tools/lab_cards.py build/v3 F G H I J
python tools/lab_matrix.py build/v3 O S T U V W X Y Z
python tools/lab_logic.py build/v3 AA AB AC AD AE
python tools/lab_finish.py build/v3 F G H I J O S T U V W X Y Z AA AB AC AD AE
~~~

每个目录应有原理图、PCB、网表、检查摘要和三种制造文件。先检查输出中的报错及 finish-note.json，再打开工程。仅能使用本机已有的专业版客户端与脚本，不要把未核实的命令发给工程里的第三方服务。

## A　锂电呼吸灯-布局A

[原理图](../cases/A/out/sch.png) · [布线图](../cases/A/out/pcb.png) · [检查记录](../cases/A/out/finish-note.json)

仅用于带保护的单节锂电池。上电前核对电池座极性、充电倍率与散热。

6 mil 检查无错误。器件包络最小间距 0.287 mm，最近为 C1 与 U2。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J2 的 1 脚接 VBAT，2 脚接 GND。

USB-C 采用韩荣 TYPE-C-31-M-12，C165948。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## B　呼吸灯改版

[原理图](../cases/B/out/sch.png) · [布线图](../cases/B/out/pcb.png) · [检查记录](../cases/B/out/finish-note.json)

仅用于带保护的单节锂电池。上电前核对电池座极性、充电倍率与散热。

6 mil 检查无错误。器件包络最小间距 0.287 mm，最近为 C1 与 U2。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J2 的 1 脚接 VBAT，2 脚接 GND。

USB-C 采用韩荣 TYPE-C-31-M-12，C165948。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## D　锂电呼吸灯-4层

[原理图](../cases/D/out/sch.png) · [布线图](../cases/D/out/pcb.png) · [检查记录](../cases/D/out/finish-note.json)

仅用于带保护的单节锂电池。上电前核对电池座极性、充电倍率与散热。

6 mil 检查无错误。器件包络最小间距 0.287 mm，最近为 C1 与 U2。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J2 的 1 脚接 VBAT，2 脚接 GND。

USB-C 采用韩荣 TYPE-C-31-M-12，C165948。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## E　锂电呼吸灯-6层

[原理图](../cases/E/out/sch.png) · [布线图](../cases/E/out/pcb.png) · [检查记录](../cases/E/out/finish-note.json)

仅用于带保护的单节锂电池。上电前核对电池座极性、充电倍率与散热。

6 mil 检查无错误。器件包络最小间距 0.287 mm，最近为 C1 与 U2。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J2 的 1 脚接 VBAT，2 脚接 GND。

USB-C 采用韩荣 TYPE-C-31-M-12，C165948。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## K　锂电呼吸灯-16P-v2

[原理图](../cases/K/out/sch.png) · [布线图](../cases/K/out/pcb.png) · [检查记录](../cases/K/out/finish-note.json)

仅用于带保护的单节锂电池。上电前核对电池座极性、充电倍率与散热。

6 mil 检查无错误。器件包络最小间距 0.287 mm，最近为 C1 与 U2。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J2 的 1 脚接 VBAT，2 脚接 GND。

USB-C 采用韩荣 TYPE-C-31-M-12，C165948。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## N　锂电呼吸灯-16P-N

[原理图](../cases/N/out/sch.png) · [布线图](../cases/N/out/pcb.png) · [检查记录](../cases/N/out/finish-note.json)

仅用于带保护的单节锂电池。上电前核对电池座极性、充电倍率与散热。

6 mil 检查无错误。器件包络最小间距 0.287 mm，最近为 C1 与 U2。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J2 的 1 脚接 VBAT，2 脚接 GND。

USB-C 采用韩荣 TYPE-C-31-M-12，C165948。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## L　3通道低压调光

[原理图](../cases/L/out/sch.png) · [布线图](../cases/L/out/pcb.png) · [检查记录](../cases/L/out/finish-note.json)

USB-C 的两路 CC 分别通过 5.1 kΩ 下拉。各通道独立振荡。外接输出为低端开关，只适用自带限流的轻载指示灯，须验证总电流与灯效。

6 mil 检查无错误。器件包络最小间距 0.537 mm，最近为 C1 与 R1。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J2 的 1 脚接 VBUS，2 脚接 LED_K1。

J3 的 1 脚接 VBUS，2 脚接 LED_K2。

J4 的 1 脚接 VBUS，2 脚接 LED_K3。

USB-C 采用韩荣 TYPE-C-31-M-12，C165948。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## M　4通道低压调光

[原理图](../cases/M/out/sch.png) · [布线图](../cases/M/out/pcb.png) · [检查记录](../cases/M/out/finish-note.json)

USB-C 的两路 CC 分别通过 5.1 kΩ 下拉。各通道独立振荡。外接输出为低端开关，只适用自带限流的轻载指示灯，须验证总电流与灯效。

6 mil 检查无错误。器件包络最小间距 0.537 mm，最近为 C1 与 R1。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J2 的 1 脚接 VBUS，2 脚接 LED_K1。

J3 的 1 脚接 VBUS，2 脚接 LED_K2。

J4 的 1 脚接 VBUS，2 脚接 LED_K3。

J5 的 1 脚接 VBUS，2 脚接 LED_K4。

USB-C 采用韩荣 TYPE-C-31-M-12，C165948。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## P　TB6612 双路电机驱动模块

[原理图](../cases/P/out/sch.png) · [布线图](../cases/P/out/pcb.png) · [检查记录](../cases/P/out/finish-note.json)

尚未进行电机堵转、驱动温升和电源纹波测试。先复核供电去耦和大电流路径。

6 mil 检查无错误。器件包络最小间距 3.233 mm，最近为 C3 与 U1。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J1 的 1 脚接 VM，2 脚接 GND。

J2 的 1 脚接 VCC，2 脚接 GND。

J3 的 1 脚接 AIN1，2 脚接 AIN2。

J4 的 1 脚接 PWMA，2 脚接 STBY。

J5 的 1 脚接 AO1，2 脚接 AO2。

J6 的 1 脚接 BO1，2 脚接 BO2。

J7 的 1 脚接 BIN1，2 脚接 BIN2。

J8 的 1 脚接 PWMB，2 脚接 GND。

仅作小电流演示。首次用限流源，禁止按驱动芯片额定值推定走线、接口及两路总带载能力。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## R　双路电源与压降测量

[原理图](../cases/R/out/sch.png) · [布线图](../cases/R/out/pcb.png) · [检查记录](../cases/R/out/finish-note.json)

TP1 接 VBUS，TP2 接 LOAD。R3 标称 0.1 Ω，100 mA 对应 10 mV。仅用于轻载，未验证稳压器稳定性、采样精度及温升。

6 mil 检查无错误。器件包络最小间距 0.537 mm，最近为 C1 与 R1。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J2 的 1 脚接 LOAD，2 脚接 GND。

J3 的 1 脚接 V33，2 脚接 GND。

USB-C 采用韩荣 TYPE-C-31-M-12，C165948。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## Q　STM32 最小系统板（LQFP-48 + 8MHz + LDO）

[原理图](../cases/Q/out/sch.png) · [布线图](../cases/Q/out/pcb.png) · [检查记录](../cases/Q/out/finish-note.json)

复核晶振负载、电源去耦、复位和下载接口。尚未进行下载及起振测试。

6 mil 检查无错误。器件包络最小间距 0.3823 mm，最近为 C1 与 Y1。

J1 为直插端子，J2、J3 为 2.54 mm 直插排针。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## F　WB-F 双级脉宽平滑

[原理图](../cases/F/out/sch.png) · [布线图](../cases/F/out/pcb.png) · [检查记录](../cases/F/out/finish-note.json)

20 kHz PWM，负载不低于 1 MΩ

输入和输出共地。仅用于低压信号实验，禁止接市电。

建议测试：3.3 V 输入，50% 占空比时空载均值约 1.65 V

6 mil 检查无错误。器件包络最小间距 0.156 mm，最近为 J1 与 R1。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J1 的 1 脚接 IN，2 脚接 GND。

J2 的 1 脚接 OUT，2 脚接 GND。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## G　WB-G 交流耦合与隔直

[原理图](../cases/G/out/sch.png) · [布线图](../cases/G/out/pcb.png) · [检查记录](../cases/G/out/finish-note.json)

信号源需低内阻，禁止接直流供电负载

输入和输出共地。仅用于低压信号实验，禁止接市电。

建议测试：1 kHz、1 Vpp 正弦叠加 1 V 偏置，输出直流均值趋近 0 V

6 mil 检查无错误。器件包络最小间距 0.213 mm，最近为 C1 与 J1。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J1 的 1 脚接 IN，2 脚接 GND。

J2 的 1 脚接 OUT，2 脚接 GND。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## H　WB-H 语音频带无源滤波

[原理图](../cases/H/out/sch.png) · [布线图](../cases/H/out/pcb.png) · [检查记录](../cases/H/out/finish-note.json)

无源网络存在级间负载，需用高阻探头

输入和输出共地。仅用于低压信号实验，禁止接市电。

建议测试：比较 20 Hz、1 kHz、20 kHz，1 kHz 幅值应最高

6 mil 检查无错误。器件包络最小间距 0.213 mm，最近为 C1 与 J1。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J1 的 1 脚接 IN，2 脚接 GND。

J2 的 1 脚接 OUT，2 脚接 GND。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## I　WB-I 低压 ADC 分压前端

[原理图](../cases/I/out/sch.png) · [布线图](../cases/I/out/pcb.png) · [检查记录](../cases/I/out/finish-note.json)

仅限 0 至 5 V 输入，接高阻 ADC

输入和输出共地。仅用于低压信号实验，禁止接市电。

建议测试：输入 5 V，空载稳态输出约 3 V，不提供钳位保护

6 mil 检查无错误。器件包络最小间距 0.156 mm，最近为 J1 与 R1。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J1 的 1 脚接 IN，2 脚接 GND。

J2 的 1 脚接 OUT，2 脚接 GND。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## J　WB-J 双级高通实验

[原理图](../cases/J/out/sch.png) · [布线图](../cases/J/out/pcb.png) · [检查记录](../cases/J/out/finish-note.json)

信号电平不超过 3.3 Vpp，输出有负半周

输入和输出共地。仅用于低压信号实验，禁止接市电。

建议测试：对照 10 Hz 与 2 kHz 幅值并观察阶跃衰减

6 mil 检查无错误。器件包络最小间距 0.213 mm，最近为 C1 与 J1。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J1 的 1 脚接 IN，2 脚接 GND。

J2 的 1 脚接 OUT，2 脚接 GND。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## O　WB-O 双路音频无源混合

[原理图](../cases/O/out/sch.png) · [布线图](../cases/O/out/pcb.png) · [检查记录](../cases/O/out/finish-note.json)

混合两路低电平音频，两端均隔直。只接高阻输入，不直接驱动扬声器。

端子 1 为信号，端子 2 为公共地。每个通道均为非隔离电路。

建议测试：单路输入 1 kHz 正弦、另一路接低阻静音源，输出约为输入的 0.48 倍。

6 mil 检查无错误。器件包络最小间距 1.737 mm，最近为 C1 与 J1。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J1 的 1 脚接 LEFT，2 脚接 GND。

J2 的 1 脚接 RIGHT，2 脚接 GND。

J3 的 1 脚接 SUM，2 脚接 GND。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## S　WB-S 四位加权电阻数模转换

[原理图](../cases/S/out/sch.png) · [布线图](../cases/S/out/pcb.png) · [检查记录](../cases/S/out/finish-note.json)

各输入必须固定在 0 或 3.3 V，四个输入共地。用 0.1% 电阻，输出接高阻表。

端子 1 为信号，端子 2 为公共地。每个通道均为非隔离电路。

建议测试：仅 D3 为高电平时理想开路输出 1.76 V。全高时接近 3.3 V。

6 mil 检查无错误。器件包络最小间距 3.459 mm，最近为 J5 与 TP1。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J1 的 1 脚接 D3，2 脚接 GND。

J2 的 1 脚接 D2，2 脚接 GND。

J3 的 1 脚接 D1，2 脚接 GND。

J4 的 1 脚接 D0，2 脚接 GND。

J5 的 1 脚接 SUM，2 脚接 GND。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## U　WB-U 三色逻辑电平指示

[原理图](../cases/U/out/sch.png) · [布线图](../cases/U/out/pcb.png) · [检查记录](../cases/U/out/finish-note.json)

使用三个独立 0603 LED。建议输入 5 V，先核对被测端驱动电流和 LED 正向压降。

端子 1 为信号，端子 2 为公共地。每个通道均为非隔离电路。

建议测试：逐路施加 5 V，确认对应颜色点亮，其他通道熄灭。

6 mil 检查无错误。器件包络最小间距 3.331 mm，最近为 J1 与 R1。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J1 的 1 脚接 RED，2 脚接 GND。

J2 的 1 脚接 GREEN，2 脚接 GND。

J3 的 1 脚接 BLUE，2 脚接 GND。

J4 的 1 脚接 LED1，2 脚接 GND。

J5 的 1 脚接 LED2，2 脚接 GND。

J6 的 1 脚接 LED3，2 脚接 GND。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## V　WB-V 双通道差分采样滤波

[原理图](../cases/V/out/sch.png) · [布线图](../cases/V/out/pcb.png) · [检查记录](../cases/V/out/finish-note.json)

两路独立且共地，使用 0.1% 匹配电阻和配对电容。仅用于低压差分前端评估。

端子 1 为信号，端子 2 为公共地。每个通道均为非隔离电路。

建议测试：两端同步输入，测量两路输出幅值和相位。标称极点约 1.59 kHz。

6 mil 检查无错误。器件包络最小间距 3.603 mm，最近为 J1 与 TP2。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J1 的 1 脚接 POS，2 脚接 GND。

J2 的 1 脚接 NEG，2 脚接 GND。

J3 的 1 脚接 OUT1，2 脚接 GND。

J4 的 1 脚接 OUT2，2 脚接 GND。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## W　WB-W 双路串口交叉适配

[原理图](../cases/W/out/sch.png) · [布线图](../cases/W/out/pcb.png) · [检查记录](../cases/W/out/finish-note.json)

同电平 3.3 V TTL 接口，两个发送端分别送至对端接收端。板上没有 RS232 电平转换。

端子 1 为信号，端子 2 为公共地。每个通道均为非隔离电路。

建议测试：发送 9600 波特率的 0x55，逐路测量端口波形。

6 mil 检查无错误。器件包络最小间距 3.603 mm，最近为 J1 与 TP2。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J1 的 1 脚接 TXA，2 脚接 GND。

J2 的 1 脚接 TXB，2 脚接 GND。

J3 的 1 脚接 RXB，2 脚接 GND。

J4 的 1 脚接 RXA，2 脚接 GND。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## X　WB-X 电阻编码按键采样

[原理图](../cases/X/out/sch.png) · [布线图](../cases/X/out/pcb.png) · [检查记录](../cases/X/out/finish-note.json)

各输入连接常开触点至地，公共端接启用外部 10 kΩ 上拉的 3.3 V ADC。只支持单键。

端子 1 为信号，端子 2 为公共地。每个通道均为非隔离电路。

建议测试：依次按下 K1、K2、K3，理想稳态电压约 0.30、1.06、2.20 V。

6 mil 检查无错误。器件包络最小间距 3.459 mm，最近为 J4 与 TP1。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J1 的 1 脚接 K1，2 脚接 GND。

J2 的 1 脚接 K2，2 脚接 GND。

J3 的 1 脚接 K3，2 脚接 GND。

J4 的 1 脚接 SUM，2 脚接 GND。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## Y　WB-Y 双通道开漏接口

[原理图](../cases/Y/out/sch.png) · [布线图](../cases/Y/out/pcb.png) · [检查记录](../cases/Y/out/finish-note.json)

外部 5 V 逻辑驱动栅极。漏极由接收设备以 10 kΩ 上拉至 3.3 V。禁止接感性负载。

端子 1 为信号，端子 2 为公共地。每个通道均为非隔离电路。

建议测试：输入为低或高时，输出分别应接近 3.3 V 或 0 V。

6 mil 检查无错误。器件包络最小间距 0.791 mm，最近为 J1 与 R1。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J1 的 1 脚接 IN1，2 脚接 GND。

J2 的 1 脚接 IN2，2 脚接 GND。

J3 的 1 脚接 OUT1，2 脚接 GND。

J4 的 1 脚接 OUT2，2 脚接 GND。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## Z　WB-Z 电流环采样转电压

[原理图](../cases/Z/out/sch.png) · [布线图](../cases/Z/out/pcb.png) · [检查记录](../cases/Z/out/finish-note.json)

仅用于共地低端 4 至 20 mA 信号源，两路不隔离。禁止把电压源直接接到采样输入。

端子 1 为信号，端子 2 为公共地。每个通道均为非隔离电路。

建议测试：分别输入 4 mA、12 mA 和 20 mA，测量约 0.4、1.2 和 2 V。

6 mil 检查无错误。器件包络最小间距 3.116 mm，最近为 J1 与 R2。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J1 的 1 脚接 LOOP1，2 脚接 GND。

J2 的 1 脚接 LOOP2，2 脚接 GND。

J3 的 1 脚接 OUT1，2 脚接 GND。

J4 的 1 脚接 OUT2，2 脚接 GND。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## T　WB-T 热敏电阻与参考电压比较

[原理图](../cases/T/out/sch.png) · [布线图](../cases/T/out/pcb.png) · [检查记录](../cases/T/out/finish-note.json)

J1 接 3.3 V，J2 为同网电源监测端，禁止重复供电。J3 接外部 10 kΩ NTC 至地，J4 为固定参考。使用高阻差分表读取 J3 与 J4 的电压差。

端子 1 为信号，端子 2 为公共地。每个通道均为非隔离电路。

建议测试：用 10 kΩ 代替 NTC 时两路均约 1.65 V。换成 5 kΩ 时 J3 约 1.10 V，J4 仍约 1.65 V。

6 mil 检查无错误。器件包络最小间距 3.603 mm，最近为 J1 与 TP2。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J1 的 1 脚接 VREF，2 脚接 GND。

J2 的 1 脚接 VREF，2 脚接 GND。

J3 的 1 脚接 OUT1，2 脚接 GND。

J4 的 1 脚接 OUT2，2 脚接 GND。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## AA　WB-AA 双输入或非门

[原理图](../cases/AA/out/sch.png) · [布线图](../cases/AA/out/pcb.png) · [检查记录](../cases/AA/out/finish-note.json)

两只 MOS 并联下拉。

端子 1 为信号或正电源，端子 2 为公共地。输入为 0 或 5 V，输出接高阻仪表。禁止接外部负载。

建议测试：仅当两个输入都为 0 V 时，输出接近 5 V。

6 mil 检查无错误。器件包络最小间距 0.791 mm，最近为 J2 与 R2。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J1 的 1 脚接 V5，2 脚接 GND。

J2 的 1 脚接 IN1，2 脚接 GND。

J3 的 1 脚接 IN2，2 脚接 GND。

J4 的 1 脚接 OUT，2 脚接 GND。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## AB　WB-AB 双输入与非门

[原理图](../cases/AB/out/sch.png) · [布线图](../cases/AB/out/pcb.png) · [检查记录](../cases/AB/out/finish-note.json)

串联下拉。中点允许浮动，不作独立输出。

端子 1 为信号或正电源，端子 2 为公共地。输入为 0 或 5 V，输出接高阻仪表。禁止接外部负载。

建议测试：仅当两个输入都为 5 V 时，输出接近 0 V。

6 mil 检查无错误。器件包络最小间距 0.791 mm，最近为 J2 与 R2。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J1 的 1 脚接 V5，2 脚接 GND。

J2 的 1 脚接 IN1，2 脚接 GND。

J3 的 1 脚接 IN2，2 脚接 GND。

J4 的 1 脚接 OUT，2 脚接 GND。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## AC　WB-AC 微电流输入指示灯

[原理图](../cases/AC/out/sch.png) · [布线图](../cases/AC/out/pcb.png) · [检查记录](../cases/AC/out/finish-note.json)

LED 支路由独立 5 V 供电，OUT 仅供观察漏极，关断时电位不确定。

端子 1 为信号或正电源，端子 2 为公共地。输入为 0 或 5 V，输出接高阻仪表。禁止接外部负载。

建议测试：输入 5 V 时红灯点亮，电流约 3 mA。输入接地时熄灭。

6 mil 检查无错误。器件包络最小间距 0.791 mm，最近为 J2 与 R2。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J1 的 1 脚接 V5，2 脚接 GND。

J2 的 1 脚接 IN1，2 脚接 GND。

J4 的 1 脚接 OUT，2 脚接 GND。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## AD　WB-AD 慢沿延时反相

[原理图](../cases/AD/out/sch.png) · [布线图](../cases/AD/out/pcb.png) · [检查记录](../cases/AD/out/finish-note.json)

输入有约 91 ms 的时间常数。实际翻转时间取决于门限，不用于精确定时。

端子 1 为信号或正电源，端子 2 为公共地。输入为 0 或 5 V，输出接高阻仪表。禁止接外部负载。

建议测试：用 1 Hz、0 至 5 V 方波，在示波器上对比输入与漏极翻转时刻。

6 mil 检查无错误。器件包络最小间距 0.791 mm，最近为 J2 与 R2。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J1 的 1 脚接 V5，2 脚接 GND。

J2 的 1 脚接 IN1，2 脚接 GND。

J4 的 1 脚接 OUT，2 脚接 GND。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。

## AE　WB-AE 五伏逻辑转三伏三反相

[原理图](../cases/AE/out/sch.png) · [布线图](../cases/AE/out/pcb.png) · [检查记录](../cases/AE/out/finish-note.json)

供电端接 3.3 V，输入按 5 V 逻辑驱动，输出极性反转。

端子 1 为信号或正电源，端子 2 为公共地。输入为 0 或 5 V，输出接高阻仪表。禁止接外部负载。

建议测试：输入 0 V 时输出接近 3.3 V，输入 5 V 时输出接近 0 V。

6 mil 检查无错误。器件包络最小间距 0.791 mm，最近为 J2 与 R2。

两针座采用 JST B2B-PH-SM4-TB(LF)(SN)，立创 C160352。配 PHR-2 线端，不能沿用 XH 插头。MP1、MP2 必须焊接固定，保持电气悬空。

J1 的 1 脚接 V33，2 脚接 GND。

J2 的 1 脚接 IN1，2 脚接 GND。

J4 的 1 脚接 OUT，2 脚接 GND。

尚未实物验证，先试装并断电检查，确认极性后再限流上电。
