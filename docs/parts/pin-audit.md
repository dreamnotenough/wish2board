# 原厂脚号与 I²C 地址复核

原理图和 PCB 可以沿用同一个有错的符号。两张图都把 4 号脚连在同一条网上，只能证明两边接线一致。要判断脚名和方向，还得知道具体型号、封装和原厂脚号表。

[逐工程结果](pin-projects.csv) · [B62 的比对表](B62-pins.csv) · [原厂资料与本次文件摘要](pin-sources.json) · [规则和允许的脚名](../../agent/pinrules.py) · [本机复算题与答复](model-runs.json)

## 先复现两个错误

**脚名写反。** [TI TXU0304 手册第 4 页表 6-1](https://www.ti.com/lit/ds/symlink/txu0304.pdf#page=4)规定，PW 14 脚封装中 4 脚为 A3 输入，11 脚为 B3Y 输出。将它们改成 A3Y 输出、B3 输入，检查器分别报告错误。这个符号在内存中合成。按此表不能倒推出其他物料编号，也不能把 14 脚规则套到 12 脚封装。

**温度传感器与 ADC 撞地址。** [B62](../../advanced/B62/out/) 的四颗器件共用 SDA、SCL。下表按焊盘网络计算七位地址，未包括读写位。

| 位号 | 选址接线 | 地址 | 依据 |
|---|---|---|---|
| U3 INA219AIDR | 1、2 脚接地 | 0x40 | [TI 第 3 页 SOIC 列和第 14 页](https://www.ti.com/lit/ds/symlink/ina219.pdf#page=14) |
| U4 ADS1115IDGSR | 1 脚接地 | 0x48 | [TI 第 20 页](https://www.ti.com/lit/ds/symlink/ads1115.pdf#page=20) |
| U6 TMP75AIDR | 5、6、7 脚为高、低、低 | 0x4C | [TI 第 3、11 页](https://www.ti.com/lit/ds/symlink/tmp75.pdf#page=11) |
| U7 TMP75AIDR | 5、6、7 脚为高、低、高 | 0x4D | 同上 |

仅在内存里将 U6 第 5 脚改接地，地址变为 0x48，与 U4 冲突。换到另一组数据线与时钟线后不再报同总线冲突。跳帽、电阻选址或跨网同电位无法从直接连接判定时，显示“地址待核对”。实板还需核对上拉、供电、时序和 ACK。

## 从仓库根目录运行

安装 Python 3.11 或更新版本。前三个检查无需启动 EDA 或模型。第一条安装现有工程解析器的依赖。

~~~powershell
python -m pip install openpyxl
python tools/check_pinrules.py
python -m unittest discover -s agent -p test_pinrules.py -v
python tools/verify_local_models.py --check-records
~~~

第一项输出 A 的 TLC555、B62 的 7 颗器件和上表地址。第二项有 6 个测试，含冲突、编号次序、方向、未知项与封装差异。最后一项重新读取 B62 的 PCB，核对题目、作答及评分是否一致。模型答错不会被当成工程失败。

如已按[桌面版说明](../desktop/)配置 Node.js 与 easyeda-eprj3 的 scripts 目录，可再运行以下命令。

~~~powershell
python tools/check_pinrules.py --nets
python tools/check_pinrules.py --tracked --nets
~~~

第一条同时检查图板网络，A、B62 分别得到 60、170 条同网映射。第二条在 Git 工作区遍历已跟踪的 .eprj3，预期 **88 份中有 2 份需处理，退出码为 1**。只需单个工程时，把 --tracked 换成工程目录。源码版桌面程序的“原工程改版 → 检查工程”可展开“查引脚表和 I²C 地址”。生成工程后可从 pin_audit.csv 和 review.json 复查。

## 结果与边界

本次检查基于 a04e2b7 中的工程文件。88 份受版本控制的工程有 9,386 条同网映射。其中 66 份命中独立规则，涉及 17 种型号、279 个器件实例、4,552 个脚位及 128 个地址。已覆盖部分未发现示例所示的脚名颠倒或同总线静态地址冲突。数字按工程和实例累计，含派生版，不能视作独立打样次数。

- 972 个有单向规则的脚位缺乏可用方向声明。名称匹配不能证明方向已核实。双向、供电及未登记方向的脚位不参与此统计。
- 45 个 U、IC 或 Q 位号缺独立规则，含 24 个 2N7002、8 个 TP4056 和其他器件。主案例 A 的 Q1、U2 仍需按实际采购厂商和封装核实。阻容、连接器等不在此器件统计内。
- P 有 9 处、Q 有 6 处原理图与 PCB 封装标识不同。对应 PAD 记录相同，Q 的 U1、U2 等其余图形记录有差别。原工程保持原样，桌面版继续阻止自动改版。建议先复制工程，在嘉立创 EDA 中对照库版本、封装顶视图、1 脚标记与制造层，确认后重新同步并复查。
- 焊盘按单圈编号顺序检查，无法识别整体循环移位、器件实物旋转或错误的丝印定位点。未做全系统仿真、实板上电或协议抓包。仅凭网名不会自动合并两个电源域。

## 本机模型复算

每轮按错脚号、四个原始地址、冲突位号、是否已证明 ACK 四项精确评分。第一轮提供 PCB 网络数据，第二轮只列选址脚并约束本机 Ollama 输出字段。DeepSeek Harness 用本机客户端的只读命令行收到第二轮相同文本，底层模型名称未返回。每种条件只运行一次，不能据此给模型排名。客户端运行位置不代表推理都在本地。

| 入口 | 原始网络题 | 简化题 |
|---|---|---|
| qwen3:8b | 1/4 | 2/4 |
| glm4:9b | 未解析出 JSON | 0/4 |
| qwen3.5:9b-q4_K_M | 1/4 | 1/4 |
| gemma3:4b | 0/4 | 1/4 |
| DeepSeek Harness | 未运行 | 4/4 |

例如，qwen3:8b 在第二轮算对四个地址，却把冲突对象写为 U4 和 U7。实际改变的是 U6 的 A2。模型输出只供对照，不写入工程，也不解除打样限制。DeepSeek Harness 另做了静态复核，促成裸封装名 TSSOP-14、双向标注与 I2C_SCL／I2C_SDA 反向命名的回归检查。

### 按文件指纹复算

2027-01-02 使用同一道简化题再次复算，四款模型得分均与上表的简化题一致。[本轮清单、原答与分项评分](model-fingerprints.json)保留模型名称、清单和数据文件的 SHA-256、题目摘要及生成参数。作答前后均比对了本机服务返回的模型清单摘要。结果只说明本轮题目表现。静态接线无法证明器件实际返回 ACK。

在仓库根目录运行以下命令。第一条只复评存档，第二条额外读取本机四款模型的 21 个文件，合计约 20.6 GB，不联网或下载权重。路径取自环境变量 `OLLAMA_MODELS`，默认是用户目录下的 `.ollama/models`。模型升级后同名标签可能指向新文件，差异需要重新核实。第三条用临时文件模拟清单替换、等长文件变更和答案类型错误。

~~~powershell
python -B tools/verify_local_models.py --check-records
python -B tools/verify_local_models.py --check-weights
python -B tools/test_model_fingerprints.py
~~~

已有 Ollama 服务和相应权重时，可选以下复算。脚本只请求 127.0.0.1，仅读取公开的 B62 示例。无模型参数时仅打印题目。

~~~powershell
python tools/verify_local_models.py qwen3:8b
python tools/verify_local_models.py --compact qwen3:8b
~~~

设计思路参考 [AstraEDA 的约束与复验](https://github.com/kappone1/kkkPCB) 和 [Litz 的可重复行为检查](https://github.com/Litz-Sim/litz-easyeda)。本项目自行实现了原生文件静态检查和内存反例，未集成这两款工具。
