#!/usr/bin/env bash
# 对每个案例：清空旧铺铜 → 重新铺（含缝合过孔）→ 导出 → 截图 → DRC
#
# 2026-12-11 修：上一版不校验 pour.json 的 ok，客户端断连时会打印假成功。
# 现在任何一步失败都立刻退出（FAIL FAST），并在每板结束时打印一行 STATUS。
#
# 参数（环境变量）：
#   DIRS=...              要处理的 out 目录列表
#   POUR_GRID=5           铺铜栅格 mil
#   POUR_CLEAR=16         铺铜到异网铜的净空 mil（交付口径；客户端规则 6 mil + 栅格余量）
#   POUR_THERMAL_RING=16  热焊盘环宽 mil
#   POUR_THERMAL_SPOKE=10 热焊盘辐条半宽 mil
#   STITCH_SPACING=200    缝合过孔间距 mil（交付口径；260 是早期默认，过孔数会少一半）
#   STITCH_KEEPOUT=[...]  丝印禁布矩形
#   PLANES=...            内层平面
#   SKIP_EXPORT=1         跳过导出（只铺铜+截图+DRC 的快速试验）
#   SKIP_SCREEN=1         跳过截图
#   POST=1                铺完后解码导出 + 刷新 finish-note（跑完整交付链时用）
set -u
SKILL="D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3"
CLI="D:/lceda-pro/lceda-pro.exe"
ROOT="F:/嘉立创比赛/wish2board"
run() { LCEDA_PRO_CLI="$CLI" node "$SKILL/scripts/eda.js" run --dir "$1" --file "$2" --pcb; }

die() { echo "!! FAIL($1): $2"; exit 1; }

# pour.json 必须 ok:true，且真的创建了 fill
check_ok() {
  python - "$1" <<'PY' || return 1
import json,sys
p=sys.argv[1]
d=json.load(open(p,encoding='utf-8'))
if not d.get('ok'):
    e=(d.get('error') or {})
    print('   pour not ok:', e.get('code'), e.get('message'))
    sys.exit(1)
v=d.get('value') or d
print('   pour ok: fills=%s vias=%s' % (v.get('createdFills'), v.get('vias')))
sys.exit(0)
PY
}

SP="${STITCH_SPACING:-200}"
SM="${STITCH_MARGIN:-2}"
G="${POUR_GRID:-10}"
PLANES="${PLANES:-}"
CLEAR="${POUR_CLEAR:-16}"
PE="${PAD_EXTRA:-0}"
PEN="${PAD_EXTRA_NET:-}"

# 按板调参：POUR_PROFILE=R 时读 tools/pour_tuning.json（Q/R/T 靠它才做到客户端 0 违例）
if [ -n "${POUR_PROFILE:-}" ] && [ -f "$ROOT/tools/pour_tuning.json" ]; then
  PF="$(python "$ROOT/tools/pour_profile.py" "$POUR_PROFILE")"
  [ -n "$PF" ] && eval "$PF"
  # profile 里的 PAD_EXTRA / PAD_EXTRA_NET 要在这里重新落到 PE/PEN（上面已按环境变量取过值）
  PE="${PAD_EXTRA:-0}"
  PEN="${PAD_EXTRA_NET:-}"
  echo "   profile $POUR_PROFILE: clear=$CLEAR extra=$PE extra_net=$PEN"
fi
THR="${POUR_THERMAL_RING:-10}"
THS="${POUR_THERMAL_SPOKE:-8}"
FAILED=""
for D in ${DIRS:-$ROOT/cases/A/out $ROOT/cases/B/out $ROOT/cases/D/out $ROOT/cases/E/out $ROOT/cases/K/out}; do
  [ -d "$D" ] || continue
  B=$(basename "$(dirname "$D")")
  echo "== $B (grid=$G clear=$CLEAR ring=$THR spoke=$THS stitch=$SP)"

  run "$D" "$ROOT/tools/clear_fills.js" > "$D/clear-fills.json" 2>&1
  python -c "
