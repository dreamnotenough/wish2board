#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""交付目录验收：逐板核对 项目同级的 PCB工程/<id>_* 是否齐全且与仓库一致。

检查项：.eprj3 / pcb/*.epcb2 / sch/**/*.esch2 / Gerber.zip / BOM.xlsx / PCB.png / 原理图.png，
并比对 pcb 与 sch 的 sha256 是否与 cases/<id>/out 里的一致；同时检查客户端 DRC 与网表检查记录。

用法：python tools/check_delivery.py [A B ...]   # 默认检查 40 份推荐工程
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parents[1]
DST = ROOT.parent / "PCB工程"
CASES = list("ABDEKNLMPRQFGHIJOSUVWXYZT") + ["AA","AB","AC","AD","AE"]
ADVANCED = ["AF", "B21", "B22", "B23", "B41", "B42", "B43", "B61", "B62", "B63"]
from check_labs import retired
from stm40 import series,folder as stm_folder
LABS = [f'L{n}' for n in range(1,13)]
CASES = ADVANCED + LABS + series
ARCHIVE = DST / '_归档_旧版本' / '20261219_基础实验'


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check(c: str) -> tuple[bool, str]:
    folder_root = ARCHIVE if c in retired else DST
    cands = [p for p in folder_root.glob(f"{c}_*") if p.is_dir()]
    if len(cands) != 1:
        return False, "交付目录缺失或重复"
    d, src = cands[0], stm_folder(c)/"out" if c in LABS+series else ROOT / ("advanced" if c in ADVANCED else "cases") / c / "out"
    for suffix in ("*.eprj3", "pcb/*.epcb2", "sch/**/*.esch2"):
        def signatures(folder):
            return {f.relative_to(folder).as_posix(): sha(f) for f in folder.glob(suffix)}
        actual = signatures(d)
        if not actual or actual != signatures(src):
            return False, f"{suffix} 缺失或与仓库不一致"
    if c in LABS+series:
        for name in ('drc.txt','netcheck.txt','design.json','review/bom.xlsx','review/cpl.xlsx','bom.csv',
                     'review/front.jpg','review/tilt.jpg','review/pcb.jpg','review/schematic.png',
                     'review/client.json','review/gerber.zip',f'firmware/{c}.hex'):
            folder = src if name in ('drc.txt','netcheck.txt') else src.parent.parent if name.startswith('firmware/') else src.parent
            if not (d/name).is_file() or not (folder/name).is_file() or sha(d/name)!=sha(folder/name):
                return False, f'{name} 缺失或与仓库不一致'
        client = json.loads((d/'review/client.json').read_text('utf8'))
        if client['pcb']['passed'] is not True or client['schematic'] != [] or 'netcheck: OK' not in (d/'netcheck.txt').read_text('utf8'):
            return False, '应用板客户端规则或网表检查未通过'
        return True, '应用板工程、固件、双视角、Gerber 和检查记录一致'

    for suffix in ("gerber.zip","bom.xlsx","cpl.xlsx"):
        a,b = list(d.glob("*"+suffix)),list((src/"manufacture").glob("*"+suffix))
        if len(a)!=1 or len(b)!=1 or sha(a[0])!=sha(b[0]):
            return False, f"{suffix} 缺失、重复或与仓库版本不一致"
    for img, ref in (("原理图.png", src / "sch.png"), ("pcb.png", src / "pcb.png")):
        f = d / img
        if not (ref.exists() and f.exists()) or sha(f) != sha(ref):
            return False, f"{img} 与仓库渲染不一致（未重同步）"
    for name in ("drc-client.json", "netcheck.txt"):
        if not (src / name).exists() or not (d / name).exists() or sha(src / name) != sha(d / name):
            return False, f"{name} 检查记录缺失或不一致"
    drc = json.loads((src / "drc-client.json").read_text(encoding="utf-8-sig"))
    if drc.get("passed") is not True or drc.get("count") != 0 or drc.get("errors"):
        return False, "客户端检查未通过"
    if "netcheck: OK" not in (src / "netcheck.txt").read_text(encoding="utf-8-sig"):
        return False, "网表检查未通过"
    return True, "原理图、PCB、制造文件、预览和检查记录一致"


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
