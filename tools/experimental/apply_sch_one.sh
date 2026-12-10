#!/usr/bin/env bash
# usage: apply_sch_one.sh <case> [j1y]
set -u
c="$1"; j1y="${2:-}"
cd /f/嘉立创比赛/wish2board
SK="D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts"
export LCEDA_PRO_CLI="D:/lceda-pro/lceda-pro.exe"
export SCH_PER_PIN=1
git show "HEAD:cases/$c/design.json" > "cases/$c/design.json"
if [ -n "$j1y" ]; then
  python - "$c" "$j1y" <<'PY'
import json,pathlib,sys
c,y=sys.argv[1],float(sys.argv[2])
p=pathlib.Path(f'cases/{c}/design.json'); d=json.loads(p.read_text(encoding='utf-8'))
d['sch']['place'].setdefault('J1',[120,420,0])[1]=y
p.write_text(json.dumps(d,ensure_ascii=False,indent=1),encoding='utf-8')
print(f'  J1 y={y}')
PY
fi
python tools/experimental/sch_v17_apply.py "$c" 2>&1 | tail -1
ok=0
for t in 1 2 3 4 5 6; do
  OUT=$(timeout 900 node "$SK/build.js" --design "cases/$c/design.json" --dir "cases/$c/out" --report "cases/$c/out/build.json" --force --allow-drc --allow-lint 2>&1)
  if echo "$OUT" | grep -q "DOCUMENT_NOT_READY"; then sleep 12; continue; fi
  echo "$OUT" | grep -E "netcheck|lint score|Error:" | tail -2
  echo "$OUT" | grep -q "netcheck: OK" && ok=1
  break
done
if [ "$ok" = "1" ]; then
  rm -rf "/c/Users/ASUS/AppData/Local/Temp/S18_$c"
  timeout 400 node "$SK/eda.js" screenshot --dir "F:/嘉立创比赛/wish2board/cases/$c/out" --out "C:/Users/ASUS/AppData/Local/Temp/S18_$c" --doc sch >/dev/null 2>&1
  cp "/c/Users/ASUS/AppData/Local/Temp/S18_$c/P1.png" "cases/$c/out/sch.png" 2>/dev/null && echo "  shot ok"
fi
echo "  RESULT $c ok=$ok"
