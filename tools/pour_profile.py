#!/usr/bin/env python3
"""读 tools/pour_tuning.json，把某块板的铺铜参数打印成 shell 变量赋值（repour_all.sh 用）。

    PF="$(python tools/pour_profile.py R)"; eval "$PF"
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: pour_profile.py <CASE>", file=sys.stderr)
        return 2
    c = sys.argv[1].strip().upper()
    d = json.loads((ROOT / "tools" / "pour_tuning.json").read_text(encoding="utf-8"))
    p = d.get(c) or {}
    out = []
    if p.get("clear") is not None:
        out.append(f"CLEAR={p['clear']}")
    if p.get("extra") is not None:
        out.append(f"PAD_EXTRA={p['extra']}")
    if p.get("extra_net"):
        out.append(f"PAD_EXTRA_NET={p['extra_net']}")
    if p.get("keepout"):
        out.append("STITCH_KEEPOUT='" + json.dumps(p["keepout"]) + "'")
    print(" ".join(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
