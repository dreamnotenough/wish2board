# 40 份 STM32 工程

[演示](demo/README.md) · [新板装配与走线](fab/stm40.csv) · [槽孔复核](fab/stm40-slots.csv) · [未接引脚](fab/stm40-nc.csv) · [按位号查三维模型](fab/assembly40.csv)

完整解压后用嘉立创 EDA 专业版打开对应 out 目录下的 .eprj3。保留相邻的 sch 与 pcb。尚未实板验证，先核对接线、模块版本和供电。

## 集成测控 · 12 份

| 板号 | 应用 | 主控 | 层数 | 器件 | 资料 |
|---|---|---|---:|---:|---|
| [L12](../integrated/L12/) | 智能花盆控制器 | STM32F103CBT6 | 6 | 58 | [原理图](../integrated/L12/review/schematic.png) · [PCB](../integrated/L12/review/pcb.jpg) · [三维](../integrated/L12/review/front.jpg) · [接线](../integrated/L12/README.md) · [固件](../integrated/firmware/L12.hex) |
| [L2](../integrated/L2/) | 比率式电阻表 | STM32F103C8T6 | 4 | 50 | [原理图](../integrated/L2/review/schematic.png) · [PCB](../integrated/L2/review/pcb.jpg) · [三维](../integrated/L2/review/front.jpg) · [接线](../integrated/L2/README.md) · [固件](../integrated/firmware/L2.hex) |
| [L6](../integrated/L6/) | 恒照度台灯控制器 | STM32F103CBT6 | 4 | 47 | [原理图](../integrated/L6/review/schematic.png) · [PCB](../integrated/L6/review/pcb.jpg) · [三维](../integrated/L6/review/front.jpg) · [接线](../integrated/L6/README.md) · [固件](../integrated/firmware/L6.hex) |
| [L1](../integrated/L1/) | 水位监测仪 | STM32F103CBT6 | 6 | 48 | [原理图](../integrated/L1/review/schematic.png) · [PCB](../integrated/L1/review/pcb.jpg) · [三维](../integrated/L1/review/front.jpg) · [接线](../integrated/L1/README.md) · [固件](../integrated/firmware/L1.hex) |
| [L3](../integrated/L3/) | 精密数字温度计 | STM32F103CBT6 | 2 | 40 | [原理图](../integrated/L3/review/schematic.png) · [PCB](../integrated/L3/review/pcb.jpg) · [三维](../integrated/L3/review/front.jpg) · [接线](../integrated/L3/README.md) · [固件](../integrated/firmware/L3.hex) |
| [L4](../integrated/L4/) | 湿度联锁控制器 | STM32F103C8T6 | 2 | 56 | [原理图](../integrated/L4/review/schematic.png) · [PCB](../integrated/L4/review/pcb.jpg) · [三维](../integrated/L4/review/front.jpg) · [接线](../integrated/L4/README.md) · [固件](../integrated/firmware/L4.hex) |
| [L5](../integrated/L5/) | 串口数字电压表 | STM32F103C8T6 | 2 | 46 | [原理图](../integrated/L5/review/schematic.png) · [PCB](../integrated/L5/review/pcb.jpg) · [三维](../integrated/L5/review/front.jpg) · [接线](../integrated/L5/README.md) · [固件](../integrated/firmware/L5.hex) |
| [L7](../integrated/L7/) | 称重计数仪 | STM32F103CBT6 | 2 | 56 | [原理图](../integrated/L7/review/schematic.png) · [PCB](../integrated/L7/review/pcb.jpg) · [三维](../integrated/L7/review/front.jpg) · [接线](../integrated/L7/README.md) · [固件](../integrated/firmware/L7.hex) |
| [L8](../integrated/L8/) | 数字照度计 | STM32F103C8T6 | 4 | 52 | [原理图](../integrated/L8/review/schematic.png) · [PCB](../integrated/L8/review/pcb.jpg) · [三维](../integrated/L8/review/front.jpg) · [接线](../integrated/L8/README.md) · [固件](../integrated/firmware/L8.hex) |
| [L9](../integrated/L9/) | 热电偶测温仪 | STM32F103CBT6 | 4 | 50 | [原理图](../integrated/L9/review/schematic.png) · [PCB](../integrated/L9/review/pcb.jpg) · [三维](../integrated/L9/review/front.jpg) · [接线](../integrated/L9/README.md) · [固件](../integrated/firmware/L9.hex) |
| [L10](../integrated/L10/) | 矩阵密码锁 | STM32F103CBT6 | 2 | 50 | [原理图](../integrated/L10/review/schematic.png) · [PCB](../integrated/L10/review/pcb.jpg) · [三维](../integrated/L10/review/front.jpg) · [接线](../integrated/L10/README.md) · [固件](../integrated/firmware/L10.hex) |
| [L11](../integrated/L11/) | 超声测距仪 | STM32F103C8T6 | 2 | 46 | [原理图](../integrated/L11/review/schematic.png) · [PCB](../integrated/L11/review/pcb.jpg) · [三维](../integrated/L11/review/front.jpg) · [接线](../integrated/L11/README.md) · [固件](../integrated/firmware/L11.hex) |

