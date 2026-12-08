#!/usr/bin/env python3
"""把 design.json 的器件清单转成 tools/library_check.js 需要的 --args JSON。

用法：python tools/lib_check_args.py cases/A/design.json > "$TEMP/libcheck_args.json"
"""
import json
import sys

design = json.load(open(sys.argv[1], encoding="utf-8"))
parts = []
for p in design.get("parts", []):
    lr = p.get("libraryRef")
    lr_name = lr if isinstance(lr, str) else (lr or {}).get("name")
    fp = p.get("footprint")
    authored = isinstance(fp, dict) and bool(fp.get("pads"))
    fp_name = fp if isinstance(fp, str) else (fp or {}).get("name")
    parts.append({
        "id": p["id"],
        "value": p.get("value") or p.get("name") or "",
        "ic": p.get("ic") or lr_name,
        "footprint": None if authored else fp_name,
        "authored": authored,
    })
print(json.dumps({"parts": parts}, ensure_ascii=False))
