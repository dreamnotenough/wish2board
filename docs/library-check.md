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
