#!/usr/bin/env python3
"""合并同网重复过孔：把相距过近（默认孔到孔 < 11.8 mil）的同网过孔合并成一个。

做法：把被删孔位置上的所有走线端点吸附到保留孔位置，然后删掉这个孔——
不新增任何线，因此不会产生"单对象 Track/SMD Pad"回归。

用法：python tools/merge_duplicate_vias.py --dir cases/M/out [--apply] [--min-gap 11.8]
背景：客户端 JLCPCB 规则里洞到洞要求 11.8 mil（不是 6），布线器换层点在相邻栅格落孔会违规。
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path


def parse(path: Path):
    docs, vias, lines = [], [], []
    for ln in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if "||" not in ln:
            continue
        head, body = ln.split("||", 1)
        docs.append((head, body))
        if head.startswith('{"type":"VIA"'):
            b = json.loads(body.rstrip("|"))
            vias.append({"x": b["centerX"], "y": b["centerY"],
                         "hole": b.get("holeDiameter", 12.0),
                         "dia": b.get("viaDiameter", 24.0), "net": b.get("netName")})
        elif head.startswith('{"type":"LINE"'):
            b = json.loads(body.rstrip("|"))
            lines.append({"x1": b["startX"], "y1": b["startY"], "x2": b["endX"],
                          "y2": b["endY"], "layer": b.get("layerId"), "width": b.get("width", 10),
                          "net": b.get("netName")})
    return docs, vias, lines


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--min-gap", type=float, default=11.8)
    ap.add_argument("--snap", type=float, default=3.0)
    a = ap.parse_args()

    path = next((Path(a.dir) / "pcb").glob("*.epcb2"))
    raw = path.read_text(encoding="utf-8", errors="replace")
    eol = "\r\n" if "\r\n" in raw else "\n"
    docs, vias, lines = parse(path)

    drop, moves = set(), []
    for i in range(len(vias)):
        if i in drop:
            continue
        for j in range(i + 1, len(vias)):
            if j in drop or vias[i]["net"] != vias[j]["net"]:
                continue
            d = math.hypot(vias[i]["x"] - vias[j]["x"], vias[i]["y"] - vias[j]["y"])
            gap = d - (vias[i]["hole"] + vias[j]["hole"]) / 2
            if gap < a.min_gap - 1e-6:
                drop.add(j)
                moves.append((vias[j], vias[i]))

    report = {"merged": len(moves), "moves": [{"from": [round(m[0]["x"], 1), round(m[0]["y"], 1)],
                                              "to": [round(m[1]["x"], 1), round(m[1]["y"], 1)],
                                              "net": m[0]["net"]} for m in moves]}

    # 统计将要改写的端点
    touched = 0
    for gone, keep in moves:
        for ln in lines:
            for key in ("x1", "y1", "x2", "y2"):
                pass
            if (abs(ln["x1"] - gone["x"]) < a.snap and abs(ln["y1"] - gone["y"]) < a.snap) or \
               (abs(ln["x2"] - gone["x"]) < a.snap and abs(ln["y2"] - gone["y"]) < a.snap):
                touched += 1
    report["lines_touched"] = touched
    print(json.dumps(report, ensure_ascii=False, indent=1))

    if not a.apply or not moves:
        return 0

    # 用文本级替换：先删要丢弃的 VIA 行，再改 LINE 的端点
    gone_keys = {(round(g["x"], 3), round(g["y"], 3)) for g, _ in moves}
    out = []
    for head, body in docs:
        if head.startswith('{"type":"VIA"'):
            b = json.loads(body.rstrip("|"))
            if (round(b["centerX"], 3), round(b["centerY"], 3)) in gone_keys:
                continue
            out.append(head + "||" + body)
            continue
        if head.startswith('{"type":"LINE"'):
            b = json.loads(body.rstrip("|"))
            changed = False
            for gone, keep in moves:
                if abs(b["startX"] - gone["x"]) < a.snap and abs(b["startY"] - gone["y"]) < a.snap:
                    b["startX"], b["startY"] = keep["x"], keep["y"]
                    changed = True
                if abs(b["endX"] - gone["x"]) < a.snap and abs(b["endY"] - gone["y"]) < a.snap:
                    b["endX"], b["endY"] = keep["x"], keep["y"]
                    changed = True
            if changed:
                out.append(head + "||" + json.dumps(b, separators=(",", ":")) + "|")
            else:
                out.append(head + "||" + body)
            continue
        out.append(head + "||" + body)
    path.write_text(eol.join(out) + eol, encoding="utf-8", newline="")
    print("wrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
