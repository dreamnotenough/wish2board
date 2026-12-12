#!/usr/bin/env python3
"""把「锐角拐点」上的短线起点挪到主干上，把 <45° 夹角改成 90°。

用法：python tools/fix_acute_bends.py M
做法：匹配 (x0,y0)->(x1,y1) 的 LINE 记录，把 startX/startY 改成新点；
      只改文本里那一条记录，其余字节不动（不经过客户端，避免网绑问题）。
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# 每个案例：[(旧起点, 旧终点, 新起点)]
# (旧起点, 旧终点) -> 新起点；END_FIXES: (旧起点, 旧终点) -> 新终点
FIXES = {
    "M": [
        ((952.0, 687.0), (957.0, 477.0), (900.0, 687.0)),
        ((2812.0, 687.0), (2817.0, 592.0), (2750.0, 687.0)),
    ]
}
# 斜线收口 37° -> 45°：把斜线终点从拐角挪到主干上 5 mil（保持 20:20）
END_FIXES = {
    "M": [
        ((967.0, 667.0), (952.0, 687.0), (947.0, 687.0)),
        ((2827.0, 667.0), (2812.0, 687.0), (2807.0, 687.0)),
    ]
}


def main() -> int:
    case = sys.argv[1] if len(sys.argv) > 1 else "M"
    p = ROOT / "cases" / case / "out" / "pcb" / "PCB1.epcb2"
    lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    done = 0
    for idx, line in enumerate(lines):
        if '"type":"LINE"' not in line or "||" not in line:
            continue
        head, body = line.split("||", 1)
        tail = body[len(body.rstrip("|")):]
        body_core = body.rstrip("|")
        if not body_core.strip():
            continue
        try:
            d = json.loads(body_core)
        except Exception:
            continue
        for (ox, oy), (ex, ey), (nx, ny) in END_FIXES.get(case, []):
            if abs(d["startX"] - ox) < 1.5 and abs(d["startY"] - oy) < 1.5 \
               and abs(d["endX"] - ex) < 1.5 and abs(d["endY"] - ey) < 1.5:
                d["endX"], d["endY"] = nx, ny
                lines[idx] = head + "||" + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + tail
                done += 1
        for (ox, oy), (ex, ey), (nx, ny) in FIXES.get(case, []):
            if abs(d["startX"] - ox) < 1.5 and abs(d["startY"] - oy) < 1.5 \
               and abs(d["endX"] - ex) < 1.5 and abs(d["endY"] - ey) < 1.5:
                d["startX"], d["startY"] = nx, ny
                lines[idx] = head + "||" + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + tail
                done += 1
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{case}: 改了 {done} 条 LINE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