## 测量与通信 · 18 份

| 板号 | 应用 | 主控 | 层数 | 器件 | 资料 |
|---|---|---|---:|---:|---|
| [S01](../series/S01/) | 温差越限报警器 | STM32F103CBT6 | 2 | 44 | [原理图](../series/S01/review/schematic.png) · [PCB](../series/S01/review/pcb.jpg) · [三维](../series/S01/review/front.jpg) · [接线](../series/S01/README.md) · [固件](../series/firmware/S01.hex) |
| [S02](../series/S02/) | 四路直流电压统计仪 | STM32F103C6T6A | 2 | 36 | [原理图](../series/S02/review/schematic.png) · [PCB](../series/S02/review/pcb.jpg) · [三维](../series/S02/review/front.jpg) · [接线](../series/S02/README.md) · [固件](../series/firmware/S02.hex) |
| [S03](../series/S03/) | 双口串行回环测试仪 | STM32F103CBT6 | 2 | 32 | [原理图](../series/S03/review/schematic.png) · [PCB](../series/S03/review/pcb.jpg) · [三维](../series/S03/review/front.jpg) · [接线](../series/S03/README.md) · [固件](../series/firmware/S03.hex) |
| [S04](../series/S04/) | 低压电量积分仪 | STM32F103CBT6 | 4 | 29 | [原理图](../series/S04/review/schematic.png) · [PCB](../series/S04/review/pcb.jpg) · [三维](../series/S04/review/front.jpg) · [接线](../series/S04/README.md) · [固件](../series/firmware/S04.hex) |
| [S05](../series/S05/) | 模拟量报警面板 | STM32F103C6T6A | 4 | 51 | [原理图](../series/S05/review/schematic.png) · [PCB](../series/S05/review/pcb.jpg) · [三维](../series/S05/review/front.jpg) · [接线](../series/S05/README.md) · [固件](../series/firmware/S05.hex) |
| [S06](../series/S06/) | 双口温度巡检仪 | STM32F103CBT6 | 4 | 36 | [原理图](../series/S06/review/schematic.png) · [PCB](../series/S06/review/pcb.jpg) · [三维](../series/S06/review/front.jpg) · [接线](../series/S06/README.md) · [固件](../series/firmware/S06.hex) |
| [S07](../series/S07/) | 双路阶梯扫描源 | STM32F103CBT6 | 6 | 35 | [原理图](../series/S07/review/schematic.png) · [PCB](../series/S07/review/pcb.jpg) · [三维](../series/S07/review/front.jpg) · [接线](../series/S07/README.md) · [固件](../series/firmware/S07.hex) |
| [S08](../series/S08/) | 功率峰值记录仪 | STM32F103C6T6A | 6 | 29 | [原理图](../series/S08/review/schematic.png) · [PCB](../series/S08/review/pcb.jpg) · [三维](../series/S08/review/front.jpg) · [接线](../series/S08/README.md) · [固件](../series/firmware/S08.hex) |
| [S09](../series/S09/) | 按键选档电压源 | STM32F103CBT6 | 6 | 45 | [原理图](../series/S09/review/schematic.png) · [PCB](../series/S09/review/pcb.jpg) · [三维](../series/S09/review/front.jpg) · [接线](../series/S09/README.md) · [固件](../series/firmware/S09.hex) |
| [S10](../series/S10/) | 四路消抖事件计数器 | STM32F101C8T6 | 2 | 40 | [原理图](../series/S10/review/schematic.png) · [PCB](../series/S10/review/pcb.jpg) · [三维](../series/S10/review/front.jpg) · [接线](../series/S10/README.md) · [固件](../series/firmware/S10.hex) |
| [S11](../series/S11/) | 分压式电阻测量仪 | STM32F103C6T6A | 2 | 38 | [原理图](../series/S11/review/schematic.png) · [PCB](../series/S11/review/pcb.jpg) · [三维](../series/S11/review/front.jpg) · [接线](../series/S11/README.md) · [固件](../series/firmware/S11.hex) |
| [S12](../series/S12/) | 串行报文统计仪 | STM32F103C8T6 | 2 | 32 | [原理图](../series/S12/review/schematic.png) · [PCB](../series/S12/review/pcb.jpg) · [三维](../series/S12/review/front.jpg) · [接线](../series/S12/README.md) · [固件](../series/firmware/S12.hex) |
| [S13](../series/S13/) | 低压导线压降测试仪 | STM32F103C8T6 | 4 | 40 | [原理图](../series/S13/review/schematic.png) · [PCB](../series/S13/review/pcb.jpg) · [三维](../series/S13/review/front.jpg) · [接线](../series/S13/README.md) · [固件](../series/firmware/S13.hex) |
| [S14](../series/S14/) | 四路触点状态监测仪 | STM32F103C6T6A | 4 | 40 | [原理图](../series/S14/review/schematic.png) · [PCB](../series/S14/review/pcb.jpg) · [三维](../series/S14/review/front.jpg) · [接线](../series/S14/README.md) · [固件](../series/firmware/S14.hex) |
| [S15](../series/S15/) | 双口定时温度广播器 | STM32F103C8T6 | 4 | 36 | [原理图](../series/S15/review/schematic.png) · [PCB](../series/S15/review/pcb.jpg) · [三维](../series/S15/review/front.jpg) · [接线](../series/S15/README.md) · [固件](../series/firmware/S15.hex) |
| [S16](../series/S16/) | 八路信号极差分析仪 | STM32F101CBT6 | 6 | 47 | [原理图](../series/S16/review/schematic.png) · [PCB](../series/S16/review/pcb.jpg) · [三维](../series/S16/review/front.jpg) · [接线](../series/S16/README.md) · [固件](../series/firmware/S16.hex) |
| [S17](../series/S17/) | 双向电流越限监视仪 | STM32F103C6T6A | 6 | 29 | [原理图](../series/S17/review/schematic.png) · [PCB](../series/S17/review/pcb.jpg) · [三维](../series/S17/review/front.jpg) · [接线](../series/S17/README.md) · [固件](../series/firmware/S17.hex) |
| [S18](../series/S18/) | 串口可编程电压源 | STM32F103C8T6 | 6 | 30 | [原理图](../series/S18/review/schematic.png) · [PCB](../series/S18/review/pcb.jpg) · [三维](../series/S18/review/front.jpg) · [接线](../series/S18/README.md) · [固件](../series/firmware/S18.hex) |

