# 40 份推荐工程和 12 份归档

[演示与复测](live.md) · [检查记录](fab/boards.csv) · [使用手册](WishBoard.docx)

克隆仓库后打开根目录的 `index.html`，可搜索板号，按层数筛选，或直接打开工程。单独下载工程入口会丢失关联数据，请保留完整目录。板卡均未经实物验证。

## 课程测控

五种基板派生出十二个应用。板图按坐标绘制，传感器和执行器按接线说明外接。固件未经上板测试。

| 板号 | 功能 | 主控 | 层数 | 查看 |
|---|---|---|---:|---|
| [L12](../labs/L12/) | 智能花盆控制器 | STM32F103CBT6 | 6 | [接线图](../labs/L12/sch.png) · [板图](../labs/L12/pcb.png) · [固件](../labs/firmware/L12.hex) |
| [L7](../labs/L7/) | 称重计数仪 | STM32F103CBT6 | 2 | [接线图](../labs/L7/sch.png) · [板图](../labs/L7/pcb.png) · [固件](../labs/firmware/L7.hex) |
| [L1](../labs/L1/) | 水位监测仪 | STM32F103CBT6 | 6 | [接线图](../labs/L1/sch.png) · [板图](../labs/L1/pcb.png) · [固件](../labs/firmware/L1.hex) |
| [L2](../labs/L2/) | 比率式电阻表 | STM32F103C8T6 | 4 | [接线图](../labs/L2/sch.png) · [板图](../labs/L2/pcb.png) · [固件](../labs/firmware/L2.hex) |
| [L3](../labs/L3/) | 精密数字温度计 | STM32F103CBT6 | 2 | [接线图](../labs/L3/sch.png) · [板图](../labs/L3/pcb.png) · [固件](../labs/firmware/L3.hex) |
| [L4](../labs/L4/) | 湿度联锁控制器 | STM32F103C8T6 | 2 | [接线图](../labs/L4/sch.png) · [板图](../labs/L4/pcb.png) · [固件](../labs/firmware/L4.hex) |
| [L5](../labs/L5/) | 串口数字电压表 | STM32F103C8T6 | 2 | [接线图](../labs/L5/sch.png) · [板图](../labs/L5/pcb.png) · [固件](../labs/firmware/L5.hex) |
| [L6](../labs/L6/) | 恒照度台灯控制器 | STM32F103CBT6 | 4 | [接线图](../labs/L6/sch.png) · [板图](../labs/L6/pcb.png) · [固件](../labs/firmware/L6.hex) |
| [L8](../labs/L8/) | 数字照度计 | STM32F103C8T6 | 4 | [接线图](../labs/L8/sch.png) · [板图](../labs/L8/pcb.png) · [固件](../labs/firmware/L8.hex) |
| [L9](../labs/L9/) | 热电偶测温仪 | STM32F103CBT6 | 4 | [接线图](../labs/L9/sch.png) · [板图](../labs/L9/pcb.png) · [固件](../labs/firmware/L9.hex) |
| [L10](../labs/L10/) | 矩阵密码锁 | STM32F103CBT6 | 2 | [接线图](../labs/L10/sch.png) · [板图](../labs/L10/pcb.png) · [固件](../labs/firmware/L10.hex) |
| [L11](../labs/L11/) | 超声测距仪 | STM32F103C8T6 | 2 | [接线图](../labs/L11/sch.png) · [板图](../labs/L11/pcb.png) · [固件](../labs/firmware/L11.hex) |

## STM32 采集与通信

