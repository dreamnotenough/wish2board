#!/usr/bin/env bash
# 用法：tools/export.sh <sessionId> <输出目录> [工程显示名]
# 说明：编辑器里能算不能写盘（saveFile 会弹对话框），所以把 base64 拉回来，由 shell 落盘。
set -euo pipefail
SESSION="${1:?sessionId}"
OUT="${2:?out dir}"
NAME="${3:-wishboard}"
LCDA="${LCDA:-D:/lceda-pro/lceda-pro.exe}"
mkdir -p "$OUT"

"$LCDA" invoke --session "$SESSION" \
  --code-file "$(dirname "$0")/export.js" \
  --args "{\"gerberName\":\"${NAME}_gerber\",\"bomName\":\"${NAME}_bom\",\"bomType\":\"xlsx\"}" \
  > "$OUT/export.json" 2>&1

python - "$OUT" <<'PY'
import base64, json, sys
from pathlib import Path
out = Path(sys.argv[1])
raw = (out / "export.json").read_text(encoding="utf-8", errors="replace")
d, _ = json.JSONDecoder().raw_decode(raw[raw.find("{"):])
if not d.get("ok"):
    print("导出失败：", json.dumps(d.get("error"), ensure_ascii=False))
    sys.exit(1)
v = d["value"]
(Path(out) / "gerber.zip").write_bytes(base64.b64decode(v["gerber"]["b64"]))
(Path(out) / "bom.xlsx").write_bytes(base64.b64decode(v["bom"]["b64"]))
for s in v["steps"]:
    print(s)
print("gerber.zip", v["gerber"]["size"], "bytes; bom.xlsx", v["bom"]["size"], "bytes")
PY