## 主控基础平台 · 10 份

| 板号 | 应用 | 主控 | 层数 | 器件 | 资料 |
|---|---|---|---:|---:|---|
| [AF](../advanced/AF/) | STM32 环境采集与显示终端 | STM32F103C8T6 | 2 | 22 | [原理图](../advanced/AF/out/sch.png) · [PCB](../advanced/AF/out/pcb.png) · [三维](../docs/3d/AF.jpg) · [接线](../advanced/AF/README.md) · [固件](../advanced/AF/firmware/main.c) |
| [B21](../advanced/B21/) | 双点温差与四路状态面板 | STM32F103C8T6 | 2 | 45 | [原理图](../advanced/B21/out/sch.png) · [PCB](../advanced/B21/out/pcb.png) · [三维](../docs/3d/B21.jpg) · [接线](../advanced/B21/README.md) · [固件](../advanced/B21/firmware/main.c) |
| [B22](../advanced/B22/) | 四路采集与可编程参考输出 | STM32F103C8T6 | 2 | 41 | [原理图](../advanced/B22/out/sch.png) · [PCB](../advanced/B22/out/pcb.png) · [三维](../docs/3d/B22.jpg) · [接线](../advanced/B22/README.md) · [固件](../advanced/B22/firmware/main.c) |
| [B23](../advanced/B23/) | 双串口温度遥测终端 | STM32F103C8T6 | 2 | 37 | [原理图](../advanced/B23/out/sch.png) · [PCB](../advanced/B23/out/pcb.png) · [三维](../docs/3d/B23.jpg) · [接线](../advanced/B23/README.md) · [固件](../advanced/B23/firmware/main.c) |
| [B41](../advanced/B41/) | 低压功耗与温漂记录仪 | STM32F103C8T6 | 4 | 45 | [原理图](../advanced/B41/out/sch.png) · [PCB](../advanced/B41/out/pcb.png) · [三维](../docs/3d/B41.jpg) · [接线](../advanced/B41/README.md) · [固件](../advanced/B41/firmware/main.c) |
| [B42](../advanced/B42/) | CAN 采样与远程数字接口 | STM32F103C8T6 | 4 | 55 | [原理图](../advanced/B42/out/sch.png) · [PCB](../advanced/B42/out/pcb.png) · [三维](../docs/3d/B42.jpg) · [接线](../advanced/B42/README.md) · [固件](../advanced/B42/firmware/main.c) |
| [B43](../advanced/B43/) | 双路串行与 CAN 协议网关 | STM32F103C8T6 | 4 | 41 | [原理图](../advanced/B43/out/sch.png) · [PCB](../advanced/B43/out/pcb.png) · [三维](../docs/3d/B43.jpg) · [接线](../advanced/B43/README.md) · [固件](../advanced/B43/firmware/main.c) |
| [B61](../advanced/B61/) | 八路测量与双路电压激励 | STM32F103C8T6 | 6 | 57 | [原理图](../advanced/B61/out/sch.png) · [PCB](../advanced/B61/out/pcb.png) · [三维](../docs/3d/B61.jpg) · [接线](../advanced/B61/README.md) · [固件](../advanced/B61/firmware/main.c) |
| [B62](../advanced/B62/) | CAN 远端功率与温度监测 | STM32F103C8T6 | 6 | 49 | [原理图](../advanced/B62/out/sch.png) · [PCB](../advanced/B62/out/pcb.png) · [三维](../docs/3d/B62.jpg) · [接线](../advanced/B62/README.md) · [固件](../advanced/B62/firmware/main.c) |
| [B63](../advanced/B63/) | 串口控制混合信号实验台 | STM32F103C8T6 | 6 | 63 | [原理图](../advanced/B63/out/sch.png) · [PCB](../advanced/B63/out/pcb.png) · [三维](../docs/3d/B63.jpg) · [接线](../advanced/B63/README.md) · [固件](../advanced/B63/firmware/main.c) |

