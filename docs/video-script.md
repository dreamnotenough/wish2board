# 演示视频脚本（3–5 分钟）

拍摄原则：**全部实拍真实运行**，不剪接时序、不配"已经完成"的字幕。所有数字都来自 `cases/*/report.json`，现场可复现。

录制建议：1080p 30fps，屏幕录制 + 画外音；深色终端背景，字号放到 16pt 以上。

---

## 0:00–0:25 场景与痛点

**画面**：编辑器里一块画好的板子，鼠标在 DRC 报告上停住。

**旁白**：
> 硬件创意从一句话到能下单，中间隔着选型、建库、连线、布线、检查、出图六道工序。
> 更麻烦的是：改一版需求，前面定的板框、封装、走线约束就不作数了——画完不敢直接下单，是因为没人替你复验。

## 0:25–0:50 一句话许愿

**画面**：终端里输入

```bash
python agent/pipeline.py --case cases/A --model "Qwen3.8-Flash (0.52x)"
```

**旁白**：
> 许愿板把这句话翻译成一份契约：要哪几个功能块、频率多少、板框多大、成本上限、哪些东西不许动。
> 契约字段是白名单，模型多写一个字段、少写一个必填项，都会被指出来并回传重试。

**画面**：`cases/A/contract.json` 打开，高亮 `blocks` / `frequency_hz` / `budget_cny`。

## 0:50–1:40 组合与生成

**画面**：`design.json` 滚动（器件、网络、坐标），随后 `build.js` 输出滚动。

**旁白**：
> 能不能做、做成什么样，由规则和脚本决定，模型不参与判分。
> 功能块库里的每一块都标了可信度：只有跑通过的才算数，没实现的会被拒绝，而不是假装能生成。

**画面**：`report.json` 里三行关键结果：

- `netcheck: OK — schematic ↔ PCB netlists match (52 pins)`
- 本地 DRC（6 mil）：`0 error`
- 客户端 DRC：`JLCPCB Capability(Two Layers Board)` `passed: true`

## 1:40–2:30 增量改版与锁定约束

**画面**：

```bash
python agent/pipeline.py --case cases/B --model "Qwen3.8-Flash (0.52x)"
```

然后打开 `cases/B/diff.json`：

- `C5 4.7uF → 10uF`
- `add_part TP1 (OUT)`（说明焊盘贴到已有铜箔上）
- `lock`: `board_outline` / `part_placement` 校验 0 违规

**旁白**：
> 第二次许愿只说"频率降到 0.5 Hz、加个测试点、板框别动"。
> 系统只改定时电容、只加一个测试点；板框、器件位置逐项比对，动一个就失败。
> 这就是"完整保留已锁定的设计约束"——不是靠人多看两眼，是靠代码比对。

## 2:30–3:10 拒单也是能力

**画面**：

```bash
python agent/pipeline.py --case cases/C --model "Qwen3.8-Flash (0.52x)"
```

输出 4 条理由 + 3 条替代方案，**没有生成任何工程**。

**旁白**：
> 5 块钱做 4 层 PD 100W 板，直接拒绝，并说清边界：哪块没实现、哪层做不了、预算差多少、怎么改能过。
> 会拒单的 Agent 才敢让它直接连下单流程。

## 3:10–3:50 多模型兼容

**画面**：

```bash
python agent/matrix.py --case cases/A
```

矩阵表：4 家厂商（通义 / 智谱 / Kimi / DeepSeek）全 PASS，时延 2.4–7.2 s。

**旁白**：
> 同一份愿望、同一套校验，换四家模型都能过。判定标准是契约校验，不是模型自己说行。
> 表里的时延和 tokens 都是刚跑出来的，日志在 `agent/matrix/`。

## 3:50–4:20 收尾

**画面**：`cases/A/out/manufacture/wishboard-A_gerber.zip` 解压，露出 14 个文件；BOM 打开。

**旁白**：
> 产物是能直接下单的 Gerber、BOM 和一份可复现的报告；工程能在嘉立创EDA里继续手工改。
> 已知不足也写在 README：只跑通一条功能块链路、没做自动布线、铺铜要在客户端里补。

**画面**：仓库首页，话题标签 `#嘉立创EDA AI生态热身赛`。

---

## 录制清单（开拍前逐项确认）

- [ ] 客户端已登录、`lceda-pro doctor` 返回 `connected:true`
- [ ] `cases/A`、`cases/B` 已跑完，`report.json` 里 `status: ok`
- [ ] `cases/C` 有 `refusal.json`，且没有 `out/`
- [ ] `agent/matrix/matrix.md` 是当天跑的结果
- [ ] 录屏时关掉无关窗口与通知；终端字号 ≥16pt
- [ ] 旁白不念"已完成/已通过"以外的判断，数字与 `report.json` 一致

## 配套：一键演示脚本

录屏时直接跑这条，终端会打印「这一段该讲什么」，跑完把画面剪进去即可：

```bash
bash tools/demo.sh          # 全流程约 8 分钟
bash tools/demo.sh A        # 只跑案例 A
```

日志同时落在 `scratch/demo/<时间>/transcript.log`，剪片时对照时间点。
