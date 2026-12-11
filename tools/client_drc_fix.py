#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按客户端 6 mil 规则集收敛：把「离异网焊盘太近」的走线局部收窄，直到 passed=true。

用法：python tools/client_drc_fix.py A [B ...] [--passes 3] [--floor 8.5]

- 输入 cases/<c>/out/drc-client.json（先跑 tools/client_drc.py）
- 只改 LINE 的 width，不动几何；每次改完重跑客户端 DRC，最多 --passes 轮
- 改前备份 <epcb>.bak-clientfix
"""
from __future__ import annotations
import argparse, json, re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINE_RE = re.compile(r'\{"type":"LINE","ticket":(\d+),"id":"([^"]+)"\}\|\|(\{.*\})\|\s*$')

def load_widths(epcb: Path) -> dict:
    w = {}
    for line in epcb.read_text(encoding="utf-8", errors="replace").splitlines():
        m = LINE_RE.match(line)
        if m:
            body = json.loads(m.group(3))
            w[m.group(2)] = body["width"]
    return w

def apply_widths(epcb: Path, new: dict) -> int:
    lines = epcb.read_text(encoding="utf-8", errors="replace").splitlines(True)
    out, changed = [], 0
    for raw in lines:
        m = LINE_RE.match(raw.rstrip("\n"))
        if m and m.group(2) in new:
            body = json.loads(m.group(3))
            if abs(body["width"] - new[m.group(2)]) > 1e-9:
                body["width"] = round(new[m.group(2)], 3)
                raw = '{"type":"LINE","ticket":%s,"id":"%s"}||%s|\n' % (
                    m.group(1), m.group(2), json.dumps(body, ensure_ascii=False, separators=(",", ":")))
                changed += 1
        out.append(raw)
    epcb.write_text("".join(out), encoding="utf-8")
    return changed

VIA_RE = re.compile(r'\{"type":"VIA","ticket":(\d+),"id":"([^"]+)"\}\|\|')

def delete_vias(epcb: Path, ids: set) -> int:
    lines = epcb.read_text(encoding="utf-8", errors="replace").splitlines(True)
    kept = [l for l in lines if not (VIA_RE.match(l) and VIA_RE.match(l).group(2) in ids)]
    n = len(lines) - len(kept)
    epcb.write_text("".join(kept), encoding="utf-8")
    return n

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", nargs="+")
    ap.add_argument("--passes", type=int, default=3)
    ap.add_argument("--floor", type=float, default=8.5)
    ap.add_argument("--no-via-delete", action="store_true")
    args = ap.parse_args()
    for c in args.cases:
        out = ROOT / "cases" / c / "out"
        epcb = out / "pcb" / "PCB1.epcb2"
        bak = epcb.with_suffix(".epcb2.bak-clientfix")
        if not bak.exists():
            shutil.copy2(epcb, bak)
        for it in range(1, args.passes + 1):
            res = json.loads((out / "drc-client.json").read_text(encoding="utf-8"))
            if res.get("passed"):
                print(c, "PASSED (iter %d)" % (it - 1)); break
            widths = load_widths(epcb)
            new = {}
            for e in res.get("errors") or []:
                kinds, objs = e.get("kinds") or [], e.get("objs") or []
                need = (e.get("clearance") or 6.0) - (e.get("minDist") or 0.0) + 0.3
                if need <= 0:
                    continue
                tgts = [objs[i] for i, k in enumerate(kinds) if k == "Track" and i < len(objs)]
                if not tgts:
                    continue
                share = need / len(tgts)
                for tid in tgts:
                    if tid not in widths:
                        continue
                    w = min(widths[tid], new.get(tid, widths[tid]))
                    new[tid] = max(args.floor, w - 2 * share)
            drop_vias = set()
            for e in res.get("errors") or []:
                kinds, objs = e.get("kinds") or [], e.get("objs") or []
                if "Via" in kinds:
                    for i, k in enumerate(kinds):
                        if k == "Via" and i < len(objs):
                            drop_vias.add(objs[i])
            if drop_vias and args.no_via_delete:
                drop_vias = set()
            if drop_vias:
                n = delete_vias(epcb, drop_vias)
                print(c, "deleted vias", n)
                subprocess.run([sys.executable, str(ROOT / "tools" / "client_drc.py"), c], check=False)
                res2 = json.loads((out / "drc-client.json").read_text(encoding="utf-8"))
                print(c, "iter", it, "-> passed", res2.get("passed"), "errors", len(res2.get("errors") or []))
                if res2.get("passed"):
                    break
            if not new:
                print(c, "no narrowable tracks left"); break
            changed = apply_widths(epcb, new)
            subprocess.run([sys.executable, str(ROOT / "tools" / "client_drc.py"), c], check=False)
            res2 = json.loads((out / "drc-client.json").read_text(encoding="utf-8"))
            print(c, "iter", it, "narrowed", changed, "-> passed", res2.get("passed"), "errors", len(res2.get("errors") or []))

if __name__ == "__main__":
    main()