| 板号 | 工程 | 层数 | 器件 | 资料 |
|---|---|---:|---:|---|
| [B22](../advanced/B22/) | 四路采集与可编程参考输出 | 2 | 41 | [原理图](../advanced/B22/out/sch.png) · [PCB](../advanced/B22/out/pcb.png) · [三维](3d/B22.jpg) · [第二视角](3d/B22-tilt.jpg) · [制造文件](../advanced/B22/out/manufacture/) |
| [B42](../advanced/B42/) | CAN 采样与远程数字接口 | 4 | 55 | [原理图](../advanced/B42/out/sch.png) · [PCB](../advanced/B42/out/pcb.png) · [三维](3d/B42.jpg) · [第二视角](3d/B42-tilt.jpg) · [制造文件](../advanced/B42/out/manufacture/) |
| [B62](../advanced/B62/) | CAN 远端功率与温度监测 | 6 | 49 | [原理图](../advanced/B62/out/sch.png) · [PCB](../advanced/B62/out/pcb.png) · [三维](3d/B62.jpg) · [第二视角](3d/B62-tilt.jpg) · [制造文件](../advanced/B62/out/manufacture/) |
| [B21](../advanced/B21/) | 双点温差与四路状态面板 | 2 | 45 | [原理图](../advanced/B21/out/sch.png) · [PCB](../advanced/B21/out/pcb.png) · [三维](3d/B21.jpg) · [第二视角](3d/B21-tilt.jpg) · [制造文件](../advanced/B21/out/manufacture/) |
| [B41](../advanced/B41/) | 低压功耗与温漂记录仪 | 4 | 45 | [原理图](../advanced/B41/out/sch.png) · [PCB](../advanced/B41/out/pcb.png) · [三维](3d/B41.jpg) · [第二视角](3d/B41-tilt.jpg) · [制造文件](../advanced/B41/out/manufacture/) |
| [B61](../advanced/B61/) | 八路测量与双路电压激励 | 6 | 57 | [原理图](../advanced/B61/out/sch.png) · [PCB](../advanced/B61/out/pcb.png) · [三维](3d/B61.jpg) · [第二视角](3d/B61-tilt.jpg) · [制造文件](../advanced/B61/out/manufacture/) |
| [B23](../advanced/B23/) | 双串口温度遥测终端 | 2 | 37 | [原理图](../advanced/B23/out/sch.png) · [PCB](../advanced/B23/out/pcb.png) · [三维](3d/B23.jpg) · [第二视角](3d/B23-tilt.jpg) · [制造文件](../advanced/B23/out/manufacture/) |
| [B43](../advanced/B43/) | 双路串行与 CAN 协议网关 | 4 | 41 | [原理图](../advanced/B43/out/sch.png) · [PCB](../advanced/B43/out/pcb.png) · [三维](3d/B43.jpg) · [第二视角](3d/B43-tilt.jpg) · [制造文件](../advanced/B43/out/manufacture/) |
| [B63](../advanced/B63/) | 串口控制混合信号实验台 | 6 | 63 | [原理图](../advanced/B63/out/sch.png) · [PCB](../advanced/B63/out/pcb.png) · [三维](3d/B63.jpg) · [第二视角](3d/B63-tilt.jpg) · [制造文件](../advanced/B63/out/manufacture/) |
| [AF](../advanced/AF/) | STM32 环境采集与显示终端 | 2 | 22 | [原理图](../advanced/AF/out/sch.png) · [PCB](../advanced/AF/out/pcb.png) · [三维](3d/AF.jpg) · [第二视角](3d/AF-tilt.jpg) · [制造文件](../advanced/AF/out/manufacture/) |

## 基础电路与布线变体

