#!/usr/bin/env python3
"""把 cases/<C>/out 的最新截图/制造文件同步到 F:/嘉立创比赛/PCB工程/<文件夹>。"""
import json, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEST = Path("F:/嘉立创比赛/PCB工程")

for d in sorted(DEST.glob("*")):
    if not d.is_dir():
        continue
    letter = d.name.split("_")[0].strip()
    out = ROOT / "cases" / letter / "out"
    if not (out / "pcb.png").exists():
        continue
    shutil.copy2(out / "pcb.png", d / "PCB.png")
    shutil.copy2(out / "pcb.png", d / "PCB截图.png")
    if (out / "sch.png").exists():
        shutil.copy2(out / "sch.png", d / "原理图.png")
    man = out / "manufacture"
    if man.exists():
        (d / "产物").mkdir(exist_ok=True)
        for f in man.iterdir():
            if f.is_file():
                shutil.copy2(f, d / "产物" / f.name)
    data = {}
    fn = out / "finish-note.json"
    if fn.exists():
        data = json.loads(fn.read_text(encoding="utf-8"))
    (d / "数据.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{d.name}: synced")
