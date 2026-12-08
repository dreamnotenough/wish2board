#!/usr/bin/env bash
# 板子收尾：构建 → 客户端自动布线 → 丝印 → 铺铜边界 → 导出。
# 用法：bash tools/pcb_finish.sh <工程目录> [PCB名]
#   <工程目录> 里有 design.json 与 out/ 目录（build.js 的输出）
#
# 铺铜用两步：eda.js pour 建边界（可被 GUI 识别），再用 tools/pour_fill.js
# 在客户端里按 10 mil 栅格生成 GND 填充矩形（只保留与 GND 铜相连的连通块，
# 避免悬空孤岛）。4.1.126 的 rebuildCopperRegion 不可用，这条路径绕开它。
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
# 客户端自动布线不是确定性的：同一份设计两次结果可能差几百条线，偶尔会留下
# 一处 <4 mil 的近失（例如 U3.3 压到 VBAT 过孔）。所以按「布线 → 本地 DRC →
# 不过就重来」循环，最多 4 次，并在 finish-note 里记录实际用了几次。
ATTEMPTS=0
ROUTE_MS="${ROUTE_TIMEOUT_MS:-900000}"
MAX_ATTEMPTS="${MAX_ROUTE_ATTEMPTS:-4}"
for ATTEMPTS in $(seq 1 "$MAX_ATTEMPTS"); do
  LCEDA_PRO_CLI="$CLI" node "$SKILL/scripts/eda.js" route --dir out --timeout "$ROUTE_MS" > "route-$ATTEMPTS.json"
  ERRS=$(node "$SKILL/scripts/drc.js" --dir out --clearance 4 --json 2>/dev/null \
    | python -c "import json,sys; d=json.load(sys.stdin); print(d.get('value',d).get('errors',0))" 2>/dev/null || echo 9)
  if [ "$ERRS" = "0" ]; then break; fi
done
cp "route-$ATTEMPTS.json" route.json
echo "布线尝试 ${ATTEMPTS} 次，本地 4 mil 错误 ${ERRS}"

echo "[3/5] 丝印"
add_text() {
  LCEDA_PRO_CLI="$CLI" node "$SKILL/scripts/add-pcb-text.js" --dir out --pcb "$PCB" \
    --value "$1" --x "$2" --y "$3" --layer 3 --size "$4" >/dev/null
}
# 丝印只贴在对应器件旁边，避免出现「有文字、没器件」的悬空标注
add_text "555 BLINKER" 760 1170 70
add_text "J1 USB-C 5V"   150 415  32
add_text "J2 BAT 3.7V"  1020 560  32
add_text "+"           1060 700  46
add_text "-"           1180 700  46
add_text "LED"         2060 800  36

echo "[4/5] 铺铜：边界 + GND 填充"
LAYERS=$(python -c "import json;print(json.load(open('design.json',encoding='utf-8'))['board'].get('layers',2))")
LCEDA_PRO_CLI="$CLI" node "$SKILL/scripts/eda.js" pour --dir out --net GND \
  --outline "60,60,2090,1190" --layers 1,2 > pour.json
# 真正填充（外层 GND）
LCEDA_PRO_CLI="$CLI" node "$SKILL/scripts/eda.js" run --dir out \
  --file "$ROOT/tools/pour_fill.js" --pcb > pour-fill.json

if [ "$LAYERS" -ge 4 ]; then
  # 内层：先建平面边界，再用同一套填充脚本把平面真正填上
  LCEDA_PRO_CLI="$CLI" node "$SKILL/scripts/eda.js" pour --dir out --net GND \
    --outline "60,60,2090,1190" --layers 15,17 >> pour.json
  LCEDA_PRO_CLI="$CLI" node "$SKILL/scripts/eda.js" pour --dir out --net VBAT \
    --outline "60,60,2090,1190" --layers 16,18 >> pour.json
  ROOT_WIN="$(cygpath -m "$ROOT")" python - <<'PYEOF'
import json, os, pathlib
d = json.load(open('design.json', encoding='utf-8'))
planes = d.get('power_planes') or []
if planes:
    body = pathlib.Path(os.environ['ROOT_WIN']) / 'tools' / 'pour_fill.js'
    src = body.read_text(encoding='utf-8')
    old = ("const A = (typeof args !== 'undefined' && args) ? args\n"
           "  : (typeof __ARGS !== 'undefined' ? __ARGS : {});")
    src = src.replace(old, 'const A = __ARGS;')
    args = {'planes': planes, 'clear': 15}
    pathlib.Path('run_planes.js').write_text('const __ARGS = ' + json.dumps(args) + ';\n' + src, encoding='utf-8')
    print('inner planes:', planes)
PYEOF
  LCEDA_PRO_CLI="$CLI" node "$SKILL/scripts/eda.js" run --dir out \
    --file run_planes.js --pcb > pour-fill-inner.json
  rm -f run_planes.js
fi

echo "[5/5] 导出与截图"
LCEDA_PRO_CLI="$CLI" node "$SKILL/scripts/eda.js" run --dir out \
  --file "$ROOT/agent/tools/export.js" --pcb > export.json
LCEDA_PRO_CLI="$CLI" node "$SKILL/scripts/eda.js" screenshot --dir out --out shots --doc pcb >/dev/null

echo "完成：$DIR/out"
echo "本地 DRC：" node "$SKILL/scripts/drc.js" --dir out --clearance 4
node "$SKILL/scripts/drc.js" --dir out --clearance 4 | tail -3
