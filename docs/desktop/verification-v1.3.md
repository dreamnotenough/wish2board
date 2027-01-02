# 许愿台 1.3.0 桌面版验收

2027-01-02 · Windows x64 · [下载程序](https://github.com/dreamnotenough/wish2board/releases/download/v1.3.0/WishBoard-x64.exe) · [下载六组配套样例](https://github.com/dreamnotenough/wish2board/releases/download/v1.3.0/WishBoard-Examples.zip) · [完整使用说明](README.md)

## 第一次使用与升级

安装 Node.js，启动嘉立创 EDA 专业版。双击下载好的 `WishBoard-x64.exe`，在“连接与设置”中确认路径。规则选型和打样包复核无需模型密钥。若要从源码做自动测试，请按[源码运行说明](README.md#从源码运行)安装依赖。

旧版本没有保存打样包的完整指纹。请保留原始订单和制造资料，重新核对图板与文件来源，确认后按当前资料重新整理。旧包保留为 `prototype-before-时间戳.zip`，新 CSV 标明“旧版复核”。无法核实实物批次时，请暂停录入。旧版复核无法还原历史文件曾经的内容。

## 同名打样包能否冒充另一块板？

过去，工程未改且有过打包记录，事后错放另一份同名压缩包也容易漏查。本版会在整理时核对选入的文件并回读压缩包，进入测试和保存时再次检查。

以下操作只在**隔离的测试副本**里做。不要替换实际生产或下单资料。

1. 完整解压样例。在“原工程改版”导入 `04_三路原板`，按[三路改版步骤](verification-v1.2.md)生成副本。核对原理图、PCB 和生产资料后整理打样包。
2. 进入“样板测试”，在“打样包与工程核对”里查看版本、原生工程、Gerber、BOM、贴片坐标表和资料包的指纹。比对时要使用同一种文件。例如把当时上传给板厂的 Gerber ZIP 和界面中的 Gerber 指纹比较。
3. 在测试目录另存原包。把另一份工程的压缩包改名为 `prototype.zip` 放进该副本。点击保存，应提示文件不一致，目录中不新增实测 CSV。恢复原包后点击“重新核对”。
4. 另存本版 BOM，在副本中改动 BOM 并重新核对。程序应指出变动文件并暂停保存。恢复备份原件，再次核对。
5. 输入模拟范围 3.15～3.45 V，模拟读数 3.68 V。此时文件一致，允许保存，读数判为“超限”。核对 CSV 中版本号、工程 SHA-256、打样包 SHA-256 和指纹来源。此范围仅用于演示。

## 本次验收依据

| 检查 | 结果 |
|---|---|
| Windows 发布程序 | 在独立数据目录启动，读取示例 A 的引脚。新建信号板和导入改版板两份历史副本均拦截了同名错包及 BOM 改动。恢复后各生成一份标记超限的 CSV |
| 板型兼容 | 在临时目录派生 43 个已收录板型，各自打包并回读核验。采用既有工程与检查记录，没有重新执行客户端布线 |
| 原理图引脚 | [原厂脚号与 I²C 地址](../parts/pin-audit.md)含内存反例。未知器件和资料不足的方向仍需人工核对 |
| 模型建议 | [本机交叉复算](../parts/agent-check-v1.3.md)使用公开题面。模型答复不写入工程，也不能绕过文件核对 |

本地文件指纹能发现文件误换，无法证明实物身份、真实 ACK、板厂加工质量或电路功能。没有对抗整套记录被改写的能力。未完成实板焊接上电验证。

## PowerShell 复查

在下载目录中计算摘要，与[本版校验表](https://github.com/dreamnotenough/wish2board/releases/download/v1.3.0/SHA256SUMS.txt)逐一比对。

~~~powershell
Get-FileHash -Algorithm SHA256 -LiteralPath .\WishBoard-x64.exe, .\WishBoard-Examples.zip
~~~

在仓库根目录执行下列测试，前三条预期分别通过 10、6、3 项。最后一条只复评原有四项题的作答记录。

~~~powershell
python -B agent/test_packcheck.py
python -B -m unittest discover -s agent -p test_pinrules.py
python -B tools/test_model_fingerprints.py
python -B tools/verify_local_models.py --check-records
~~~

[原演示](https://dreamnotenough.github.io/wish2board/)保留原录屏和片尾版本说明。新功能以本页步骤和发布程序为准。
