#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""清理交付目录里跨轮次残留的制造文件，只留本轮最新一套。

每块板目录最终只保留：
  Gerber.zip / BOM.xlsx / CPL.xlsx（根目录，来自 cases/<B>/out/manufacture 的最新文件）
  产物/ 下同名三件
其余 ``*_gerber.zip`` / ``*_bom.xlsx`` / ``*_cpl.xlsx`` / 旧 Gerber.zip 一律删除（列清单后再删）。
``--dry-run`` 只打印不删。
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DST = Path(r"F:/嘉立创比赛/PCB工程")
PATTERNS = ("*_gerber.zip", "*_bom.xlsx", "*_cpl.xlsx", "Gerber.zip", "BOM.xlsx", "CPL.xlsx")
DRY = "--dry-run" in sys.argv


def board_of(dirname: str) -> str | None:
    head = dirname.split("_")[0].strip()
    if head in set("ABDEKLMNPQRT") and len(head) == 1:
        return head
    return None


def main() -> None:
    for d in sorted(DST.iterdir()):
        if not d.is_dir() or d.name.startswith("_"):
            continue
        b = board_of(d.name)
        if not b:
            continue
        src = ROOT / "cases" / b / "out" / "manufacture"
        fresh = {
            "Gerber.zip": src / f"wishboard-{b}_gerber.zip",
            "BOM.xlsx": src / f"wishboard-{b}_bom.xlsx",
            "CPL.xlsx": src / f"wishboard-{b}_cpl.xlsx",
        }
        missing = [k for k, v in fresh.items() if not v.exists()]
        if missing:
            print(f"[skip] {d.name}: 缺少 {missing}")
            continue
        # 1) 收集要删的旧制造文件（根目录 + 产物/ + manufacture/）
        victims = []
        for pat in PATTERNS:
            victims += [p for p in d.glob(pat) if p.is_file()]
        for sub in ("产物", "manufacture"):
            sd = d / sub
            if sd.is_dir():
                for pat in PATTERNS:
                    victims += [p for p in sd.glob(pat) if p.is_file()]
        # 去重
        seen = set()
        uniq = []
        for p in victims:
            if p in seen:
                continue
            seen.add(p)
            uniq.append(p)
        print(f"[{b}] {d.name}: 删除 {len(uniq)} 个旧制造文件")
        for p in uniq:
            print("    -", p.relative_to(d), p.stat().st_size)
        if DRY:
            continue
        for p in uniq:
            p.unlink()
        # 2) 放新的一套在根目录和 产物/
        for name, s in fresh.items():
            shutil.copy2(s, d / name)
            (d / "产物").mkdir(exist_ok=True)
            shutil.copy2(s, d / "产物" / name)
        print(f"    + Gerber.zip/BOM.xlsx/CPL.xlsx 已刷新（{fresh['Gerber.zip'].stat().st_size} B gerber）")
        for sub in ("manufacture", "shots"):
            sd = d / sub
            if sd.is_dir() and not any(sd.iterdir()):
                sd.rmdir()
                print(f"    - 删除空目录 {sub}/")


if __name__ == "__main__":
    main()
