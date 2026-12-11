#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给没有 contract.json 的案例，从 design.json 生成一份诚实的契约文件。

    python tools/gen_contract.py K L M N P Q R T

不伪造 LLM 痕迹：`model` 写 `hand-authored (design.json)`，`trace` 为空；
字段（名称/层数/频率/板尺寸/分块/器件数）全部取自 design.json。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build(cid: str) -> dict:
    d = json.loads((ROOT / "cases" / cid / "design.json").read_text(encoding="utf-8"))
    b = d.get("board") or {}
    blocks = [x.get("name") or x.get("id") for x in (d.get("blocks") or [])]
    wish = ""
    w = ROOT / "cases" / cid / "wish.md"
    if w.exists():
        wish = w.read_text(encoding="utf-8").strip()
    return {
        "wish": wish,
        "model": "hand-authored (design.json)",
        "trace": [],
        "contract": {
            "name": d.get("name") or cid,
            "summary": f"{b.get('w','?')}x{b.get('h','?')} mil，{d.get('pcb',{}).get('layers','?')} 层，{len(d.get('parts') or [])} 个器件",
            "blocks": blocks,
            "outputs": [],
            "frequency_hz": d.get("frequency_hz"),
            "max_size_mm": [round(b.get("w", 0) / 39.37, 1), round(b.get("h", 0) / 39.37, 1)] if b.get("w") else None,
            "budget_cny": None,
            "layers": (d.get("pcb") or {}).get("layers"),
            "lock": [],
            "changes": [],
        },
    }


def main() -> int:
    made = []
    for cid in sys.argv[1:]:
        p = ROOT / "cases" / cid / "contract.json"
        if p.exists():
            print(f"{cid}: 已有 contract.json，跳过")
            continue
        p.write_text(json.dumps(build(cid), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        made.append(cid)
    print("generated:", ", ".join(made) or "—")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
