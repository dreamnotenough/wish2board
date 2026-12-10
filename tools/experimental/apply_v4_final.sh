#!/usr/bin/env bash
set -u
cd /f/嘉立创比赛/wish2board
SK="D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts"
export LCEDA_PRO_CLI="D:/lceda-pro/lceda-pro.exe"
export SCH_PER_PIN=1 CONN_V4=1
ROT90="A B D E K N"
for c in "$@"; do
  echo "== $c $(date +%H:%M:%S)"
  cp "$TEMP/sch-v17/$c.bak.json" "cases/$c/design.json" 2>/dev/null || true
  python - "$c" "$ROT90" <<'PY'
import json,pathlib,sys
c=sys.argv[1]; rot90=set(sys.argv[2].split())
p=pathlib.Path(f'cases/{c}/design.json'); d=json.loads(p.read_text(encoding='utf-8'))
pl=d['sch']['place']; j=pl.get('J1')
if j: pl['J1']=[j[0],j[1],90 if c in rot90 else 0]
p.write_text(json.dumps(d,ensure_ascii=False,indent=1),encoding='utf-8')
PY
  python tools/experimental/sch_v17_apply.py "$c" 2>&1 | tail -1
  ok=0
  for t in 1 2 3 4 5 6; do
    OUT=$(timeout 900 node "$SK/build.js" --design "cases/$c/design.json" --dir "cases/$c/out" --report "cases/$c/out/build.json" --force --allow-drc --allow-lint 2>&1)
    if echo "$OUT" | grep -q "DOCUMENT_NOT_READY"; then echo "  cold-start retry $t"; sleep 15; continue; fi
    echo "$OUT" | grep -E "netcheck|lint score|Error:" | tail -2
    echo "$OUT" | grep -qE "netcheck: OK" && ok=1
    break
  done
  if [ "$ok" = "1" ]; then
    rm -rf "/c/Users/ASUS/AppData/Local/Temp/SCH4_$c"
    timeout 400 node "$SK/eda.js" screenshot --dir "F:/嘉立创比赛/wish2board/cases/$c/out" --out "C:/Users/ASUS/AppData/Local/Temp/SCH4_$c" --doc sch >/dev/null 2>&1
    cp "/c/Users/ASUS/AppData/Local/Temp/SCH4_$c/P1.png" "cases/$c/out/sch.png" 2>/dev/null && echo "  shot ok"
  fi
done
echo ALLDONE
