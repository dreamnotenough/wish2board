# 器件与封装的来源核对

赛题要求「正确的元器件原理图和 PCB 封装」。这份表回答的是：**每个器件的符号和封装，到底是谁给的**——客户端系统库、还是我自己画的。

生成方式（只读，不装客户端也能看结论）：

```bash
cd <repo>
python tools/lib_check_args.py cases/A/design.json > $TEMP/args.json   # 可选：手写同样格式也行
node "$EASYEDA_SKILL/scripts/eda.js" run --dir cases/A/out \
     --file tools/library_check.js --pcb --args "$(cat $TEMP/args.json)"
```

## 案例 A 的 18 个器件

| 类别 | 数量 | 位号 | 说明 |
| --- | --- | --- | --- |
| 系统库器件（符号+封装都由客户端给） | 3 | U2 `TP4056`、U3 `NE555`、Q1 `2N7002` | `lib_Device.search` 三个都命中，构建时由客户端放置官方符号并按 `importChanges` 生成封装 |
| 标准库封装 + 自画符号 | 13 | R1 R2 R3 R5 R6 R7 R8、C1 C2 C4 C5 C6、D3 | 封装名是库里的标准名（`C0603`、`LED0603`），LCSC 编号已逐个核对（见 `docs/bom-parts.md`） |
| 自画符号 + 自画封装 | 2 | **J1**（六焊盘供电型 USB-C）、**J2**（2.54 mm 2P 电池座） | 见下方「为什么这两个还是自画」 |

## 为什么 J1/J2 还是自画

试过把 J2 换成系统库里的 `XH2.54-2PSMD`，过程与结果都留了证据：

1. 换 `"ic": "XH2.54-2PSMD"` 后第一次构建报错：`pin J2.1 (net "VBAT") at 640,235: no wire ends there; the nearest endpoint 640,230 is 5.0 mil away` —— 库符号引脚间距 10 mil，我原来按 50 mil 画的连线对不上。
2. 把 `sch.wires` 改到 (640,235)/(640,225)、把 VBAT/GND 旗标挪到新端点后，**netcheck 变成 `OK — schematic ↔ PCB netlists match (52 pins)`**，说明「用库件」这件事在电气上是可行的。
3. 剩下的错误是布局层面：库封装比自建的 2P 头大一圈，`D013 footprints J2 and U2 overlap`、`pad J2.3 () is 0.0 mil from pad U2.4 (VBUS)`。要修就得移动 J2 并重布线，进而重跑 DRC、重出 Gerber、重渲染视频。

所以现状是：**换库件的通路已打通（网表能对上），但会牵动整块板的布局，需要一次性重排**。J1 换成标准 16P 座同理，而且引脚从 6 个变成 16 个，原理图要重画。

候选与代价表在 `docs/bom-parts.md` 的「J1 / J2 选型核对」一节。

## J2 换成系统库器件：已落地（本轮结果）

最后换的是**直针版**而不是贴片版：

```json
{"id": "J2", "ic": "XH2.54-2PIN-直针", "value": "XH2.54-2P 直针",
 "pins": {"1": "VBAT", "2": "GND"}, "autoNC": true}
```

- 库里给的是官方符号 + 官方封装（`CONN-TH_XH2.54-2P`），两个固定脚在 `autoNC` 下自动标 NC。
- 位置保持原坐标 `(1090, 620)`，不需要重排：贴片卧式版（`XH2.54-2PSMD`）比自建封装宽 350 mil，试过 `(1120,780)`、`(1150,1010)`、`(1700,1050)` 三个位置都会压到 U2 或 R5/R6/R7；直针版尺寸与原来相当，一次过。
- 原理图必须同步改：库符号的引脚在 10 mil 间距上，原来按 50 mil 画的线接不上。改法是 `sch.wires` 里 VBAT 段改成 `[[640,235],[620,235]]`、补一段 GND `[[640,225],[620,225]]`，两个电源旗标移动到 `[620,235]` 与 `[620,225]`。
- 构建结果（案例 A）：`drc 100/100 · findings 0`、`netcheck match: true（52 pins / 13 nets / 18 parts / 54 pads / unconnected 0）`、BOM 18 行。

### 一个必须记住的坑：中文路径

同一份 design.json：

- 在 `%TEMP%\libA`（纯 ASCII）构建 → 正常；
- 在 `F:\嘉立创比赛\wish2board\cases\A` 构建 → `client PCB import failed — importChanges returned false (schematic 0/18 part(s) ...)`。

原因是用库件时 `importChanges` 要把工程路径交给客户端进程，中文路径在这一步断了。**所以带库件的板子一律先在 `%TEMP%` 里构建、再同步回仓库**，这也是 `tools/pcb_finish.sh` 现在的推荐用法。

J1（USB-C）仍是自建六焊盘供电型：库里 16P 母座要多接 D+/D-/SBU 且封装大一圈，换它等于重排整块板，留待确认实物接口后再做。
