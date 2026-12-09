#!/usr/bin/env python3
"""从 design.json 生成「每颗器件都有料号」的 BOM（xlsx）。

为什么不用客户端导出的那张：它按 (Comment, Footprint) 分组，CAP/RES 会被并成一行、
Value 与 Supplier Part 都空着，没法下单。这里按位号逐行输出，料号缺失会直接标红。
"""
from __future__ import annotations

import argparse
import json
import pathlib

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--design", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--codes", default="tools/lcsc_map.json",
                    help="位号→立创编号 的兜底表（design.json 里的 lcsc 优先）")
    args = ap.parse_args()

    design = json.loads(pathlib.Path(args.design).read_text(encoding="utf-8"))
    parts = design.get("parts") or []
    codes = {}
    cp = pathlib.Path(args.codes)
    if cp.exists():
        codes = json.loads(cp.read_text(encoding="utf-8"))

    wb = Workbook()
    ws = wb.active
    ws.title = "BOM"
    head = ["No.", "位号", "数量", "值/型号", "封装", "立创编号",
            "制造商料号(MPN)", "制造商(Manufacturer)", "备注"]
    ws.append(head)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F3864")
        c.alignment = Alignment(horizontal="center")

    missing = 0
    for i, part in enumerate(sorted(parts, key=lambda p: p["id"]), start=1):
        fp = part.get("footprint") or part.get("ic") or part.get("symbol")
        if isinstance(fp, dict):
            fp = (fp.get("name") or "").replace("_PWR", "")
        cc = codes.get(part["id"])
        if isinstance(cc, dict):
            lcsc, mpn, mfr = cc.get("lcsc"), cc.get("mpn", "—"), cc.get("mfr", "—")
        else:
            lcsc, mpn, mfr = cc, "—", "—"
        ws.append([i, part["id"], 1, part.get("value") or part.get("name") or "",
                   fp or "", part.get("lcsc") or lcsc or "待填",
                   part.get("mpn") or mpn, part.get("mfr") or mfr, ""])
        if not (part.get("lcsc") or codes.get(part["id"])):
            missing += 1
            ws.cell(row=ws.max_row, column=6).font = Font(bold=True, color="C00000")

    ws.append([])
    ws.append(["合计", f"{len(parts)} 颗", "缺料号", f"{missing} 颗"])
    ws.column_dimensions["B"].width = 10
    ws.column_dimensions["D"].width = 22
    ws.column_dimensions["E"].width = 26
    ws.column_dimensions["F"].width = 14

    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)
    print(json.dumps({"out": str(out), "parts": len(parts), "missing_lcsc": missing}, ensure_ascii=False))
    return 0 if missing == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
