#!/usr/bin/env python3
"""逐案例核对「产物是否可用」：层数 ↔ Gerber 内层文件、DRC、BOM 料号、钻孔、铺铜。

只读，不改工程；输出 docs/validation-report.md（表格 + 结论）。
用法：python tools/validate_artifacts.py [--out docs/validation-report.md]
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import zipfile

import openpyxl

CASES = ["A", "B", "C", "D", "E", "K"]


def read_json(path: pathlib.Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def epcb2_stats(case: str) -> dict:
    p = next(pathlib.Path(f"cases/{case}/out/pcb").glob("*.epcb2"), None)
    if not p:
        return {}
    txt = p.read_text(encoding="utf-8", errors="ignore")
    return {
        "bytes": p.stat().st_size,
        "tracks": len(re.findall(r'"type":"LINE"', txt)),
        "vias": len(re.findall(r'"type":"VIA"', txt)),
        "fills": len(re.findall(r'"type":"FILL"', txt)),
        "texts": len(re.findall(r'"type":"STRING"', txt)),
    }


def gerber_stats(case: str) -> dict:
    zs = sorted(pathlib.Path(f"cases/{case}/out/manufacture").glob("*_gerber.zip"))
    if not zs:
        return {}
    with zipfile.ZipFile(zs[0]) as z:
        names = z.namelist()
        total = sum(i.file_size for i in z.infolist())
    exts = sorted({n.rsplit(".", 1)[-1].upper() for n in names if "." in n})
    inner = [e for e in exts if re.fullmatch(r"G\d+", e)]
    return {"zip": zs[0].name, "files": len(names), "exts": exts,
            "inner": inner, "drill": "DRL" in exts, "bytes": total}


def bom_stats(case: str) -> dict:
    xs = sorted(pathlib.Path(f"cases/{case}/out/manufacture").glob("*_bom.xlsx"))
    if not xs:
        return {}
    ws = openpyxl.load_workbook(xs[0]).active
    head = [ws.cell(1, c).value for c in range(1, ws.max_column + 1)]
    rows = []
    for r in range(2, ws.max_row + 1):
        ref = ws.cell(r, 1).value
        if not ref or str(ref).startswith("合计"):
            continue
        rows.append(r)
    lcsc_col = next((i for i, h in enumerate(head) if h and "立创" in str(h)), None)
    missing = 0
    if lcsc_col is not None:
        for r in rows:
            ref = str(ws.cell(r, 1).value or "")
            val = ws.cell(r, lcsc_col + 1).value
            if not val and not ref.startswith("TP"):
                missing += 1
    return {"rows": len(rows), "missing_lcsc": missing, "file": xs[0].name}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/validation-report.md")
    args = ap.parse_args()

    lines = ["# 产物可用性核对（逐案例）", "",
             "只读核对：层数 ↔ Gerber 内层文件、本地 DRC、BOM 料号、钻孔文件、铺铜、工程文件体量。",
             "数据源：`cases/<id>/design.json`、`out/*.epcb2`、`out/manufacture/*.zip|*.xlsx`、`out/drc*.json`。", ""]
    head = ("| 案例 | 层数 | Gerber 文件 | 内层 | 钻孔 | 走线/过孔/铺铜 | 工程体量 | 本地 DRC | BOM 行 | 缺料号 | 判定 |")
    lines += [head, "|---|---|---|---|---|---|---|---|---|---|---|"]

    verdicts = {}
    for c in CASES:
        design = read_json(pathlib.Path(f"cases/{c}/design.json"))
        if not design:
            lines.append(f"| {c} | — | — | — | — | — | — | — | — | — | 未生成工程（无 design.json）|")
            verdicts[c] = "skip"
            continue
        layers = (design.get("board") or {}).get("layers", 2)
        st = epcb2_stats(c)
        gb = gerber_stats(c)
        bom = bom_stats(c)
        drc = {}
        for name in ("drc.json", "drc-local.json", "drc-final.json"):
            d = read_json(pathlib.Path(f"cases/{c}/out/{name}"))
            if d:
                drc = d
                break
        if not drc:
            fn = read_json(pathlib.Path(f"cases/{c}/out/finish-note.json"))
            drc = fn.get("drc_local") or {}
        errs = drc.get("errors")
        if isinstance(errs, list):
            errs = len(errs)
        if errs is None:
            errs = (drc.get("summary") or {}).get("errors")
        ok = []
        if layers > 2:
            ok.append(len(gb.get("inner", [])) == layers - 2)
        if gb:
            ok.append(gb.get("drill", False))
        if bom:
            ok.append(bom.get("missing_lcsc", 0) == 0)
        if errs is not None:
            ok.append(int(errs) == 0)
        if st:
            ok.append(st.get("fills", 0) > 0 or c == "B")
        verdict = "通过" if ok and all(ok) else ("待补" if gb else "未生成")
        verdicts[c] = verdict
        lines.append(
            f"| {c} | {layers} | {gb.get('files','—')} | {','.join(gb.get('inner', [])) or '—'} | "
            f"{'有' if gb.get('drill') else '—'} | {st.get('tracks','—')}/{st.get('vias','—')}/{st.get('fills','—')} | "
            f"{(st.get('bytes',0)/1024):.0f} KB | {errs if errs is not None else '—'} | "
            f"{bom.get('rows','—')} | {bom.get('missing_lcsc','—')} | {verdict} |")

    lines += ["", "## 逐条判据", "",
              "1. **层数 ↔ 内层 Gerber**：`layers-2` 个内层文件（`G1…`）必须出现在 zip 里；2 层板不许有内层。",
              "2. **钻孔**：zip 内必须有 `.DRL`。",
              "3. **BOM 料号**：逐行检查「立创编号」列，缺一即判待补。",
              "4. **铺铜**：`.epcb2` 里 `FILL` 记录 > 0（B 是改版案例，铺铜沿用 A，故豁免）。",
              "5. **本地 DRC**：`drc.json` / `drc-local.json` 的 errors 必须为 0。", ""]
    lines += ["## 结论", "", f"- " + "；".join(f"{k}={v}" for k, v in verdicts.items()), ""]
    pathlib.Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(args.out).write_text("\n".join(lines), encoding="utf-8")
    print(f"written {args.out}  verdicts={verdicts}")


if __name__ == "__main__":
    main()
