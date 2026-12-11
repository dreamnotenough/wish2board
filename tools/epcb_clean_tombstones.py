#!/usr/bin/env python3
"""删掉 .epcb2/.esch2 里 body 为空的记录（tombstone）。

客户端删对象时会留下 `{"type":"FILL","ticket":9422,"id":"..."}|||` 这种空壳；
它没有几何，但客户端 DRC 仍会把它当成一个「几何为 0 的铜块」参与校验，
于是报出 `Fill Region to SMD Pad 0.0 mil` 这类假错（Q/R/T/K/N 的残留在 2026-12-12 实测全是它）。
用法：python tools/epcb_clean_tombstones.py cases/Q/out/pcb/PCB1.epcb2 [...]
"""
from __future__ import annotations
import re
import sys
from pathlib import Path

EMPTY = re.compile(r'^\{"type":"[A-Z_]+","ticket":\d+,"id":"[^"]+"\}\|\|\|?\s*$')


def main() -> int:
    total = 0
    for arg in sys.argv[1:]:
        p = Path(arg)
        raw = p.read_text(encoding="utf-8", errors="surrogateescape")
        lines = raw.splitlines(True)
        keep, drop = [], 0
        for line in lines:
            if EMPTY.match(line.rstrip("\r\n")):
                drop += 1
                continue
            keep.append(line)
        if drop:
            p.write_text("".join(keep), encoding="utf-8", errors="surrogateescape")
        print(f"{p.parent.parent.name}: -{drop} tombstone(s), left {len(keep)} line(s)")
        total += drop
    return 0 if total >= 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
