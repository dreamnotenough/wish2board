#!/usr/bin/env bash
# 通用收尾：从 design.json 重建板 → 布线(重试) → 标题丝印 → 铺铜边界+填充 → 导出 → 截图 → DRC
set -uo pipefail
B="${1:?board letter}"; TITLE="${2:-PCB}"
SK="${EASYEDA_SKILL:-D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3}"
CLI="${LCEDA_PRO_CLI:-D:/lceda-pro/lceda-pro.exe}"
ROOT="F:/嘉立创比赛/wish2board"; D="$ROOT/cases/$B"; O="$D/out"
run(){ LCEDA_PRO_CLI="$CLI" timeout 600 node "$SK/scripts/eda.js" "$@"; }
W=$(python -c "import json;print(json.load(open(r'$D/design.json',encoding='utf-8'))['board']['width'])")
H=$(python -c "import json;print(json.load(open(r'$D/design.json',encoding='utf-8'))['board']['height'])")
echo "== $B ${W}x${H} $(date +%T)"
for bi in 1 2 3 4 5; do
  LCEDA_PRO_CLI="$CLI" node "$SK/scripts/build.js" --design "$D/design.json" --dir "$O" --report "$O/build.json" --force >/dev/null && break
  echo "  build retry $bi (library cold-start)"; sleep 6
done
[ -f "$O/build.json" ] || { echo build-fail; exit 1; }
# 丝印标题（先放，布线不受影响）
run add-pcb-text --dir "$O" --pcb PCB1 --value "$TITLE" --x $((W/2)) --y $((H-90)) --layer 3 --size 70 >/dev/null 2>&1
for i in 1 2 3; do
  run route --dir "$O" --timeout 600 > "$O/route-$i.json"
  E=$(node "$SK/scripts/drc.js" --dir "$O" --clearance 4 --json 2>/dev/null | python -c "import json,sys;d=json.load(sys.stdin);print(d.get('value',d).get('errors',9))" 2>/dev/null || echo 9)
  echo "  route try $i errors=$E"; [ "$E" = "0" ] && break
done
run pour --dir "$O" --net GND --outline "25,25,$((W-25)),$((H-25))" --layers 1,2 > "$O/pour-boundary.json" 2>&1
printf 'const __ARGS = {"w":%s,"h":%s,"grid":5,"clear":6,"thermalRing":10,"thermalSpoke":8,"stitch":{"spacing":120,"drill":12,"diameter":24,"keepout":[]}};\n' "$W" "$H" > "$O/run_pour.js"
cat "$ROOT/tools/pour_fill.js" >> "$O/run_pour.js"
run run --dir "$O" --file "$O/run_pour.js" --pcb > "$O/pour.json" 2>&1
rm -f "$O/run_pour.js"
run run --dir "$O" --file "$ROOT/agent/tools/export.js" --pcb > "$O/export.json" 2>&1
run screenshot --dir "$O" --out shots --doc pcb >/dev/null 2>&1
[ -f "$O/shots/pcb/pcb.png" ] && cp "$O/shots/pcb/pcb.png" "$O/pcb.png"
run screenshot --dir "$O" --out shots --doc sch >/dev/null 2>&1
[ -f "$O/shots/sch/P1.png" ] && cp "$O/shots/sch/P1.png" "$O/sch.png"
node "$SK/scripts/drc.js" --dir "$O" --clearance 4 > "$O/drc.json" 2>&1; tail -1 "$O/drc.json"
echo done $B $(date +%T)