import json,sys
d=json.load(open(sys.argv[1],encoding='utf-8'))
sys.exit(0 if d.get('ok') else 1)
" "$D/clear-fills.json" || die "$B" "clear_fills failed — 见 $D/clear-fills.json"

  KO="${STITCH_KEEPOUT:-[]}"
  DESIGN="$(dirname "$D")/design.json"
  command -v cygpath >/dev/null 2>&1 && DESIGN="$(cygpath -w "$DESIGN" 2>/dev/null || echo "$DESIGN")"
  BW=$(python -c "import json,sys;print(json.load(open(sys.argv[1],encoding='utf-8'))['board']['width'])" "$DESIGN" 2>/dev/null || echo 2150)
  BH=$(python -c "import json,sys;print(json.load(open(sys.argv[1],encoding='utf-8'))['board']['height'])" "$DESIGN" 2>/dev/null || echo 1250)
  ARGS="{\"w\":$BW,\"h\":$BH,\"grid\":$G,\"clear\":$CLEAR,\"thermalRing\":$THR,\"thermalSpoke\":$THS,\"padExtra\":$PE,\"padExtraNetRaw\":\"$PEN\",\"keepout\":$KO,\"stitch\":{\"spacing\":$SP,\"drill\":12,\"diameter\":24,\"margin\":$SM,\"keepout\":$KO}}"
  cat > "$D/run_pour.js" <<JS
const __ARGS = $ARGS;
JS
  cat "$ROOT/tools/pour_fill.js" >> "$D/run_pour.js"
  run "$D" "$D/run_pour.js" > "$D/pour.json" 2>&1
  rm -f "$D/run_pour.js"
  check_ok "$D/pour.json" || die "$B" "铺铜失败，停止批量（见 $D/pour.json）"

  if [ -n "$PLANES" ]; then
    cat > "$D/run_planes.js" <<JS
const __ARGS = {"w":$BW,"h":$BH,"grid":$G,"clear":12,"planes":$PLANES};
JS
    cat "$ROOT/tools/pour_fill.js" >> "$D/run_planes.js"
    run "$D" "$D/run_planes.js" > "$D/pour-planes.json" 2>&1
    rm -f "$D/run_planes.js"
    check_ok "$D/pour-planes.json" || die "$B" "内层平面铺铜失败"
  fi

  if [ -z "${SKIP_EXPORT:-}" ]; then
    run "$D" "$ROOT/agent/tools/export.js" > "$D/export.json" 2>&1
    python -c "
import json,sys
d=json.load(open(sys.argv[1],encoding='utf-8'))
sys.exit(0 if d.get('ok') else 1)
" "$D/export.json" || die "$B" "导出失败（见 $D/export.json）"
  fi

  if [ -z "${SKIP_SCREEN:-}" ]; then
    # 截图落点随 skill 版本变化：先清掉两种可能路径，再按实际生成的位置取
    rm -f "$D/shots/pcb.png" "$D/shots/pcb/pcb.png"
    LCEDA_PRO_CLI="$CLI" node "$SKILL/scripts/eda.js" screenshot --dir "$D" --out "$D/shots" --doc pcb > "$D/screenshot.json" 2>&1
    SHOT=""
    [ -f "$D/shots/pcb.png" ] && SHOT="$D/shots/pcb.png"
    [ -z "$SHOT" ] && [ -f "$D/shots/pcb/pcb.png" ] && SHOT="$D/shots/pcb/pcb.png"
    [ -n "$SHOT" ] || die "$B" "截图没生成（见 $D/screenshot.json）"
    cp "$SHOT" "$D/pcb.png"
  fi

  node "$SKILL/scripts/drc.js" --dir "$D" --clearance 4 > "$D/drc.json" 2>&1
  ERR=$(python -c "
import json,sys,re
t=open(sys.argv[1],encoding='utf-8',errors='replace').read()
m=re.findall(r'([0-9]+) error', t)
print(m[0] if m else '?')
" "$D/drc.json")
  # 删墓碑：客户端删 fill/via 会留空壳记录，既胀文件也会被 DRC 当 0 尺寸铜块
  python "$ROOT/tools/epcb_clean_tombstones.py" "$D/pcb/PCB1.epcb2" >/dev/null 2>&1 || true

  if [ -n "${POST:-}" ]; then
    python "$ROOT/tools/decode_export.py" "$D" >/dev/null 2>&1 || echo "   (decode_export 跳过)"
    python "$ROOT/tools/refresh_stats.py" "$B" >/dev/null 2>&1 || echo "   (refresh_stats 跳过)"
  fi
  echo "   STATUS $B pour=ok drc_error=$ERR"
  case "$ERR" in 0) ;; *) FAILED="$FAILED $B($ERR)";; esac
done

if [ -n "$FAILED" ]; then
  echo "!! 有板 DRC 非 0：$FAILED"
  exit 2
fi
echo "== 全部完成"