| 板号 | 工程 | 层数 | 器件 | 资料 |
|---|---|---:|---:|---|
| [A](../cases/A/) | 锂电呼吸灯-布局A | 2 | 20 | [原理图](../cases/A/out/sch.png) · [PCB](../cases/A/out/pcb.png) · [三维](3d/A.jpg) · [第二视角](3d/A-tilt.jpg) · [制造文件](../cases/A/out/manufacture/) |
| [B](../cases/B/) | 呼吸灯改版 | 2 | 21 | [原理图](../cases/B/out/sch.png) · [PCB](../cases/B/out/pcb.png) · [三维](3d/B.jpg) · [第二视角](3d/B-tilt.jpg) · [制造文件](../cases/B/out/manufacture/) |
| [D](../cases/D/) | 锂电呼吸灯-4层 | 4 | 20 | [原理图](../cases/D/out/sch.png) · [PCB](../cases/D/out/pcb.png) · [三维](3d/D.jpg) · [第二视角](3d/D-tilt.jpg) · [制造文件](../cases/D/out/manufacture/) |
| [E](../cases/E/) | 锂电呼吸灯-6层 | 6 | 20 | [原理图](../cases/E/out/sch.png) · [PCB](../cases/E/out/pcb.png) · [三维](3d/E.jpg) · [第二视角](3d/E-tilt.jpg) · [制造文件](../cases/E/out/manufacture/) |
| [K](../cases/K/) | 锂电呼吸灯-16P-v2 | 2 | 20 | [原理图](../cases/K/out/sch.png) · [PCB](../cases/K/out/pcb.png) · [三维](3d/K.jpg) · [第二视角](3d/K-tilt.jpg) · [制造文件](../cases/K/out/manufacture/) |
| [L](../cases/L/) | 3通道低压调光 | 2 | 43 | [原理图](../cases/L/out/sch.png) · [PCB](../cases/L/out/pcb.png) · [三维](3d/L.jpg) · [第二视角](3d/L-tilt.jpg) · [制造文件](../cases/L/out/manufacture/) |
| [M](../cases/M/) | 4通道低压调光 | 2 | 56 | [原理图](../cases/M/out/sch.png) · [PCB](../cases/M/out/pcb.png) · [三维](3d/M.jpg) · [第二视角](3d/M-tilt.jpg) · [制造文件](../cases/M/out/manufacture/) |
| [N](../cases/N/) | 锂电呼吸灯-16P-N | 2 | 20 | [原理图](../cases/N/out/sch.png) · [PCB](../cases/N/out/pcb.png) · [三维](3d/N.jpg) · [第二视角](3d/N-tilt.jpg) · [制造文件](../cases/N/out/manufacture/) |
| [P](../cases/P/) | TB6612 双路电机驱动模块 | 2 | 13 | [原理图](../cases/P/out/sch.png) · [PCB](../cases/P/out/pcb.png) · [三维](3d/P.jpg) · [第二视角](3d/P-tilt.jpg) · [制造文件](../cases/P/out/manufacture/) |
| [Q](../cases/Q/) | STM32 最小系统板（LQFP-48 + 8MHz + LDO） | 2 | 18 | [原理图](../cases/Q/out/sch.png) · [PCB](../cases/Q/out/pcb.png) · [三维](3d/Q.jpg) · [第二视角](3d/Q-tilt.jpg) · [制造文件](../cases/Q/out/manufacture/) |
| [R](../cases/R/) | 双路电源与压降测量 | 2 | 14 | [原理图](../cases/R/out/sch.png) · [PCB](../cases/R/out/pcb.png) · [三维](3d/R.jpg) · [第二视角](3d/R-tilt.jpg) · [制造文件](../cases/R/out/manufacture/) |
| [Y](../cases/Y/) | 双通道开漏接口 | 2 | 12 | [原理图](../cases/Y/out/sch.png) · [PCB](../cases/Y/out/pcb.png) · [三维](3d/Y.jpg) · [第二视角](3d/Y-tilt.jpg) · [制造文件](../cases/Y/out/manufacture/) |
| [Z](../cases/Z/) | 电流环采样转电压 | 2 | 12 | [原理图](../cases/Z/out/sch.png) · [PCB](../cases/Z/out/pcb.png) · [三维](3d/Z.jpg) · [第二视角](3d/Z-tilt.jpg) · [制造文件](../cases/Z/out/manufacture/) |
| [AA](../cases/AA/) | 双输入或非门 | 2 | 12 | [原理图](../cases/AA/out/sch.png) · [PCB](../cases/AA/out/pcb.png) · [三维](3d/AA.jpg) · [第二视角](3d/AA-tilt.jpg) · [制造文件](../cases/AA/out/manufacture/) |
| [AB](../cases/AB/) | 双输入与非门 | 2 | 12 | [原理图](../cases/AB/out/sch.png) · [PCB](../cases/AB/out/pcb.png) · [三维](3d/AB.jpg) · [第二视角](3d/AB-tilt.jpg) · [制造文件](../cases/AB/out/manufacture/) |
| [AC](../cases/AC/) | 微电流输入指示灯 | 2 | 9 | [原理图](../cases/AC/out/sch.png) · [PCB](../cases/AC/out/pcb.png) · [三维](3d/AC.jpg) · [第二视角](3d/AC-tilt.jpg) · [制造文件](../cases/AC/out/manufacture/) |
| [AD](../cases/AD/) | 慢沿延时反相 | 2 | 9 | [原理图](../cases/AD/out/sch.png) · [PCB](../cases/AD/out/pcb.png) · [三维](3d/AD.jpg) · [第二视角](3d/AD-tilt.jpg) · [制造文件](../cases/AD/out/manufacture/) |
| [AE](../cases/AE/) | 五伏逻辑转三伏三反相 | 2 | 8 | [原理图](../cases/AE/out/sch.png) · [PCB](../cases/AE/out/pcb.png) · [三维](3d/AE.jpg) · [第二视角](3d/AE-tilt.jpg) · [制造文件](../cases/AE/out/manufacture/) |

