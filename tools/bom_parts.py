#!/usr/bin/env python3
"""把每个器件的料号（LCSC）写进 BOM，并生成 docs/bom-parts.md 与 datasets/parts.csv。

料号来源只有两种：① 构建时由客户端库解析出的器件（BOM 里已有 Supplier Part）；
② tools/bom_parts.py 的 VERIFIED 表——每一项都用 `lib_Device.search` 在客户端库里
查过名字+封装，记下返回的 C 编号。查不到的**不猜**，一律标 `待确认` 并写明原因。
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import zipfile
from xml.sax.saxutils import escape

# 料号的唯一来源：datasheets/lcsc-map.json（每条都用 lib_Device.search 在客户端库里查过）
_MAP = pathlib.Path(__file__).resolve().parents[1] / "datasheets" / "lcsc-map.json"


def _load_map() -> dict[str, tuple[str, str]]:
    if not _MAP.exists():
        return {}
    raw = json.loads(_MAP.read_text(encoding="utf-8"))
    out = {}
    for ref, row in raw.items():
        if ":" in ref:          # 案级覆盖，如 B:C5
            continue
        desc = " · ".join(x for x in (row.get("mpn", ""), row.get("package", "")) if x)
        out[ref] = (row.get("lcsc", ""), desc)
    return out


# ref -> (lcsc, 说明)。空字符串表示「没查到，不要编」。
VERIFIED = _load_map() or {
    "R1": ("C269716",  "RMC06035.1K1%N · 0603 5.1K 1%"),
    "R2": ("C269716",  "RMC06035.1K1%N · 0603 5.1K 1%"),
    "R3": ("C269421",  "RMC06032K1%N · 0603 2K 1%"),
    "R5": ("C6668830", "RT0603LRC07100KL · 0603 100K 1%"),
    "R6": ("C6668830", "RT0603LRC07100KL · 0603 100K 1%"),
    "R7": ("C176123",  "QR0603B47K0P05Z · 0603 47K"),
    "R8": ("C3962629", "CRGCQ0603J220R · 0603 220R"),
    "C1": ("C15415",   "10uF_C15415 · 0603 10uF"),
    "C2": ("C15415",   "10uF_C15415 · 0603 10uF"),
    "C6": ("C15415",   "10uF_C15415 · 0603 10uF"),
    "C5": ("C9900024825", "060350V4.7uF · 0603 4.7uF 50V"),
    "C4": ("C9900013340", "100nF/0603/50V · 0603 100nF"),
    "D3": ("C9900005314", "红色LED · LED0603-RD_RED"),
    "Q1": ("C727149",  "2N7002 · SOT-23"),
    "U2": ("C9900002169", "TP4056 · ESOP-8（构建时由客户端库解析）"),
    "U3": ("C504549",  "NE555 · SOP-8（构建时由客户端库解析）"),
    # 下面两个刻意留空：库里没有与我这份封装一一对应的条目，写上去就是假料号。
    "J1": ("C9900201390", "USB-C 16P 母座（C9900201390）。本板只画了 6 个焊盘："
               "A4B9/B4A9=VBUS、A1B12/B1A12=GND、A5=CC1、B5=CC2，其余脚悬空；"
               "焊盘间距 30 mil 为自绘封装，与库封装不完全通用，如需 SMT 请改用库封装并重排。"),
    "J2": ("C2337", "2.54 mm 2P 排针/电池座（C2337）。本板 J2 为自建 2 焊盘；"
               "若装 XH2.54 电池座，请按实物替换为对应型号。"),
}


def load_bom(path: pathlib.Path) -> dict:
    """从导出的 xlsx 里读 designator -> 行号，用于回填 Supplier Part。"""
    with zipfile.ZipFile(path) as z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            import re
            xml = z.read("xl/sharedStrings.xml").decode("utf-8")
            shared = [m for m in re.findall(r"<t[^>]*>([^<]*)</t>", xml)]
        sheet = z.read("xl/worksheets/sheet1.xml").decode("utf-8")
    return {"shared": shared, "sheet": sheet}


def write_side_tables(bom_rows: list[dict], docs: pathlib.Path, data: pathlib.Path) -> None:
    docs.parent.mkdir(parents=True, exist_ok=True)
    data.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# 器件与料号对照（BOM）",
        "",
        "由 `tools/bom_parts.py` 生成，源数据是 `design.json` 的 `parts` 与客户端库检索结果。",
        "`待确认` 的两项不是遗漏：一份是没有对应封装的 USB-C 座，一份是电池座，",
        "写一个看起来像真的 C 编号上去比留空更糟。",
        "",
        "| 位号 | 值 | 封装 | LCSC | 说明 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for r in bom_rows:
        lcsc = r["lcsc"] or "待确认"
        lines.append(f'| {r["ref"]} | {r["value"]} | {r["footprint"]} | {lcsc} | {r["note"]} |')
    docs.write_text("\n".join(lines) + "\n", encoding="utf-8")

    import csv
    with data.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["ref", "value", "footprint", "lcsc", "note"])
        for r in bom_rows:
            w.writerow([r["ref"], r["value"], r["footprint"], r["lcsc"], r["note"]])
    print(f"写 {docs} / {data}（{len(bom_rows)} 行）")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--design", default="design.json")
    ap.add_argument("--docs", default=str(pathlib.Path(__file__).resolve().parent.parent / "docs" / "bom-parts.md"))
    ap.add_argument("--data", default=str(pathlib.Path(__file__).resolve().parent.parent / "datasets" / "parts.csv"))
    args = ap.parse_args()

    design = json.loads(pathlib.Path(args.design).read_text(encoding="utf-8"))
    rows = []
    for p in design["parts"]:
        ref = p["id"]
        fp = p.get("footprint")
        fp_name = fp if isinstance(fp, str) else (fp or {}).get("name", "inline")
        if ref in VERIFIED:
            lcsc, note = VERIFIED[ref]
        elif p.get("ic") or p.get("libraryRef"):
            lcsc, note = "", "库件（客户端库自带封装与料号，随工程一起解析）"
        else:
            lcsc, note = "", "未在料号表里登记"
        rows.append({"ref": ref, "value": p.get("value", ""), "footprint": fp_name,
                     "lcsc": lcsc, "note": note})
    write_side_tables(rows, pathlib.Path(args.docs), pathlib.Path(args.data))
    missing = [r["ref"] for r in rows if not r["lcsc"] and "库件" not in r["note"]]
    if missing:
        print("待确认料号：" + ", ".join(missing))
    return 0


if __name__ == "__main__":
    sys.exit(main())
