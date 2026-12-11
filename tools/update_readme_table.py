#!/usr/bin/env python3
"""按现场数据重写 README 的「12 块板」表格（本地 DRC + 客户端 DRC 双列）。"""
from __future__ import annotations
import json, re, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = ["A", "B", "D", "E", "K", "L", "M", "N", "P", "Q", "R", "T"]
NAME = {"A": "A 单板呼吸灯", "B": "B 增量改版", "D": "D 四层", "E": "E 六层",
        "K": "K 16P 取电", "L": "L 三通道", "M": "M 四通道", "N": "N 16P 小座",
        "P": "P 直插版", "Q": "Q STM32 双控", "R": "R 双路电源", "T": "T 呼吸灯 V2"}
LAYERS = {"A": 2, "B": 2, "D": 4, "E": 6, "K": 2, "L": 2, "M": 2, "N": 2, "P": 2, "Q": 2, "R": 2, "T": 2}


def local_drc(c: str) -> tuple[int, int, int]:
    out = subprocess.run(["node", "D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts/drc.js",
                          "--dir", f"cases/{c}/out", "--clearance", "4"],
                         cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    m = re.search(r"drc (\d+) pads, (\d+) tracks, (\d+) vias, (\d+) pours", out)
    e = re.search(r"(\d+) error", out)
    w = re.search(r"(\d+) warning", out)
    return (int(e.group(1)) if e else 0, int(w.group(1)) if w else 0,
            int(m.group(4)) if m else 0)


rows = []
tot_tracks = tot_vias = 0
zero_client = 0
for c in CASES:
    note = json.loads((ROOT / f"cases/{c}/out/finish-note.json").read_text(encoding="utf-8"))
    tracks, vias = note.get("tracks") or 0, note.get("vias") or 0
    tot_tracks += tracks; tot_vias += vias
    e, w, pours = local_drc(c)
    cd = json.loads((ROOT / f"cases/{c}/out/drc-client.json").read_text(encoding="utf-8"))
    cerr = len(cd.get("errors") or [])
    if cerr == 0:
        zero_client += 1
    client = "**0**" if cerr == 0 else str(cerr)
    rows.append(f"| {NAME[c]} | {LAYERS[c]} | {note.get('pads') or '—'} | {tracks} | {vias} | "
                f"{('内层 %d 面' % pours) if pours else '—'} | {e} error / {w} warn | {client} |")

table = ("| 板 | 层 | 器件(焊盘) | 走线 | 过孔 | 铺铜 | 本地 DRC | 客户端 DRC |\n"
         "| --- | --- | --- | --- | --- | --- | --- | --- |\n" + "\n".join(rows) +
         f"\n| **合计** | | | **{tot_tracks}** | **{tot_vias}** | | | **{zero_client}/12 零违例** |")

p = ROOT / "README.md"
text = p.read_text(encoding="utf-8")
pat = re.compile(r"\| 板 \| 层 \| 器件\(焊盘\).*?\n\| \*\*合计\*\*[^\n]*\n", re.S)
assert pat.search(text), "README 里没找到旧表格"
text = pat.sub(table + "\n", text, count=1)
note_old = re.search(r"> 数字取自每块板 `cases/<id>/out/drc-client\.json`.*?\n", text, re.S)
note_new = ("> 表格由 `python tools/update_readme_table.py` 现场生成：**本地 DRC** 用 `drc.js --clearance 4`，"
            "**客户端 DRC** 数 `cases/<id>/out/drc-client.json` 里的 errors（嘉立创客户端 `JLCPCB Capability` 规则集）。\n"
            "> 客户端 0 违例的是 A/B/D/P/Q/R/T 七块；其余五块的残余均为**封装配图或布线器**带来的，"
            "不是铺铜设置问题，逐条根因见 [docs/PROGRESS.md §3.20](docs/PROGRESS.md)。\n")
if note_old:
    text = text[:note_old.start()] + note_new + text[note_old.end():]
p.write_text(text, encoding="utf-8")
print(f"tracks={tot_tracks} vias={tot_vias} zero_client={zero_client}/12")
