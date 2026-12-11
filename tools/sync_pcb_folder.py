#!/usr/bin/env python3
"""把 cases/<C>/out 的最新工程/截图/制造文件同步到 F:/嘉立创比赛/PCB工程/<文件夹>。

⚠️ 2026-12-11 修补：以前只拷 PNG 和 manufacture，**不拷 .eprj3 / pcb/ / sch/**，
于是交付目录里躺着的还是上一个版本的工程文件（实测 E/L/M 的 pcb/PCB1.epcb2
是补布线之前的老样子，0 条走线；其余板虽然 LINE 行数一样，铜皮/过孔也不同）。
用户说的"打开的基本都是差的"，一半原因在这里。现在整份工程一起同步。
"""
import json, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEST = Path("F:/嘉立创比赛/PCB工程")


def replace_dir(src: Path, dst: Path) -> None:
    if not src.is_dir():
        return
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


for d in sorted(DEST.glob("*")):
    if not d.is_dir():
        continue
    letter = d.name.split("_")[0].strip()
    out = ROOT / "cases" / letter / "out"
    if not (out / "pcb.png").exists():
        continue

    # 工程本体（.eprj3 索引 + pcb/ + sch/）必须整份同步，否则打开的是旧板子
    for proj in out.glob("*.eprj3"):
        shutil.copy2(proj, d / proj.name)
    replace_dir(out / "pcb", d / "pcb")
    replace_dir(out / "sch", d / "sch")

    shutil.copy2(out / "pcb.png", d / "PCB.png")
    shutil.copy2(out / "pcb.png", d / "PCB截图.png")
    if (out / "sch.png").exists():
        shutil.copy2(out / "sch.png", d / "原理图.png")
    # 制造文件只按「一套规范名」放：Gerber.zip / BOM.xlsx / CPL.xlsx（根目录与 产物/ 各一份）。
    # 以前是 manufacture/* 原样拷，把 wishboard-X_gerber.zip 这类旧名一起带回来，用户看到两套。
    man = out / "manufacture"
    if man.exists():
        (d / "产物").mkdir(exist_ok=True)
        canon = {"gerber": "Gerber.zip", "bom": "BOM.xlsx", "cpl": "CPL.xlsx"}
        for kind, name in canon.items():
            src = man / f"wishboard-{letter}_{kind}.{'zip' if kind == 'gerber' else 'xlsx'}"
            if src.exists():
                for dst in (d / name, d / "产物" / name):
                    shutil.copy2(src, dst)
    # 数据.json 用「当前工程实测」，不要用出图那一刻的 finish-note（那里面是布线/铺铜之前的数）
    data = {}
    fn = out / "finish-note.json"
    if fn.exists():
        data = json.loads(fn.read_text(encoding="utf-8"))
    pcb = out / "pcb" / "PCB1.epcb2"
    if pcb.exists():
        raw = pcb.read_text(encoding="utf-8", errors="replace")
        data.update({
            "tracks": raw.count('"type":"LINE"'),
            "vias": raw.count('"type":"VIA"'),
            "fills": raw.count('"type":"FILL"'),
        })
    dc = out / "drc-client.json"
    if dc.exists():
        v = json.loads(dc.read_text(encoding="utf-8"))
        v = v.get("value", v)
        counts = v.get("counts") or {}
        data["drc"] = {"mode": v.get("mode"), "errors": v.get("errors"), "warnings": v.get("warnings"),
                       "pads": counts.get("pads"), "tracks": counts.get("tracks"),
                       "vias": counts.get("vias"), "pours": counts.get("pours")}
    (d / "数据.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")

    # 自检：交付目录里的走线数必须与仓库一致（历史上就是这里悄悄留了旧板子）
    src = out / "pcb" / "PCB1.epcb2"
    dst = d / "pcb" / "PCB1.epcb2"
    if src.exists() and dst.exists():
        a = src.read_text(encoding="utf-8", errors="replace").count('"type":"LINE"')
        b = dst.read_text(encoding="utf-8", errors="replace").count('"type":"LINE"')
        tag = "OK" if a == b else f"MISMATCH {a}/{b}"
        print(f"{d.name}: synced  lines {tag}")
