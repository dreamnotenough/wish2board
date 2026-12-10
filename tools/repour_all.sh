#!/usr/bin/env bash
# 对每个案例：清空旧铺铜 → 重新铺（含缝合过孔）→ 导出 → 截图 → DRC
set -u
SKILL="D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3"
CLI="D:/lceda-pro/lceda-pro.exe"
ROOT="F:/嘉立创比赛/wish2board"
run() { LCEDA_PRO_CLI="$CLI" node "$SKILL/scripts/eda.js" run --dir "$1" --file "$2" --pcb; }

SP="${STITCH_SPACING:-260}"
G="${POUR_GRID:-10}"
PLANES="${PLANES:-}"
CLEAR="${POUR_CLEAR:-12}"
THR="${POUR_THERMAL_RING:-10}"
THS="${POUR_THERMAL_SPOKE:-8}"
for D in ${DIRS:-$ROOT/cases/A/out $ROOT/cases/B/out $ROOT/cases/D/out $ROOT/cases/E/out $ROOT/cases/K/out}; do
  [ -d "$D" ] || continue
  echo "== $(basename "$(dirname "$D")") (spacing=$SP)"
  run "$D" "$ROOT/tools/clear_fills.js" > "$D/clear-fills.json" 2>&1

  KO="${STITCH_KEEPOUT:-[]}"
  DESIGN="$(dirname "$D")/design.json"
  command -v cygpath >/dev/null 2>&1 && DESIGN="$(cygpath -w "$DESIGN" 2>/dev/null || echo "$DESIGN")"
  BW=$(python -c "import json,sys;print(json.load(open(sys.argv[1],encoding='utf-8'))['board']['width'])" "$DESIGN" 2>/dev/null || echo 2150)
  BH=$(python -c "import json,sys;print(json.load(open(sys.argv[1],encoding='utf-8'))['board']['height'])" "$DESIGN" 2>/dev/null || echo 1250)
  ARGS="{\"w\":$BW,\"h\":$BH,\"grid\":$G,\"clear\":$CLEAR,\"thermalRing\":$THR,\"thermalSpoke\":$THS,\"stitch\":{\"spacing\":$SP,\"drill\":12,\"diameter\":24,\"keepout\":$KO}}"
  cat > "$D/run_pour.js" <<JS
const __ARGS = $ARGS;
JS
  cat "$ROOT/tools/pour_fill.js" >> "$D/run_pour.js"
  run "$D" "$D/run_pour.js" > "$D/pour.json" 2>&1
  if [ -n "$PLANES" ]; then
    cat > "$D/run_planes.js" <<JS
const __ARGS = {"w":$BW,"h":$BH,"grid":$G,"clear":12,"planes":$PLANES};
JS
    cat "$ROOT/tools/pour_fill.js" >> "$D/run_planes.js"
    run "$D" "$D/run_planes.js" > "$D/pour-planes.json" 2>&1
    rm -f "$D/run_planes.js"
  fi

  run "$D" "$ROOT/agent/tools/export.js" > "$D/export.json" 2>&1
  LCEDA_PRO_CLI="$CLI" node "$SKILL/scripts/eda.js" screenshot --dir "$D" --out shots --doc pcb > /dev/null 2>&1
  [ -f "$D/shots/pcb/pcb.png" ] && cp "$D/shots/pcb/pcb.png" "$D/pcb.png"
  node "$SKILL/scripts/drc.js" --dir "$D" --clearance 4 > "$D/drc.json" 2>&1
  rm -f "$D/run_pour.js"
  echo "   $(tail -1 "$D/drc.json")"
done