## 归档 · 外接显示版本

| 板号 | 应用 | 主控 | 层数 | 器件 | 资料 |
|---|---|---|---:|---:|---|
| [L1 旧版](../labs/L1/) | 水位监测仪 | STM32F103CBT6 | 6 | 49 | [原理图](../labs/L1/review/schematic.png) · [PCB](../labs/L1/pcb.png) · [三维](../labs/L1/review/front.jpg) · [接线](../labs/L1/README.md) · [固件](../labs/firmware/L1.hex) |
| [L2 旧版](../labs/L2/) | 比率式电阻表 | STM32F103C8T6 | 4 | 45 | [原理图](../labs/L2/review/schematic.png) · [PCB](../labs/L2/pcb.png) · [三维](../labs/L2/review/front.jpg) · [接线](../labs/L2/README.md) · [固件](../labs/firmware/L2.hex) |
| [L3 旧版](../labs/L3/) | 精密数字温度计 | STM32F103CBT6 | 2 | 37 | [原理图](../labs/L3/review/schematic.png) · [PCB](../labs/L3/pcb.png) · [三维](../labs/L3/review/front.jpg) · [接线](../labs/L3/README.md) · [固件](../labs/firmware/L3.hex) |
| [L4 旧版](../labs/L4/) | 湿度联锁控制器 | STM32F103C8T6 | 2 | 45 | [原理图](../labs/L4/review/schematic.png) · [PCB](../labs/L4/pcb.png) · [三维](../labs/L4/review/front.jpg) · [接线](../labs/L4/README.md) · [固件](../labs/firmware/L4.hex) |
| [L5 旧版](../labs/L5/) | 串口数字电压表 | STM32F103C8T6 | 2 | 37 | [原理图](../labs/L5/review/schematic.png) · [PCB](../labs/L5/pcb.png) · [三维](../labs/L5/review/front.jpg) · [接线](../labs/L5/README.md) · [固件](../labs/firmware/L5.hex) |
| [L6 旧版](../labs/L6/) | 恒照度台灯控制器 | STM32F103CBT6 | 4 | 41 | [原理图](../labs/L6/review/schematic.png) · [PCB](../labs/L6/pcb.png) · [三维](../labs/L6/review/front.jpg) · [接线](../labs/L6/README.md) · [固件](../labs/firmware/L6.hex) |
| [L7 旧版](../labs/L7/) | 称重计数仪 | STM32F103CBT6 | 2 | 45 | [原理图](../labs/L7/review/schematic.png) · [PCB](../labs/L7/pcb.png) · [三维](../labs/L7/review/front.jpg) · [接线](../labs/L7/README.md) · [固件](../labs/firmware/L7.hex) |
| [L8 旧版](../labs/L8/) | 数字照度计 | STM32F103C8T6 | 4 | 45 | [原理图](../labs/L8/review/schematic.png) · [PCB](../labs/L8/pcb.png) · [三维](../labs/L8/review/front.jpg) · [接线](../labs/L8/README.md) · [固件](../labs/firmware/L8.hex) |
| [L9 旧版](../labs/L9/) | 热电偶测温仪 | STM32F103CBT6 | 4 | 45 | [原理图](../labs/L9/review/schematic.png) · [PCB](../labs/L9/pcb.png) · [三维](../labs/L9/review/front.jpg) · [接线](../labs/L9/README.md) · [固件](../labs/firmware/L9.hex) |
| [L10 旧版](../labs/L10/) | 矩阵密码锁 | STM32F103CBT6 | 2 | 45 | [原理图](../labs/L10/review/schematic.png) · [PCB](../labs/L10/pcb.png) · [三维](../labs/L10/review/front.jpg) · [接线](../labs/L10/README.md) · [固件](../labs/firmware/L10.hex) |
| [L11 旧版](../labs/L11/) | 超声测距仪 | STM32F103C8T6 | 2 | 37 | [原理图](../labs/L11/review/schematic.png) · [PCB](../labs/L11/pcb.png) · [三维](../labs/L11/review/front.jpg) · [接线](../labs/L11/README.md) · [固件](../labs/firmware/L11.hex) |
| [L12 旧版](../labs/L12/) | 智能花盆控制器 | STM32F103CBT6 | 6 | 49 | [原理图](../labs/L12/review/schematic.png) · [PCB](../labs/L12/pcb.png) · [三维](../labs/L12/review/front.jpg) · [接线](../labs/L12/README.md) · [固件](../labs/firmware/L12.hex) |

