#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""交付目录验收：逐板核对 F:/嘉立创比赛/PCB工程/<id>_* 是否齐全且与仓库一致。

检查项：.eprj3 / pcb/*.epcb2 / sch/**/*.esch2 / Gerber.zip / BOM.xlsx / PCB.png / 原理图.png，
并比对 pcb 与 sch 的 sha256 是否与 cases/<id>/out 里的一致；数据.json 的客户端 DRC 数一并打印。

用法：python tools/check_delivery.py [A B ...]   # 不给就是 30 块
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parents[1]
DST = Path(r"F:/嘉立创比赛/PCB工程")
CASES = list("ABDEKNLMPRQFGHIJOSUVWXYZT") + ["AA","AB","AC","AD","AE"]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check(c: str) -> tuple[bool, str]:
    cands = [p for p in DST.glob(f"{c}_*") if p.is_dir()]
    if not cands:
        return False, "交付目录不存在"
    d, src = cands[0], ROOT / "cases" / c / "out"
    pcbs, rp = list((d / "pcb").glob("*.epcb2")), list((src / "pcb").glob("*.epcb2"))
    schs, rsch = list((d / "sch").rglob("*.esch2")), list((src / "sch").rglob("*.esch2"))
    need = {
        ".eprj3": any(d.glob("*.eprj3")),
        "pcb": bool(pcbs),
        "sch": bool(schs),
        "Gerber": any(d.glob("*gerber.zip")),
        "BOM": any(d.glob("*bom.xlsx")),
        "PCB.png": (d / "PCB.png").exists(),
        "原理图.png": (d / "原理图.png").exists(),
    }
    missing = [k for k, v in need.items() if not v]
    if missing:
        return False, "缺 " + ",".join(missing)
    if not (pcbs and rp and schs and rsch):
        return False, "仓库/交付里没有 pcb 或 sch"
    if sha(pcbs[0]) != sha(rp[0]):
        return False, "pcb 与仓库不一致（未重同步）"
    if sha(schs[0]) != sha(rsch[0]):
        return False, "sch 与仓库不一致（未重同步）"
    for suffix in ("gerber.zip","bom.xlsx","cpl.xlsx"):
        a,b = list(d.glob("*"+suffix)),list((src/"manufacture").glob("*"+suffix))
        if len(a)!=1 or len(b)!=1 or sha(a[0])!=sha(b[0]):
            return False, f"{suffix} 缺失、重复或与仓库版本不一致"
    for img, ref in (("原理图.png", src / "sch.png"), ("PCB.png", src / "pcb.png")):
        f = d / img
        if ref.exists() and f.exists() and sha(f) != sha(ref):
            return False, f"{img} 与仓库渲染不一致（未重同步）"
    datas = json.loads((d / "数据.json").read_text(encoding="utf-8")) if (d / "数据.json").exists() else {}
    nerr = len((datas.get("drc") or {}).get("errors") or [])
    return True, f"client_err={nerr} tracks={datas.get('tracks')} vias={datas.get('vias')}"


def main() -> int:
    cases = sys.argv[1:] or CASES
    bad = 0
    for c in cases:
        ok, msg = check(c)
        bad += 0 if ok else 1
        print(f"{c} {'OK ' if ok else 'BAD'} {msg}")
    # 多层板额外校验内层平面（D 4 层、E 6 层）
    multi = [c for c in cases if c in ("D", "E")]
    if multi:
        from check_inner_planes import check as check_inner
        for c in multi:
            ok, msg = check_inner(c)
            bad += 0 if ok else 1
            print(f"{c} {'OK ' if ok else 'BAD'} 内层平面：{msg}")
    print("ALL OK" if bad == 0 else f"{bad} 块不通过")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
