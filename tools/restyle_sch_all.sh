#!/bin/bash
# 全 12 板重排原理图（红虚线分区框 + 图签）并重建：build → route → pour → export → 截图。
# 用法：bash tools/restyle_sch_all.sh [板号...]；缺省全部。
set -u
cd "$(dirname "$0")/.."
SK="D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts"
export LCEDA_PRO_CLI="D:/lceda-pro/lceda-pro.exe"
BOARDS=${*:-A B D E K L M N P Q R T}
for b in $BOARDS; do
  echo "=== $b $(date +%H:%M:%S)"
  rm -rf "cases/$b/out"
  timeout 900 node "$SK/build.js" --design "cases/$b/design.json" --dir "cases/$b/out" --report "cases/$b/out/build.json" --force --allow-drc --allow-lint 2>&1 | grep -E "netcheck|build finished" | tail -2
  ok=0
  for i in 1 2 3; do
    timeout 900 node "$SK/eda.js" route --dir "cases/$b/out" > "cases/$b/out/route.json" 2>&1
    node "$SK/drc.js" --dir "cases/$b/out" --clearance 4 --json > "cases/$b/out/drc.json" 2>/dev/null
    E=$(python -c "import json,pathlib
try: print(json.loads(pathlib.Path('cases/$b/out/drc.json').read_text(encoding='utf-8')).get('errors'))
except Exception: print(-1)")
    echo "  try$i errors=$E"
    if [ "$E" = "0" ]; then ok=1; break; fi
    sleep 5
  done
  if [ "$ok" != "1" ]; then echo "  ROUTE FAILED $b"; continue; fi
  DIRS="cases/$b/out" STITCH_SPACING=120 bash tools/repour_all.sh 2>&1 | tail -1
  timeout 900 node "$SK/eda.js" run --dir "cases/$b/out" --file "$PWD/agent/tools/export.js" --pcb > "cases/$b/out/export.json" 2>&1
  python - "$b" <<'PYEOF'
import json, base64, pathlib, sys
b = sys.argv[1]
try:
    v = json.loads(pathlib.Path(f'cases/{b}/out/export.json').read_text(encoding='utf-8')).get('value') or {}
    m = pathlib.Path(f'cases/{b}/out/manufacture'); m.mkdir(exist_ok=True)
    g = base64.b64decode(v['gerber']['b64']); (m / f'{b}_gerber.zip').write_bytes(g)
    bo = base64.b64decode(v['bom']['b64']); (m / f'{b}_bom.xlsx').write_bytes(bo)
    print('  export ok', len(g), len(bo))
except Exception as e:
    print('  export FAIL', e)
PYEOF
  T="/c/Users/ASUS/AppData/Local/Temp/rs_$b"; rm -rf "$T"
  timeout 400 node "$SK/eda.js" screenshot --dir "cases/$b/out" --out "$(cygpath -w "$T")" --doc sch >/dev/null 2>&1
  timeout 400 node "$SK/eda.js" screenshot --dir "cases/$b/out" --out "$(cygpath -w "$T")" --doc pcb >/dev/null 2>&1
  [ -f "$T/P1.png" ] && cp "$T/P1.png" "cases/$b/out/sch.png"
  [ -f "$T/pcb.png" ] && cp "$T/pcb.png" "cases/$b/out/pcb.png"
  echo "  images: $(ls -1 "cases/$b/out/sch.png" "cases/$b/out/pcb.png" 2>/dev/null | wc -l)"
done
echo "ALL DONE $(date +%H:%M:%S)"
