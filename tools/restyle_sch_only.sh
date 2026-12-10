#!/bin/bash
# 只重排原理图：在临时目录重新 build，取出新的 sch/ 与 .eprj3 里的 sch 条目，
# 合并回已验收的 out（PCB/布线/铺铜/制造文件原样保留），再截图。
# 用法: bash tools/restyle_sch_only.sh [板号...]   默认 11 块
set -u
cd "$(dirname "$0")/.." || exit 1
ROOT=$(pwd)
SK="D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts"
export LCEDA_PRO_CLI="D:/lceda-pro/lceda-pro.exe"
T="${TEMP:-/tmp}/schonly"; mkdir -p "$T"
LOG="$T/restyle_sch.log"
BOARDS=("$@")
if [ ${#BOARDS[@]} -eq 0 ]; then BOARDS=(B D E K L M N P Q R T); fi

for b in "${BOARDS[@]}"; do
  echo "=== $b $(date +%H:%M:%S)" | tee -a "$LOG"
  W="$T/$b"; rm -rf "$W"
  build=$(timeout 900 node "$SK/build.js" --design "cases/$b/design.json" --dir "$W" \
            --report "$W/build.json" --force --allow-drc --allow-lint 2>&1)
  if ! echo "$build" | grep -q "netcheck: OK"; then
    echo "  BUILD-FAIL" | tee -a "$LOG"; continue
  fi

  python - "$b" "$W" <<'PY' 2>&1 | tee -a "$LOG"
import pathlib, sys, shutil
b, W = sys.argv[1], pathlib.Path(sys.argv[2])
out = pathlib.Path(f'cases/{b}/out')
src = W/'sch'
if not src.is_dir():
    print('  no sch dir'); raise SystemExit
if (out/'sch').exists(): shutil.rmtree(out/'sch')
shutil.copytree(src, out/'sch')
print('  sch replaced (%d files); eprj3 为 JSON 清单(无内嵌 sch)，无需合并' % len(list(src.rglob('*'))))
PY

  shot="$T/$b-shot"; rm -rf "$shot"
  timeout 400 node "$SK/eda.js" screenshot --dir "cases/$b/out" --out "$(cygpath -w "$shot" 2>/dev/null || echo "$shot")" --doc sch >/dev/null 2>&1
  if [ -f "$shot/P1.png" ]; then cp "$shot/P1.png" "cases/$b/out/sch.png"; echo "  sch.png ok" | tee -a "$LOG"; else echo "  sch shot FAIL" | tee -a "$LOG"; fi
done
echo "ALL DONE $(date +%H:%M:%S)" | tee -a "$LOG"
