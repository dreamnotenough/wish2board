#!/usr/bin/env python3
"""删掉重复的缝合过孔（同网、坐标距离 < --tol mil）。

每轮 `pour_fill.js` 都会按栅格重打缝合孔，但不会删旧的；多轮之后同一位置会叠出
多个孔，客户端 DRC 报 `Hole to Hole`（minDist 0.0）。本脚本按「同网 + 距离」去重，
保留记录里先出现的那一个。

用法：python tools/epcb_dedupe_vias.py cases/M/out/pcb/PCB1.epcb2 [--tol 6] [--apply]
"""
from __future__ import annotations
import argparse, json, re
from pathlib import Path

VIA_RE = re.compile(r'^\{"type":"VIA","ticket":\d+,"id":"([^"]+)"\}\|\|(\{.*\})\|?\s*$')


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("epcb")
    ap.add_argument("--tol", type=float, default=6.0)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    p = Path(args.epcb)
    lines = p.read_text(encoding="utf-8", errors="replace").splitlines(True)
    keep, seen, dropped = [], [], []
    for line in lines:
        m = VIA_RE.match(line)
        if m:
            b = json.loads(m.group(2))
            net = b.get("netName") or ""
            x, y = float(b.get("centerX") or 0), float(b.get("centerY") or 0)
            dup = any(n == net and abs(x - sx) < args.tol and abs(y - sy) < args.tol for n, sx, sy in seen)
            if dup:
                dropped.append((m.group(1), net, x, y))
                continue
            seen.append((net, x, y))
        keep.append(line)
    print(f"{p.name}: vias kept {len(seen)}, dropped {len(dropped)}")
    if dropped:
        print("  sample:", dropped[:3])
    if args.apply and dropped:
        p.write_text("".join(keep), encoding="utf-8")
        print("  applied")


if __name__ == "__main__":
    main()
