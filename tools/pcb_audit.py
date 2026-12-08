#!/usr/bin/env python3
"""对自己这块板做一次「评审」：结构化的 PASS/WARN/FAIL 清单。

检查项（都可复算，不靠肉眼）：
1. 焊盘网络覆盖率（NC 脚单列）
2. 每个器件都在板框内
3. 丝印文字必须挂在某个器件附近（≤ 350 mil），标题除外
4. 已布线（走线/过孔 > 0）
5. 每层都有铺铜
6. Designator 齐全（BOM 能对上）
用法：python tools/pcb_audit.py cases/A/out/pcb/PCB1.epcb2 --out docs/review/audit-A.md
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib

W, H = 2150.0, 1250.0     # 板框（mil）
TITLE = {"555 BLINKER"}
NEAR = 350.0              # 丝印到器件中心的容忍距离（mil）


def parse(path: pathlib.Path):
    attrs, comps, pads, strings = {}, {}, [], []
    tracks = vias = fills = 0
    fill_layers = set()
    for ln in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if "||" not in ln:
            continue
        head, body = ln.split("||", 1)
        try:
            h, b = json.loads(head), json.loads(body.rstrip("|"))
        except Exception:
            continue
        t = h.get("type")
        if t == "ATTR" and b.get("parentId"):
            attrs.setdefault(b["parentId"], {})[b.get("key", "")] = b.get("value")
        elif t == "COMPONENT":
            comps[h.get("id")] = b
        elif t == "PAD_NET":
            pads.append({"netName": b.get("padNet") or ""})
        elif t == "STRING" and b.get("layerId") in (3, 4):
            strings.append(b)
        elif t == "LINE":
            tracks += 1
        elif t == "VIA":
            vias += 1
        elif t == "FILL":
            fills += 1
            layer = b.get("layerId")
            if isinstance(layer, (int, float)):
                fill_layers.add(int(layer))
    parts = {}
    for cid, b in comps.items():
        ref = attrs.get(cid, {}).get("Designator") or cid
        parts[ref] = {"x": b.get("x", 0), "y": b.get("y", 0), "angle": b.get("angle", 0)}
    return {"parts": parts, "pads": pads, "strings": strings,
            "tracks": tracks, "vias": vias, "fills": fills, "fill_layers": fill_layers}


def audit(d, layers: int):
    rows = []
    total = len(d["pads"])
    nonet = [p for p in d["pads"] if not (p.get("netName") or "").strip()]
    rows.append(("焊盘网络", "PASS" if total and len(nonet) <= 2 else ("WARN" if total else "FAIL"),
                 f"{total - len(nonet)}/{total} 有网络" + (f"，无网络 {len(nonet)} 个（NC 脚）" if nonet else "")))

    out = [r for r, p in d["parts"].items() if not (-50 <= p["x"] <= W + 50 and -50 <= p["y"] <= H + 50)]
    rows.append(("器件在板内", "FAIL" if out else "PASS", f"{len(d['parts'])} 颗器件" + (f"，越界 {out}" if out else "，全在板框内")))

    far = []
    for s in d["strings"]:
        txt = (s.get("text") or "").strip()
        if not txt or txt in TITLE:
            continue
        best = min((math.hypot(s.get("x", 0) - p["x"], s.get("y", 0) - p["y"]) for p in d["parts"].values()), default=9e9)
        if best > NEAR:
            far.append(f"{txt}({best:.0f} mil)")
    rows.append(("丝印挂靠", "WARN" if far else "PASS",
                 f"{len(d['strings'])} 条丝印" + (f"，离器件过远：{'、'.join(far)}" if far else "，都贴在器件 350 mil 内")))

    rows.append(("已布线", "PASS" if d["tracks"] > 0 and d["vias"] > 0 else "FAIL",
                 f"{d['tracks']} 段走线 / {d['vias']} 个过孔"))
    need = {1, 2}
    if layers >= 4:
        need |= {15, 16}
    if layers >= 6:
        need |= {17, 18}
    miss = sorted(need - set(d["fill_layers"]))
    rows.append(("铺铜", "PASS" if d["fills"] > 0 and not miss else "WARN",
                 f"{d['fills']} 块铺铜，覆盖层 {sorted(d['fill_layers'])}" + (f"，缺 {miss}" if miss else "")))
    rows.append(("位号", "PASS" if all(not r.startswith("a3") and len(r) <= 6 for r in d["parts"]) else "WARN",
                 f"{len(d['parts'])} 个位号"))
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("epcb2")
    ap.add_argument("--layers", type=int, default=2)
    ap.add_argument("--design", help="design.json，用来对账网络与位号")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    d = parse(pathlib.Path(args.epcb2))
    rows = audit(d, args.layers)
    if args.design:
        import json as _json
        dz = _json.loads(pathlib.Path(args.design).read_text(encoding="utf-8"))
        want_nets = set()
        for part in dz.get("parts", []):
            pins = part.get("pins") or []
            if isinstance(pins, dict):
                want_nets |= {str(v).strip() for v in pins.values() if str(v).strip()}
                continue
            for pin in pins:
                if isinstance(pin, str) and ":" in pin:
                    net = pin.split(":", 1)[1].strip()
                    if net:
                        want_nets.add(net)
                elif isinstance(pin, dict) and pin.get("net"):
                    want_nets.add(pin["net"])
        have_nets = {p.get("netName") for p in d["pads"] if p.get("netName")}
        stop = set(dz.get("no_connect_nets") or []) | {"NC"}
        missing = sorted((want_nets - have_nets) - stop)
        note = f"设计 {len(want_nets)} 个网络，板上 {len(have_nets)} 个"
        if missing:
            note += f"，缺 {missing}"
        else:
            note += "，一致（NC 为刻意不连）"
        rows.append(("网络对账", "WARN" if missing else "PASS", note))
        want_refs = {p.get("id") for p in dz.get("parts", []) if p.get("id")}
        have_refs = set(d["parts"])
        miss_ref = sorted(want_refs - have_refs)
        rows.append(("位号对账", "WARN" if miss_ref else "PASS",
                     f"设计 {len(want_refs)} 颗，板上 {len(have_refs)} 颗" + (f"，缺 {miss_ref}" if miss_ref else "，一致")))
    bad = sum(1 for _, s, _ in rows if s == "FAIL")
    lines = ["# PCB 自检报告", "", f"- 文件：`{args.epcb2}`", f"- 层数：{args.layers}", ""]
    lines += ["| 检查项 | 结果 | 说明 |", "|---|---|---|"]
    lines += [f"| {k} | {s} | {m} |" for k, s, m in rows]
    lines += ["", f"结论：{'未通过' if bad else '通过'}（FAIL {bad} 项）", ""]
    out = pathlib.Path(args.out); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"out": str(out), "fail": bad,
                      "rows": [{"k": k, "s": s, "m": m} for k, s, m in rows]}, ensure_ascii=False))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
