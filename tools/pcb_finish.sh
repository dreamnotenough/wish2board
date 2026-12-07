#!/usr/bin/env bash
# 板子收尾：构建 → 客户端自动布线 → 丝印 → 铺铜边界 → 导出。
# 用法：bash tools/pcb_finish.sh <工程目录> [PCB名]
#   <工程目录> 里有 design.json 与 out/ 目录（build.js 的输出）
#
# 说明：4.1.126 的 CLI 无法真正填充覆铜（rebuildCopperRegion 返回 undefined），
# 这里只建边界；填充需在客户端界面里点一次「重建覆铜」，见 docs/pcb-layout.md。
set -euo pipefail

DIR="${1:?用法: bash tools/pcb_finish.sh <工程目录> [PCB名]}"
PCB="${2:-PCB1}"
SKILL="${EASYEDA_SKILL:-D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3}"
CLI="${LCEDA_PRO_CLI:-D:/lceda-pro/lceda-pro.exe}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$DIR"

echo "[1/5] 构建（placed-only 也可以，布线随后由客户端做）"
LCEDA_PRO_CLI="$CLI" node "$SKILL/scripts/build.js" --design design.json --dir out --report build.json --force >/dev/null

echo "[2/5] 客户端自动布线"
LCEDA_PRO_CLI="$CLI" node "$SKILL/scripts/eda.js" route --dir out > route.json

echo "[3/5] 丝印"
add_text() {
  LCEDA_PRO_CLI="$CLI" node "$SKILL/scripts/add-pcb-text.js" --dir out --pcb "$PCB" \
    --value "$1" --x "$2" --y "$3" --layer 3 --size "$4" >/dev/null
}
add_text "555 BLINKER" 760 1170 70
add_text "USB-C 5V"    300 960  46
add_text "BAT 3.7V"   1090 960 46
add_text "LED"        2060 880 40
add_text "GND"        1150 1170 40

echo "[4/5] 铺铜边界（GND，正反两层）"
LAYERS=$(python -c "import json;print(json.load(open('design.json',encoding='utf-8'))['board'].get('layers',2))")
LCEDA_PRO_CLI="$CLI" node "$SKILL/scripts/eda.js" pour --dir out --net GND \
  --outline "60,60,2090,1190" --layers 1,2 > pour.json
if [ "$LAYERS" -ge 4 ]; then
  # 内层：GND / VBAT 交替，4 层用 15,16；6 层用 15,16,17,18
  LCEDA_PRO_CLI="$CLI" node "$SKILL/scripts/eda.js" pour --dir out --net GND \
    --outline "60,60,2090,1190" --layers 15,17 >> pour.json
  LCEDA_PRO_CLI="$CLI" node "$SKILL/scripts/eda.js" pour --dir out --net VBAT \
    --outline "60,60,2090,1190" --layers 16,18 >> pour.json
fi

echo "[5/5] 导出与截图"
LCEDA_PRO_CLI="$CLI" node "$SKILL/scripts/eda.js" run --dir out \
  --file "$ROOT/agent/tools/export.js" --pcb > export.json
LCEDA_PRO_CLI="$CLI" node "$SKILL/scripts/eda.js" screenshot --dir out --out shots --doc pcb >/dev/null

echo "完成：$DIR/out"
echo "本地 DRC：" node "$SKILL/scripts/drc.js" --dir out --clearance 4
node "$SKILL/scripts/drc.js" --dir out --clearance 4 | tail -3
