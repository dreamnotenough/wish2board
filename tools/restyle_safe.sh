#!/bin/bash
# 安全重排：每块板先备份 out，单次布线不重试，失败即回滚并跳过。
# 用法: bash tools/restyle_safe.sh [板号...]，默认 11 块。
set -u
cd "$(dirname "$0")/.." || exit 1
ROOT=$(pwd)
SK="D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts"
export LCEDA_PRO_CLI="D:/lceda-pro/lceda-pro.exe"
BK="${TEMP:-/tmp}/restyle_bk"; mkdir -p "$BK"
LOG="$BK/restyle.log"
BOARDS=("$@")
if [ ${#BOARDS[@]} -eq 0 ]; then BOARDS=(B D E K L M N P Q R T); fi

for b in "${BOARDS[@]}"; do
  echo "=== $b $(date +%H:%M:%S)" | tee -a "$LOG"
  rm -f "$BK/$b.tar"
  [ -d "cases/$b/out" ] && tar -C "cases/$b" -cf "$BK/$b.tar" out 2>/dev/null

  build=$(timeout 900 node "$SK/build.js" --design "cases/$b/design.json" --dir "cases/$b/out" \
            --report "cases/$b/out/build.json" --force --allow-drc --allow-lint 2>&1)
  if ! echo "$build" | grep -q "netcheck: OK"; then
    echo "  BUILD-FAIL" | tee -a "$LOG"
    [ -f "$BK/$b.tar" ] && tar -C "cases/$b" -xf "$BK/$b.tar"
    continue
  fi

  errs=-1
  for try in 1 2 3 4 5; do
    cp -a "cases/$b/out/pcb" "$BK/${b}_pcb_clean"
    timeout 900 node "$SK/eda.js" route --dir "cases/$b/out" > "cases/$b/out/route.json" 2>&1
    node "$SK/drc.js" --dir "cases/$b/out" --clearance 4 --json > "cases/$b/out/drc.json" 2>/dev/null
    errs=$(python -c "
import json,pathlib
try: print(json.loads(pathlib.Path('cases/$b/out/drc.json').read_text(encoding='utf-8')).get('errors'))
except Exception: print(-1)")
    echo "  route try$try errors=$errs" | tee -a "$LOG"
    [ "$errs" = "0" ] && break
    rm -rf "cases/$b/out/pcb"; mv "$BK/${b}_pcb_clean" "cases/$b/out/pcb"
  done
  if [ "$errs" != "0" ]; then
    if [ -f "$BK/$b.tar" ]; then rm -rf "cases/$b/out"; tar -C "cases/$b" -xf "$BK/$b.tar"; fi
    continue
  fi

  DIRS="cases/$b/out" STITCH_SPACING=120 bash tools/repour_all.sh 2>&1 | tail -1 | tee -a "$LOG"

  timeout 600 node "$SK/eda.js" run --dir "cases/$b/out" \
    --file "$ROOT/agent/tools/export.js" --pcb > "cases/$b/out/export.json" 2>&1
  python - "$b" <<'PY' >>"$LOG" 2>&1
import json,base64,pathlib,sys
b=sys.argv[1]; out=pathlib.Path(f'cases/{b}/out')
try:
    v=json.loads((out/'export.json').read_text(encoding='utf-8'))['value']
    m=out/'manufacture'; m.mkdir(exist_ok=True)
    g=base64.b64decode(v['gerber']['b64']); bo=base64.b64decode(v['bom']['b64'])
    (m/f'wishboard-{b}_gerber.zip').write_bytes(g); (m/f'wishboard-{b}_bom.xlsx').write_bytes(bo)
    print('  export gerber',len(g),'bom',len(bo))
except Exception as e:
    print('  export FAIL',e)
PY

  shot="${TEMP:-/tmp}/rs_$b"; rm -rf "$shot"
  timeout 400 node "$SK/eda.js" screenshot --dir "cases/$b/out" --out "$(cygpath -w "$shot" 2>/dev/null || echo "$shot")" --doc sch >/dev/null 2>&1
  timeout 400 node "$SK/eda.js" screenshot --dir "cases/$b/out" --out "$(cygpath -w "$shot" 2>/dev/null || echo "$shot")" --doc pcb >/dev/null 2>&1
  [ -f "$shot/P1.png" ] && cp "$shot/P1.png" "cases/$b/out/sch.png"
  [ -f "$shot/pcb.png" ] && cp "$shot/pcb.png" "cases/$b/out/pcb.png"
  echo "  shots sch=$( [ -f cases/$b/out/sch.png ] && echo 1 || echo 0 ) pcb=$( [ -f cases/$b/out/pcb.png ] && echo 1 || echo 0 )" | tee -a "$LOG"

  python - "$b" <<'PY' >>"$LOG" 2>&1
import json,pathlib,sys
b=sys.argv[1]; out=pathlib.Path(f'cases/{b}/out')
try:
    d=json.loads((out/'drc.json').read_text(encoding='utf-8'))
    m=out/'manufacture'
    note={'layers': None,'parts': None,'tracks': d['counts']['tracks'],'vias': d['counts']['vias'],
          'gerber_bytes': (m/f'wishboard-{b}_gerber.zip').stat().st_size if (m/f'wishboard-{b}_gerber.zip').exists() else None,
          'bom_bytes': (m/f'wishboard-{b}_bom.xlsx').stat().st_size if (m/f'wishboard-{b}_bom.xlsx').exists() else None,
          'drc_local': {'clearance_mil':4,'errors':d['errors'],'warnings':d['warnings'],'score':d['score']},
          'sch_style':'partition frames + title block','sch_labels': d['counts'].get('netlabels') if 'netlabels' in d.get('counts',{}) else None}
    (out/'finish-note.json').write_text(json.dumps(note,ensure_ascii=False,indent=1),encoding='utf-8')
    print('  note ok', note['tracks'], note['vias'], note['drc_local']['score'])
except Exception as e:
    print('  note FAIL',e)
PY
done
echo "ALL DONE $(date +%H:%M:%S)" | tee -a "$LOG"
