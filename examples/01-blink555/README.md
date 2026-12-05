# 01 · 官方练习提示词：锂电池 555 呼吸灯板

这条工程是赛事官方练习提示词的真实执行结果，不是示意图。提示词原文：

> 请先安装并使用嘉立创EDA CLI Skill，做一块锂电池供电的 555 呼吸灯板，要能 Type-C 充电。

目的是先证明「CLI 能驱动编辑器」这条链路成立，再谈参赛作品的复杂度。所有结论都来自本机实跑，命令可以重跑。

## 电路说明

| 区块 | 器件 | 作用 |
| --- | --- | --- |
| Type-C 取电 | J1（16P 母座）、C1 10 µF、R1/R2 5.1 k | VBUS 输入；CC1/CC2 各 5.1 k 下拉，让充电器正常输出电压 |
| 线性充电 | U2 TP4056、R3 2 k（PROG）、C2 10 µF、J2（2.54 mm 2P 排针） | 4.2 V 恒压 / 恒流，PROG 电阻定 500 mA 档，EP 焊盘（9 脚）接 GND 散热 |
| 振荡 | U3 NE555、R5/R6 100 k、C5 4.7 µF、C4 100 nF | 无稳态多谐振荡，f ≈ 1.02 Hz |
| 呼吸效果 | R7 47 k + C6 10 µF | τ ≈ 0.47 s，给 LED 加缓变，肉眼是渐亮渐暗而不是硬闪 |
| 输出与指示 | Q1 2N7002、R8 220 Ω、D3 LED | MOS 低边开关，LED 峰值约 6 mA |

判定标准写在 `design.json` 里：13 个网络、52 个引脚、2 层板、2150×1250 mil 板框。

## 结果

| 项目 | 结果 | 证据 |
| --- | --- | --- |
| 工程生成 | 18 器件 / 52 段导线 / 28 个电源旗标 | `build.log` |
| 网表一致性 | `netcheck: OK`，原理图 ↔ PCB 52 引脚全对齐 | `build.log` |
| 本地规则 6 mil | 4 处 4.6 mil（GND 与 THRS 并行走线并行过近） | `node scripts/drc.js --clearance 6` |
| 本地规则 4 mil | 1 处 2.1 mil（GND 过孔贴 NE555 第 2 脚） | `node scripts/drc.js --clearance 4` |
| 客户端 DRC | **passed = true**，规则集 `JLCPCB Capability(Two Layers Board)` | `eda.pcb_Drc.check(true, false, false)` |
| 自动布线 | 13/13 网络，约 34–45 s | `route_strict.js` 输出 |
| Gerber | 23,151 字节 / 14 个文件（含钻孔、飞针、下单说明） | `manufacture/blink555_gerber.zip` |
| BOM | 7,229 字节，17 行物料 | `manufacture/blink555_bom.xlsx` |
| 原理图 | A4 一页，方框符号 + 网络标签 | `screenshots/schematic-p1.png` |
| PCB | 2 层，顶部走线与丝印 | `screenshots/pcb-top.png` |

## 复现

```bash
# 依赖：嘉立创EDA专业版 4.1.94+（本机 4.1.126）、Node、四个官方 skill
export LCEDA_PRO_CLI="D:/lceda-pro/lceda-pro.exe"

# 1) 生成工程（设计 → .eprj3）
node ~/.claude/skills/easyeda-eprj3/scripts/build.js \
  --design design.json --dir out --force --report build.json

# 2) 客户端自动布线（会打开编辑器，需客户端已启动）
node ~/.claude/skills/easyeda-eprj3/scripts/eda.js run \
  --dir out --file route_strict.js --pcb --save --timeout 600000

# 3) 客户端 DRC（用 JLC 两层板能力规则）
node ~/.claude/skills/easyeda-eprj3/scripts/eda.js run \
  --dir out --file drc_client.js --pcb

# 4) 导出制造文件
node ~/.claude/skills/easyeda-eprj3/scripts/eda.js run \
  --dir out --file export555.js --pcb
```

`gen.py` 是设计源的生成脚本（引脚坐标、桩长、封装表都在里面），改电路改它再重新生成，不要手改 `.eprj3`。

## 已知问题（如实写）

1. **并行间距偏紧**：客户端 DRC 通过，但本地自检 6 mil 口径下还有 4 处 4.6 mil——GND 与 THRS 两条干线并行段贴得近；4 mil 口径只剩 1 处 2.1 mil（GND 过孔贴 NE555 第 2 脚）。自动布线器不保证本地口径，这几处要人工改层或绕开。
2. **没铺铜**：未做 GND 铺地，EMC 与散热都还差一层；铺铜需要在客户端里画区域再重建铜皮，CLI 目前只提供了放区域的能力。
3. **铜皮没做**：试过用 API 建覆铜并 `rebuildCopperRegion()`，两块铜皮确实填出来了，但矩形语义与 GUI 不一致（按 [x,y,w,h] 传参落位偏移），填充块会盖住走线。风险太大，本板**不带铺铜**，要铺得在客户端里画。
4. **J2 改成了 2.54 mm 双排针封装**（`HDR-2.54-2P`，焊盘 60×60 mil、孔距 100 mil），可以直接焊 2P 排针或杜邦线；若用带卡扣的电池座，仍要按实际型号换封装。
4. **走线是自动布线的结果**：能过 DRC、能出 Gerber，但不是布得漂亮的那种；评审看的不是这个练习板，正式作品会重新排版。
5. **丝印只有位号**：没有极性、方向、版本号等标注。

## 如何放进自己的嘉立创账号

这个工程是本地 `.eprj3`，可以变成账号里的云工程，但**必须在客户端里操作**——CLI 没有创建云工程的接口（`doc api` 里查不到 project/cloud 相关类）。

1. 客户端右上角登录嘉立创账号，并把模式切到**在线**（`lceda-pro mode switch` 或界面左下角切换；半离线模式不能同步云工程）。
2. 「文件 → 打开 → 本地工程」，选中 `project/blink555.eprj3`。
3. 「文件 → 另存为 → 云端工程」（或在工程树里右键工程 → 保存到云端），起名 `blink555`，选个人空间。
4. 之后账号里就多了一个叫 `blink555` 的工程，PC 端、网页端都能打开，也能直接下单。

另一种做法是在网页端 `pro.lceda.cn` 新建空白工程，再「导入 → 本地工程」上传这个 `.eprj3`，效果一样。
