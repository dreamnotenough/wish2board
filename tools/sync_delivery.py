#!/usr/bin/env python3
"""把 cases/<id>/out 的成品同步到 F:/嘉立创比赛/PCB工程/<id>_* 交付目录，并更新两张总览。"""
from __future__ import annotations
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DST = Path(r"F:/嘉立创比赛/PCB工程")
CASES = ["A", "B", "D", "E", "K", "L", "M", "N", "P", "Q", "R", "T"]

def target(c: str) -> Path | None:
    hits = [p for p in DST.glob(f"{c}_*") if p.is_dir() and not p.name.startswith("_")]
    return hits[0] if hits else None

def main() -> None:
    for c in CASES:
        src = ROOT / "cases" / c / "out"
        dst = target(c)
        if dst is None:
            print(c, "NO DIR")
            continue
        # 1) 截图
        for name, out in (("pcb.png", "PCB.png"), ("pcb.png", "PCB截图.png"), ("sch.png", "原理图.png")):
            f = src / name
            if f.exists():
                shutil.copy2(f, dst / out)
        # 2) Gerber / BOM
        for pat in ("*.zip", "*_bom.xlsx", "*.xlsx"):
            for f in src.glob(pat):
                shutil.copy2(f, dst / f.name)
        # 3) 工程索引与实体
        for f in src.glob("*.eprj3"):
            shutil.copy2(f, dst / f.name)
        for sub in ("pcb", "sch", "manufacture", "docs", "shots"):
            s = src / sub
            if not s.is_dir():
                continue
            if sub in ("pcb", "sch"):
                # 生成物：先清空，避免改名/回滚后的陈旧文件残留
                if (dst / sub).exists():
                    shutil.rmtree(dst / sub)
            shutil.copytree(s, dst / sub, dirs_exist_ok=True)
        print(c, "->", dst.name)

    for name in ("boards-12.png", "sch-boards-12.png"):
        f = ROOT / "docs" / "images" / name
        if f.exists():
            shutil.copy2(f, DST / ("全部板_12块.png" if name == "boards-12.png" else "全部原理图_12块.png"))
    print("montages synced")

if __name__ == "__main__":
    main()
