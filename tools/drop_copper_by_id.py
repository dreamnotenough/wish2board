#!/usr/bin/env python3
"""按记录 id 删除 .epcb2 里的填充/过孔（用于清理孤岛铜与冗余孔）。

用法：python tools/drop_copper_by_id.py --dir cases/K/out --ids e354,e111 --apply
只删 FILL / VIA 记录，其他记录原样保留。
"""
from __future__ import annotations
import argparse
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--ids", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()

    ids = {s.strip() for s in a.ids.split(",") if s.strip()}
    path = next((Path(a.dir) / "pcb").glob("*.epcb2"))
    raw = path.read_text(encoding="utf-8", errors="replace")
    eol = "\r\n" if "\r\n" in raw else "\n"
    out, dropped, seen = [], [], set()
    for ln in raw.splitlines():
        if "||" in ln:
            head = ln.split("||", 1)[0]
            if head.startswith('{"type":"FILL"') or head.startswith('{"type":"VIA"'):
                for i in ids:
                    if f'"id":"{i}"' in head:
                        dropped.append(i)
                        seen.add(i)
                        break
                else:
                    out.append(ln)
                continue
        out.append(ln)
    missing = sorted(ids - seen)
    print({"dropped": dropped, "missing": missing, "lines_before": len(raw.splitlines()), "lines_after": len(out)})
    if a.apply:
        path.write_text(eol.join(out) + eol, encoding="utf-8", newline="")
        print("wrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
