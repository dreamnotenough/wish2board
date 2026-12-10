#!/usr/bin/env bash
set -u
cd /f/嘉立创比赛/wish2board
SK="D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts"
export LCEDA_PRO_CLI="D:/lceda-pro/lceda-pro.exe"
export SCH_PER_PIN=1 CONN_V4=1
for c in "$@"; do
  echo "== $c $(date +%H:%M:%S)"
  cp "$TEMP/sch-v17/$c.bak.json" "cases/$c/design.json" 2>/dev/null || true
  python - "$c" <<'PY'
import json,pathlib,sys
c=sys.argv[1]; p=pathlib.Path(f'cases/{c}/design.json'); d=json.loads(p.read_text(encoding='utf-8'))
pl=d['sch']['place']; j=pl.get('J1')
rot = 90 if c in ("A","B","D","E","K","N") else 0
if j: pl['J1']=[j[0],j[1],rot]
p.write_text(json.dumps(d,ensure_ascii=False,indent=1),encoding='utf-8')
PY
  python tools/experimental/sch_v17_apply.py "$c" 2>&1 | tail -1
  timeout 900 node "$SK/build.js" --design "cases/$c/design.json" --dir "cases/$c/out" --report "cases/$c/out/build.json" --force --allow-drc --allow-lint 2>&1 | grep -E "netcheck|lint score|Error:" | tail -2
  rm -rf "/c/Users/ASUS/AppData/Local/Temp/SCH4_$c"
  timeout 400 node "$SK/eda.js" screenshot --dir "F:/嘉立创比赛/wish2board/cases/$c/out" --out "C:/Users/ASUS/AppData/Local/Temp/SCH4_$c" --doc sch >/dev/null 2>&1
  cp "/c/Users/ASUS/AppData/Local/Temp/SCH4_$c/P1.png" "cases/$c/out/sch.png" 2>/dev/null && echo "  shot ok"
done
echo DONE
