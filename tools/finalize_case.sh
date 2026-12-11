#!/usr/bin/env bash
# 一块板的完整收尾：铺铜（可按板调参）→ 客户端 DRC → 自动收线宽 → 再验 → 导出/统计
#
#   bash tools/finalize_case.sh R            # 有 pour_tuning.json 的板自动用 profile
#   SKIP_FIX=1 bash tools/finalize_case.sh A # 只重铺+验，不收线宽
#
# 退出码：0 = 客户端 0 违例；1 = 仍有违例（打印条数）；2 = 铺铜/导出失败
#
# ⚠️ 已交付的板**不要**用它重跑：铺铜几何不是参数决定的（见 PROGRESS §3.37），
#    R 重铺后是 3 条、客户端 fix 也收不到 0；交付的 .epcb2 才是 0 违例那一份。
set -u
C="${1:?usage: finalize_case.sh <CASE>}"
ROOT="F:/嘉立创比赛/wish2board"
D="$ROOT/cases/$C/out"
[ -d "$D" ] || { echo "!! no such case: $D"; exit 2; }

echo "== [$C] 1/4 铺铜"
DIRS="$D" POUR_PROFILE="$C" POST=1 bash "$ROOT/tools/repour_all.sh" || exit 2

echo "== [$C] 2/4 客户端 DRC"
python "$ROOT/tools/client_drc.py" "$C" >/dev/null 2>&1 || true
cnt_client() {
  python - "$D" <<'PY'
import json,sys
from pathlib import Path
d=json.loads((Path(sys.argv[1])/"drc-client.json").read_text(encoding="utf-8"))
e=d.get("errors") or []
print(len(e))
PY
}
N="$(cnt_client)"
echo "   client errors: $N"
[ "$N" = "0" ] && RC=0 || RC=1

if [ "$RC" -ne 0 ] && [ -z "${SKIP_FIX:-}" ]; then
  echo "== [$C] 3/4 收线宽（--no-via-delete，最多 3 轮）"
  python "$ROOT/tools/client_drc_fix.py" "$C" --passes 3 --no-via-delete || true
  python "$ROOT/tools/client_drc.py" "$C" >/dev/null 2>&1 || true
  N="$(cnt_client)"
  echo "   client errors after fix: $N"
  [ "$N" = "0" ] && RC=0 || RC=1
fi

echo "== [$C] 4/4 统计"
python "$ROOT/tools/refresh_stats.py" "$C" | tail -1
[ "$RC" -eq 0 ] && echo "== [$C] OK (0 client violations)" || echo "== [$C] 仍有违例，见 $D/drc-client.json"
exit "$RC"
