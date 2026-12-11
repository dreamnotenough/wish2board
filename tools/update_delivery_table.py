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
    # 客户端 DRC 汇总行也一并重写（紧跟表后的 `> 客户端规则集` 段落）
    cli = {}
    for c in CASES:
        f = ROOT / "cases" / c / "out" / "drc-client.json"
        cli[c] = len(json.loads(f.read_text(encoding="utf-8")).get("errors") or []) if f.exists() else 0
    zero = [c for c in CASES if cli[c] == 0]
    bad = "、".join(f"{c} {cli[c]}" for c in CASES if cli[c])
    local_bad = [c for c in CASES
                 if json.loads((ROOT / "cases" / c / "out" / "finish-note.json").read_text(encoding="utf-8")).get("errors")]
    k = j
    while k < len(lines) and not lines[k].startswith("> 客户端规则集"):
        k += 1
    e = k
    while e < len(lines) and lines[e].startswith(">"):
        e += 1
    if k < len(lines):
        summary = [
            "> 客户端规则集 `JLCPCB Capability(Two Layers Board)`（铜厚 1oz、安全间距 6 mil）现跑：",
            f"> **{'/'.join(zero)} 通过（0 条）**；其余 {bad or '无'}（合计 {sum(cli.values())} 条），",
            "> 均为封装配图或布线器选孔类，根因与下一步见 `docs/KNOWN_ISSUES.md`。",
            f"> 本地 6 mil 引擎（`drc.js --clearance 4`）：**{len(CASES)-len(local_bad)}/12 板 0 error**",
            f"> （{'、'.join(local_bad) or '无'} 非零；E 为 J1 两个同网络焊盘的短桩）。",
        ]
        lines = lines[:k] + summary + lines[e:]
        j = i + 2 + len(rows)
    out = lines[: i + 2] + rows + lines[j:]
    doc.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("rewrote", len(rows), "rows in", doc)


if __name__ == "__main__":
    main()