## 归档基础实验

| 板号 | 工程 | 层数 | 器件 | 资料 |
|---|---|---:|---:|---|
| [F](../cases/F/) | 双级脉宽平滑 | 2 | 8 | [原理图](../cases/F/out/sch.png) · [PCB](../cases/F/out/pcb.png) · [三维](3d/F.jpg) · [第二视角](3d/F-tilt.jpg) · [制造文件](../cases/F/out/manufacture/) |
| [G](../cases/G/) | 交流耦合与隔直 | 2 | 8 | [原理图](../cases/G/out/sch.png) · [PCB](../cases/G/out/pcb.png) · [三维](3d/G.jpg) · [第二视角](3d/G-tilt.jpg) · [制造文件](../cases/G/out/manufacture/) |
| [H](../cases/H/) | 语音频带无源滤波 | 2 | 8 | [原理图](../cases/H/out/sch.png) · [PCB](../cases/H/out/pcb.png) · [三维](3d/H.jpg) · [第二视角](3d/H-tilt.jpg) · [制造文件](../cases/H/out/manufacture/) |
| [I](../cases/I/) | 低压 ADC 分压前端 | 2 | 8 | [原理图](../cases/I/out/sch.png) · [PCB](../cases/I/out/pcb.png) · [三维](3d/I.jpg) · [第二视角](3d/I-tilt.jpg) · [制造文件](../cases/I/out/manufacture/) |
| [J](../cases/J/) | 双级高通实验 | 2 | 8 | [原理图](../cases/J/out/sch.png) · [PCB](../cases/J/out/pcb.png) · [三维](3d/J.jpg) · [第二视角](3d/J-tilt.jpg) · [制造文件](../cases/J/out/manufacture/) |
| [O](../cases/O/) | 双路音频无源混合 | 2 | 11 | [原理图](../cases/O/out/sch.png) · [PCB](../cases/O/out/pcb.png) · [三维](3d/O.jpg) · [第二视角](3d/O-tilt.jpg) · [制造文件](../cases/O/out/manufacture/) |
| [S](../cases/S/) | 四位加权电阻数模转换 | 2 | 14 | [原理图](../cases/S/out/sch.png) · [PCB](../cases/S/out/pcb.png) · [三维](3d/S.jpg) · [第二视角](3d/S-tilt.jpg) · [制造文件](../cases/S/out/manufacture/) |
| [T](../cases/T/) | 热敏电阻与参考电压比较 | 2 | 11 | [原理图](../cases/T/out/sch.png) · [PCB](../cases/T/out/pcb.png) · [三维](3d/T.jpg) · [第二视角](3d/T-tilt.jpg) · [制造文件](../cases/T/out/manufacture/) |
| [U](../cases/U/) | 三色逻辑电平指示 | 2 | 15 | [原理图](../cases/U/out/sch.png) · [PCB](../cases/U/out/pcb.png) · [三维](3d/U.jpg) · [第二视角](3d/U-tilt.jpg) · [制造文件](../cases/U/out/manufacture/) |
| [V](../cases/V/) | 双通道差分采样滤波 | 2 | 12 | [原理图](../cases/V/out/sch.png) · [PCB](../cases/V/out/pcb.png) · [三维](3d/V.jpg) · [第二视角](3d/V-tilt.jpg) · [制造文件](../cases/V/out/manufacture/) |
| [W](../cases/W/) | 双路串口交叉适配 | 2 | 10 | [原理图](../cases/W/out/sch.png) · [PCB](../cases/W/out/pcb.png) · [三维](3d/W.jpg) · [第二视角](3d/W-tilt.jpg) · [制造文件](../cases/W/out/manufacture/) |
| [X](../cases/X/) | 电阻编码按键采样 | 2 | 12 | [原理图](../cases/X/out/sch.png) · [PCB](../cases/X/out/pcb.png) · [三维](3d/X.jpg) · [第二视角](3d/X-tilt.jpg) · [制造文件](../cases/X/out/manufacture/) |
