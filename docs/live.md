# 三款智能助手如何解析同一组硬件需求

[新版演示](https://dreamnotenough.github.io/wish2board/#t=194.16) · [历史演示](https://github.com/dreamnotenough/wish2board/raw/refs/heads/main/docs/demo/wishboard-live.mp4) · [完整题目](../datasets/hosts/prompt.txt) · [判分程序](../agent/host_review.py) · [工程列表](boards.md)

2026 年 12 月 17 日，通过三款桌面应用分别新建对话，粘贴同一份题目，复制应用返回的 JSON。没有让助手打开项目或修改工程。模型名按应用选择器或回复标签记录。宿主没有给出不可变的后端版本号，后续同名服务的结果可能变化。

| 宿主与显示版本 | 首轮字段结构 | 首轮语义 | 复测 | 答复 |
|---|---|---|---|---|
| DeepSeek Harness · DeepSeek-V4.1-Flash Max | 3/3 | 3/3 | 未重复 | [原文](../datasets/hosts/dsh.json) |
| TRAE CN · Seed-Code | 3/3 | 3/3 | 未重复 | [原文](../datasets/hosts/trae.json) |
| WorkBuddy · GLM-5.3-Flash | 3/3 | 0/3 | 3/3 | [首轮](../datasets/hosts/wb.json) · [补充说明](../datasets/hosts/retry.txt) · [第二轮](../datasets/hosts/wb2.json) |

第三款助手在同一会话中得到补充约定，复测分数单列。三个宿主与三次答题不用于推算厂商覆盖数量。这组测试只衡量需求解析，未让模型独立生成 PCB。早期记录另见 [Codex 样例](../datasets/codex-case-a.json)、[本地模型](recheck.md) 和 [历史宿主及接口](models-full-names.md)。

## 判分依据

三题都要求非空名称、精确字段集合、定时与灯驱动两个模块。名称内容不参与语义评分。模块和锁定项忽略顺序，缺项、多项或重复都不通过。

| 题目 | 额外功能块 | 频率 | 预算 | 层数 | 锁定项 |
|---|---|---|---|---|---|
| 甲，锂电呼吸灯 | USB-C 取电、充电 | 1 Hz | 15 元 | 2 | 无 |
| 乙，直接取电闪灯 | USB-C 取电、测试点 | 4 Hz | 12 元 | 4 | 板框 |
| 丙，外接稳压电源 | 无 | 0.5 Hz | 8 元 | 2 | 安装孔、器件位置 |

乙的周期为 250 ms，频率为 1 ÷ 0.25 = 4 Hz。三款均答对。GLM 首轮三次都只声明了定时模块，缺少独立的灯驱动。定时器直接驱动 LED 在部分电路中可行，这里的扣分依据是本项目对模块职责的拆分。丙题预算可被正确解析，后续能否生成还要经过组合器检查。

在项目根目录执行以下命令。第一条核对历史分数是否一致。第二条是负例，预期列出三处遗漏并返回退出码 1。第三条预期通过。

~~~powershell
python agent/host_review.py
python agent/host_review.py datasets/hosts/wb.json
python agent/host_review.py datasets/hosts/wb2.json
~~~

要增加模型，先在新对话发送完整题目，把原样答复保存成 UTF-8 JSON，再将命令中的文件路径替换为新文件。命令离线读取答复，不会再次消耗模型积分。

## 演示复现

从[影片和维护说明](demo/README.md)开始，按[章节时间轴](demo/stars/chapters.txt)定位。00:48 查看嘉立创 EDA，01:07 至 02:02 对照二、四、六层设计。02:49 查看复测，判分依据及原始记录见上文。

剪辑参考了[键盘项目](https://v.douyin.com/WjVag-C6EGU/)、[环境配置](https://v.douyin.com/CrDdpvOQjUk/)与[电机驱动板](https://v.douyin.com/SrKqmNznvu0/)的展示顺序。影片使用本项目画面。

## 参考资料

对照[官方活动页](https://oshwhub.com/activities/ai-hardware-tool-ecosystem)的输入、异常处理、验证记录和复现要求。四条抖音作品通过浏览器静音播放，按时间抽帧查看，未听取完整旁白，也未引用其音视频、原理图或 PCB。

- [嘉立创 CLI 布局体验](https://v.douyin.com/-muBVDJO4ks/) 展示布局变化和板件外观，启发了局部放大。
- [Codex 接入嘉立创](https://v.douyin.com/MOCSb8T28AA/) 将网表、封装和走线分步呈现，启发了核对入口的安排。
- [121 器件四层板](https://v.douyin.com/hTaxtHq1014/) 连续展示原理图、覆铜和三维视图，本项目选用自己已有的 55 器件 B42 追踪 CAN 网络。
- [工科学生画板体验](https://v.douyin.com/Kx7dGLEqO7g/) 将交互操作与板图放在同一段讲解中，启发了工作台试算。
- 仓库信息组织参考 [LumenPnP](https://github.com/opulo-inc/lumenpnp)、[ESP-BOX](https://github.com/espressif/esp-box)、[Meshtastic](https://github.com/meshtastic/firmware) 的大图、快速入口与分层文档。


## 更新工程目录与封面

在根目录运行 `python tools/gallery.py`，按复核表生成展厅与 GitHub 工程索引。安装 openpyxl 后运行 `python tools/check_release.py` 校验原版 40 份工程、制造数据、实录视频和相对链接。再运行 `python tools/stm40.py`，核对新增 30 份工程、客户端记录、原始提示、屏座和扩展口。两组检查一起覆盖当前推荐库。若工程发生改变，先进行完整工程复核，再更新发布散列。

封面生成依赖 Windows 微软雅黑、Segoe UI、Node.js、Pillow、numpy、moderngl 和 imageio-ffmpeg。运行 `python tools/showcase.py` 可从 B62 几何和 B42 录屏重建首页插图。
