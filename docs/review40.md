# 四十板复查与模型验证

[操作手册](WishBoard.docx) · [视频](demo/wishboard-40.mp4) · [全板审查](fab/boards.csv) · [模型原始结果](models40.csv)

## 电流检测电路的改动

参考 [Adafruit INA219 工程](https://github.com/adafruit/Adafruit-INA219-Current-Sensor-PCB)、[TI INA219 手册](https://www.ti.com/lit/ds/symlink/ina219.pdf) 和 [KiCad VSSOP 封装](https://github.com/KiCad/kicad-footprints/blob/master/Package_SO.pretty/VSSOP-10_3x3mm_P0.5mm.kicad_mod)。Adafruit 的部分版本用不同封装，本项目仍按 SOIC 的 5 脚供电、6 脚地、7 脚负取样、8 脚正取样核对。另核对了 ADS1115 的 0.5 mm 引脚间距和 1.45 × 0.30 mm 焊盘。

| 项目 | B41 和 B62 原布局 | 本次修订 |
|---|---|---|
| C10 旁路 | 水平放在芯片下方 | 旋转 90°，两端分别正对供电和地 |
| R10 分流 | 靠近端子 | 移到 U3 右侧，旋转 270° |
| 主回路 | 可能借用测量支路 | J4 至 R10、U3 至 R10 分支分别布线 |

按[原理图优先演示](https://v.douyin.com/XCALOk1gsEQ/)和[双平台检查流程](https://v.douyin.com/5-IBZgHj46Y/)的思路，先确认网络关系，再重新布线、铺铜、读回制造文件并运行 [easyeda-agent 参考流程](https://github.com/zhoushoujianwork/easyeda-agent)中的同类检查。本轮使用本机专业版 CLI 和仓库脚本，未安装新插件。分流电阻是两端器件，仍有焊盘寄生误差，需实测校准。供电与信号边界保持原设计，采样口不能直接接入 5 V。

## 同题验证

在项目根目录、Ollama 已加载对应模型的环境中复验。

~~~powershell
python agent/matrix_local.py --models qwen3.5:9b-q4_K_M,deepseek-r1:8b,glm4:9b,ministral-3:8b --out ../models40.csv
~~~

同题为锂电池供电、Type-C 充电的 555 呼吸灯，预算 15 元。四个模型均能生成通过契约检查的结果。Qwen 第二次通过，其余首次通过。单次试验不能代表长期成功率，也没有验证预算内能否采购或模型独立布板能力。

另用 DeepSeek Harness 命令行只读审查 STM32、3.3 V 供电的 ADS1115 和 5 V 假设输入。其回答识别了超压、HSE 旁路和 DRC 的能力边界。Codex 对照 [ADS1115 原厂资料](https://www.ti.com/lit/ds/symlink/ads1115.pdf)和实际网表复核，保持输入范围 0 至 3.3 V。若要扩大范围，需另设分压和保护、复核源阻抗。外部时钟启动需旁路，诊断程序可继续用内部时钟，并非必须切换至 PLL。

WorkBuddy 命令行要求登录，未计入结果。Trae 未取得独立可验证输出。没有把客户端名称当作模型版本。视频参考 [agent-motion-video](https://github.com/linxi27667/agent-motion-video) 的逐句旁白和镜头同步方法，使用本地语音、真实工程图和 FFmpeg 合成。
