# 00-smoke：最小闭环实测

目的：证明"设计描述 → .eprj3 → 制造文件"这条链路在本机可用。不是演示，是实测记录。

## 输入

`design.json`：1 个 R0603 直连的两端器件网络（来自 easyeda-eprj3 skill 自带 fixture）。

## 运行

```bash
# 1) 生成工程（含原理图与 PCB 布线）
node ../../skills/easyeda-eprj3/scripts/build.js \
  --design design.json --dir out --report out/build.json

# 2) 打开工程（无窗口）
"D:/lceda-pro/lceda-pro.exe" open --path out/ai-resistor-link.eprj3 --headless true

# 3) 导出 Gerber / BOM（用 invoke 调编辑器 API，详见 docs/setup.md）
"D:/lceda-pro/lceda-pro.exe" invoke --session <sessionId> --code-file tools/export.js --args '{}'
```

## 实测结果（2026-12-05）

```
created ai-resistor-link
schematic: 2 parts in 0 blocks across 1 sheet(s), 6 wire segments
pcb: 2 footprints · 4 copper segments · 2 vias (routed)
validate: 0 errors, 0 warnings
lint score 100/100
drc score 100/100
netcheck: OK — schematic ↔ PCB netlists match (4 pins)
```

Gerber：13 个文件，13,254 字节；BOM：6,682 字节 xlsx，1 行（R0603 × 2）。

产物已放在 `output/`。
