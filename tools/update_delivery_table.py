#!/usr/bin/env python3
"""用 cases/<c>/out/finish-note.json 的现数重写 docs/DELIVERY.md 的 §2 表。

只替换表头 `| 板 | 层 | 器件 | 布线 | 过孔 | 铜块 | Gerber 字节 |` 到紧随的最后一个数据行，
其余文字保持不动；跑完把用了哪些数据源打印出来，便于核对。
"""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = ["A", "B", "D", "E", "K", "L", "M", "N", "P", "Q", "R", "T"]
HEAD = "| 板 | 层 | 器件 | 布线 | 过孔 | 铜块 | Gerber 字节 |"


def main() -> None:
    doc = ROOT / "docs" / "DELIVERY.md"
    lines = doc.read_text(encoding="utf-8").splitlines()
    i = lines.index(HEAD)
    j = i + 2
    while j < len(lines) and lines[j].startswith("|"):
        j += 1
    rows = []
    for c in CASES:
        note = json.loads((ROOT / "cases" / c / "out" / "finish-note.json").read_text(encoding="utf-8"))
        rows.append(
            "| {} | {} | {} | {} | {} | {} | {:,.0f} |".format(
                c,
                note.get("layers", "-"),
                note.get("components", "-"),
                note.get("tracks", "-"),
                note.get("vias", "-"),
                note.get("fills", "-"),
                note.get("gerber_bytes", 0),
            )
        )
        print(c, note.get("tracks"), note.get("vias"), note.get("fills"), note.get("gerber_bytes"))
    out = lines[: i + 2] + rows + lines[j:]
    doc.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("rewrote", len(rows), "rows in", doc)


if __name__ == "__main__":
    main()
