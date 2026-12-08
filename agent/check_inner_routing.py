#!/usr/bin/env python3
"""内层平面不应有走线：读 tools/inner_lines.js 的输出并判定。

用法：
  python agent/check_inner_routing.py --json cases/D/out/inner-routing.json
退出码 1 表示内层有走线（会把平面切碎）。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", required=True, help="inner_lines.js 的输出（含 value 或裸对象）")
    args = ap.parse_args()
    raw = json.loads(Path(args.json).read_text(encoding="utf-8"))
    data = raw.get("value", raw)
    segs = int(data.get("innerSegments") or 0)
    mil = float(data.get("innerLengthMil") or 0)
    layers = ", ".join(f"L{k}:{v['segments']} 段" for k, v in (data.get("byLayer") or {}).items())
    if segs == 0:
        print(f"PASS 内层无走线（平面层保持整片）")
        return 0
    print(f"FAIL 内层有 {segs} 段走线、合计 {mil:.0f} mil（{mil*0.0254:.0f} mm）：{layers}")
    print("      平面层被走线切碎会切断回流路径；DRC 不会报，但电源完整性受损。")
    print("      修法：布线前把平面层设为不可布线，或布线后把这些线段重导到 L1/L2 再跑 DRC。")
    return 1


if __name__ == "__main__":
    sys.exit(main())
