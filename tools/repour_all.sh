#!/usr/bin/env bash
# 对每个案例：清空旧铺铜 → 重新铺（含缝合过孔）→ 导出 → 截图 → DRC
set -u
SKILL="D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3"
CLI="D:/lceda-pro/lceda-pro.exe"
ROOT="F:/嘉立创比赛/wish2board"
run() { LCEDA_PRO_CLI="$CLI" node "$SKILL/scripts/eda.js" run --dir "$1" --file "$2" --pcb; }

for C in A B D E K; do
  D="$ROOT/cases/$C/out"
  [ -d "$D" ] || continue
  echo "== 案例 $C"
  run "$D" "$ROOT/tools/clear_fills.js" > "$D/clear-fills.json" 2>&1

  ARGS='{"grid":10,"clear":12,"stitch":{"spacing":260,"drill":12,"diameter":26}}'
  cat > "$D/run_pour.js" <<JS
const __ARGS = $ARGS;
JS
  cat "$ROOT/tools/pour_fill.js" >> "$D/run_pour.js"
  run "$D" "$D/run_pour.js" > "$D/pour.json" 2>&1

  run "$D" "$ROOT/agent/tools/export.js" > "$D/export.json" 2>&1
  LCEDA_PRO_CLI="$CLI" node "$SKILL/scripts/eda.js" screenshot --dir "$D" --out shots --doc pcb > /dev/null 2>&1
  node "$SKILL/scripts/drc.js" --dir "$D" --clearance 4 > "$D/drc.json" 2>&1
  rm -f "$D/run_pour.js"
  echo "   $(tail -1 "$D/drc.json")"
done
