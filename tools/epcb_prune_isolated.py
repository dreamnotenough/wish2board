#!/usr/bin/env python3
"""按客户端 DRC 的「单对象」错误（孤岛 Fill / Via）从 .epcb2 里删掉对应记录。

用法：python tools/epcb_prune_isolated.py K N
"""
from __future__ import annotations
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = "D:/lceda-pro/lceda-pro.exe"
SKILL = Path("D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3")


def probe(c: str):
    r = subprocess.run(["node", str(SKILL / "scripts/eda.js"), "run",
                        "--dir", str(ROOT / "cases" / c / "out"),
                        "--file", str(ROOT / "tools/probe_isolated_ids.js"), "--pcb"],
                       capture_output=True, text=True, env=dict(**__import__("os").environ, LCEDA_PRO_CLI=CLI), timeout=300)
    t = r.stdout + r.stderr
    i, j = t.find("{"), t.rfind("}")
    if i < 0:
        return []
    return (json.loads(t[i:j + 1]).get("value") or [])


def main() -> int:
    for c in sys.argv[1:]:
        items = probe(c)
        want = {(x["t"], x["id"]) for x in items if x.get("id")}
        if not want:
            print(c, "no isolated objects"); continue
        pcb = ROOT / "cases" / c / "out" / "pcb" / "PCB1.epcb2"
        lines = pcb.read_text(encoding="utf-8", errors="replace").splitlines()
        keep, removed = [], 0
        for l in lines:
            hit = False
            for t, oid in want:
                if f'"id":"{oid}"' in l:
                    hit = True; break
            if hit:
                removed += 1
            else:
                keep.append(l)
        if removed:
            pcb.write_text("\n".join(keep) + "\n", encoding="utf-8")
        print(c, "want", len(want), "removed", removed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
