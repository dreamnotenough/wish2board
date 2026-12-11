#!/usr/bin/env bash
# 把电源网络加宽到 24 mil（用户板规格 24–40 mil 的下沿），再收敛净空、重铺、导出、截图、DRC。
# 用法: bash tools/widen_power_24.sh B D E K L M N P Q R T
set -u
ROOT="F:/嘉立创比赛/wish2board"
TMP="${TMP:-/tmp}"
for B in "$@"; do
  D="$ROOT/cases/$B/out"
  [ -d "$D" ] || { echo "== $B no dir"; continue; }
  node "$ROOT/tools/epcb_pads.js" --epcb "$D/pcb/PCB1.epcb2" --out "$TMP/${B}_pads.json" >/dev/null || { echo "!! $B pads fail"; continue; }
  python "$ROOT/tools/widen_traces.py" --epcb "$D/pcb/PCB1.epcb2" --pads-json "$TMP/${B}_pads.json" --target 24 --apply > "$D/widen.json" 2>&1 || { echo "!! $B widen fail"; continue; }
  python "$ROOT/tools/fit_traces.py" --epcb "$D/pcb/PCB1.epcb2" --pads-json "$TMP/${B}_pads.json" --min-w 10 --apply > "$D/fit.json" 2>&1 || { echo "!! $B fit fail"; continue; }
  DIRS="$D" STITCH_SPACING=200 bash "$ROOT/tools/repour_all.sh" 2>&1 | grep -E "STATUS|!!" | sed "s/^/== /"
done
