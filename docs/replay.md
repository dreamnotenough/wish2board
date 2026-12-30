# 从实际回放复核交付版本

> 下文记录 12 月 13 日的回放及更早的自检次数。当前[干净环境复测](reproducibility.md)为 60 项。现存 [D](../cases/D/out/drc-client.json) 与 [E](../cases/E/out/drc-client.json) 的客户端记录使用多层规则模板，以下早期回放时的双层模板仅供历史对照。

2026-12-13 在 Windows、嘉立创 EDA 专业版 4.1.126、easyeda-eprj3 2.2.11 上，使用已有契约和完整客户端做回放，未调用模型。执行命令见[首页](../README.md)。下表耗时包括客户端等待，只代表这次运行。

| 案例 | 秒 | 元件 | 网表引脚 / 焊盘 | 走线段 | 过孔 | 铺铜层 | 结果 |
|---|---:|---:|---|---:|---:|---:|---|
| A | 165.9 | 20 | 60 / 68 | 128 | 62 | 2 | ok |
| B | 189.0 | 21 | 61 / 69 | 131 | 62 | 2 | ok |
| D | 185.2 | 20 | 60 / 68 | 128 | 62 | 4 | ok |
| E | 194.0 | 20 | 60 / 68 | 128 | 62 | 6 | ok |
| C | <0.1 | — | — | — | — | — | refused |

[汇总与单步耗时](../datasets/replay.json)从回放结果提取。逐板对照仓库交付版本，器件数、网表结论、走线段数、过孔数、各层铜区面积统计、错误数、警告数一致。重新导出的文件含时间和工程标识，字节数可变化。B 的网表工具统计 69 个焊盘，本地 DRC 输出仍为 68，需保留两个统计口径。TP1 位号、OUT 网络、贴片坐标及铜箔端点另行核对。

原理图检查为零致命、零错误。构建日志中的 placed-only 分数对应布线前阶段。最终本地检查均在 6 mil 间距下得到 0 错误、5 警告。客户端返回通过，但 D、E 使用双层模板。内层检查边界见[限制说明](KNOWN_ISSUES.md)。

B 的原始模型记录使用旧板测试点坐标，工程契约改为 (1110,320) mil。E 来源于双层 A 的工程变体，单独把层数改为六层。原始契约分别保存在 [B](../cases/B/contract-original.json) 与 [E](../cases/E/contract-original.json)。K、N 为手工设置的数据脚同名连接变体，不提供 USB 数据功能。
## 扩展板复现

L 与 M 从主板的低压定时和驱动区派生，取消电池充电，改为 USB-C 直接供电。三个或四个通道分别配置独立的 TLC555CDR 和去耦，分开接出低端开关。连接器右侧板边增加了 100 mil 余量。R 的输入已经连到稳压器，采样电阻两端接出 TP1 和 TP2。下列操作只在新目录执行，避免覆盖历史结果。

~~~powershell
python tools/extension_design.py scratch/new/R
python tools/extension_copper.py scratch/new/R
python tools/legacy_planes.py export scratch/new/R
python tools/legacy_audit.py scratch/new/R
~~~

将 R 换为 L、M 可复现另外两块。前三块扩展板均通过网表、客户端和 6 mil 间距检查。均有 USB-C 接口相关警告。原理图本地 lint 会标出网络标签线端和非十整倍数网格，原始输出在各板 out/build.log。请把控制器数据手册与实物检查作为上电前的独立步骤。

## 仓库复查

提交 e9b8165 已从 GitHub 关闭凭据进行稀疏克隆，取回了代码、核心测试输入、D/E 工程和主视频。58 项自检通过，A、B、D、E 的离线组合返回 composed，C 返回 refused，D/E 平面检查通过，主视频 SHA-256 与原件一致。完整仓库的静态文件核验可运行以下命令。

~~~powershell
python tools/check_release.py
~~~