## 归档 · 基础电路与比赛生成案例

| 板号 | 应用 | 主控 | 层数 | 器件 | 资料 |
|---|---|---|---:|---:|---|
| [A](../cases/A/) | 锂电呼吸灯-布局A | — | 2 | 20 | [原理图](../cases/A/out/sch.png) · [PCB](../cases/A/out/pcb.png) · [三维](../docs/3d/A.jpg) |
| [AA](../cases/AA/) | 双输入或非门 | — | 2 | 12 | [原理图](../cases/AA/out/sch.png) · [PCB](../cases/AA/out/pcb.png) · [三维](../docs/3d/AA.jpg) |
| [AB](../cases/AB/) | 双输入与非门 | — | 2 | 12 | [原理图](../cases/AB/out/sch.png) · [PCB](../cases/AB/out/pcb.png) · [三维](../docs/3d/AB.jpg) |
| [AC](../cases/AC/) | 微电流输入指示灯 | — | 2 | 9 | [原理图](../cases/AC/out/sch.png) · [PCB](../cases/AC/out/pcb.png) · [三维](../docs/3d/AC.jpg) |
| [AD](../cases/AD/) | 慢沿延时反相 | — | 2 | 9 | [原理图](../cases/AD/out/sch.png) · [PCB](../cases/AD/out/pcb.png) · [三维](../docs/3d/AD.jpg) |
| [AE](../cases/AE/) | 五伏逻辑转三伏三反相 | — | 2 | 8 | [原理图](../cases/AE/out/sch.png) · [PCB](../cases/AE/out/pcb.png) · [三维](../docs/3d/AE.jpg) |
| [B](../cases/B/) | 呼吸灯改版 | — | 2 | 21 | [原理图](../cases/B/out/sch.png) · [PCB](../cases/B/out/pcb.png) · [三维](../docs/3d/B.jpg) |
| [D](../cases/D/) | 锂电呼吸灯-4层 | — | 4 | 20 | [原理图](../cases/D/out/sch.png) · [PCB](../cases/D/out/pcb.png) · [三维](../docs/3d/D.jpg) |
| [E](../cases/E/) | 锂电呼吸灯-6层 | — | 6 | 20 | [原理图](../cases/E/out/sch.png) · [PCB](../cases/E/out/pcb.png) · [三维](../docs/3d/E.jpg) |
| [F](../cases/F/) | 双级脉宽平滑 | — | 2 | 8 | [原理图](../cases/F/out/sch.png) · [PCB](../cases/F/out/pcb.png) · [三维](../docs/3d/F.jpg) |
| [G](../cases/G/) | 交流耦合与隔直 | — | 2 | 8 | [原理图](../cases/G/out/sch.png) · [PCB](../cases/G/out/pcb.png) · [三维](../docs/3d/G.jpg) |
| [H](../cases/H/) | 语音频带无源滤波 | — | 2 | 8 | [原理图](../cases/H/out/sch.png) · [PCB](../cases/H/out/pcb.png) · [三维](../docs/3d/H.jpg) |
| [I](../cases/I/) | 低压 ADC 分压前端 | — | 2 | 8 | [原理图](../cases/I/out/sch.png) · [PCB](../cases/I/out/pcb.png) · [三维](../docs/3d/I.jpg) |
| [J](../cases/J/) | 双级高通实验 | — | 2 | 8 | [原理图](../cases/J/out/sch.png) · [PCB](../cases/J/out/pcb.png) · [三维](../docs/3d/J.jpg) |
| [K](../cases/K/) | 锂电呼吸灯-16P-v2 | — | 2 | 20 | [原理图](../cases/K/out/sch.png) · [PCB](../cases/K/out/pcb.png) · [三维](../docs/3d/K.jpg) |
| [L](../cases/L/) | 3通道低压调光 | — | 2 | 43 | [原理图](../cases/L/out/sch.png) · [PCB](../cases/L/out/pcb.png) · [三维](../docs/3d/L.jpg) |
| [M](../cases/M/) | 4通道低压调光 | — | 2 | 56 | [原理图](../cases/M/out/sch.png) · [PCB](../cases/M/out/pcb.png) · [三维](../docs/3d/M.jpg) |
| [N](../cases/N/) | 锂电呼吸灯-16P-N | — | 2 | 20 | [原理图](../cases/N/out/sch.png) · [PCB](../cases/N/out/pcb.png) · [三维](../docs/3d/N.jpg) |
| [O](../cases/O/) | 双路音频无源混合 | — | 2 | 11 | [原理图](../cases/O/out/sch.png) · [PCB](../cases/O/out/pcb.png) · [三维](../docs/3d/O.jpg) |
| [P](../cases/P/) | TB6612 双路电机驱动模块 | — | 2 | 13 | [原理图](../cases/P/out/sch.png) · [PCB](../cases/P/out/pcb.png) · [三维](../docs/3d/P.jpg) |
| [Q](../cases/Q/) | STM32 最小系统板（LQFP-48 + 8MHz + LDO） | STM32F103C8T6 | 2 | 18 | [原理图](../cases/Q/out/sch.png) · [PCB](../cases/Q/out/pcb.png) · [三维](../docs/3d/Q.jpg) |
| [R](../cases/R/) | 双路电源与压降测量 | — | 2 | 14 | [原理图](../cases/R/out/sch.png) · [PCB](../cases/R/out/pcb.png) · [三维](../docs/3d/R.jpg) |
| [S](../cases/S/) | 四位加权电阻数模转换 | — | 2 | 14 | [原理图](../cases/S/out/sch.png) · [PCB](../cases/S/out/pcb.png) · [三维](../docs/3d/S.jpg) · [接线](../cases/S/README.md) |
| [T](../cases/T/) | 热敏电阻与参考电压比较 | — | 2 | 11 | [原理图](../cases/T/out/sch.png) · [PCB](../cases/T/out/pcb.png) · [三维](../docs/3d/T.jpg) |
| [U](../cases/U/) | 三色逻辑电平指示 | — | 2 | 15 | [原理图](../cases/U/out/sch.png) · [PCB](../cases/U/out/pcb.png) · [三维](../docs/3d/U.jpg) |
| [V](../cases/V/) | 双通道差分采样滤波 | — | 2 | 12 | [原理图](../cases/V/out/sch.png) · [PCB](../cases/V/out/pcb.png) · [三维](../docs/3d/V.jpg) |
| [W](../cases/W/) | 双路串口交叉适配 | — | 2 | 10 | [原理图](../cases/W/out/sch.png) · [PCB](../cases/W/out/pcb.png) · [三维](../docs/3d/W.jpg) |
| [X](../cases/X/) | 电阻编码按键采样 | — | 2 | 12 | [原理图](../cases/X/out/sch.png) · [PCB](../cases/X/out/pcb.png) · [三维](../docs/3d/X.jpg) |
| [Y](../cases/Y/) | 双通道开漏接口 | — | 2 | 12 | [原理图](../cases/Y/out/sch.png) · [PCB](../cases/Y/out/pcb.png) · [三维](../docs/3d/Y.jpg) |
| [Z](../cases/Z/) | 电流环采样转电压 | — | 2 | 12 | [原理图](../cases/Z/out/sch.png) · [PCB](../cases/Z/out/pcb.png) · [三维](../docs/3d/Z.jpg) |
