#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 cases/<B>/out/export.json 里的 base64 解成 manufacture/ 下的交付文件。

用法： python tools/decode_export.py A B D ...   （不给参数 = 12 块全做）
产物： cases/<B>/out/manufacture/wishboard-<B>_{gerber.zip,bom.xlsx,cpl.xlsx}
"""
from __future__ import annotations

import base64
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALL = "A B D E K L M N P Q R T".split()
KIND = {"gerber": "gerber.zip", "bom": "bom.xlsx", "cpl": "cpl.xlsx"}


def decode(letter: str) -> dict:
    src = ROOT / "cases" / letter / "out" / "export.json"
    raw = src.read_text(encoding="utf-8", errors="replace")
    d, _ = json.JSONDecoder().raw_decode(raw[raw.find("{"):])
    if not d.get("ok"):
        return {"ok": False, "error": d.get("error")}
    v = d["value"]
    man = src.parent / "manufacture"
    man.mkdir(exist_ok=True)
    out = {}
    for k, suffix in KIND.items():
        item = v.get(k)
        if not item:
            out[k] = None
            continue
        payload = base64.b64decode(item["b64"])
        dst = man / f"wishboard-{letter}_{suffix}"
        dst.write_bytes(payload)
        out[k] = dst.stat().st_size
    return {"ok": True, "sizes": out}


def main() -> None:
    boards = sys.argv[1:] or ALL
    for b in boards:
        try:
            r = decode(b)
        except Exception as exc:  # noqa: BLE001
            r = {"ok": False, "error": repr(exc)}
        print(b, r)


if __name__ == "__main__":
    main()
