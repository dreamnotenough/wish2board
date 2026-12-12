#!/usr/bin/env python3
"""校验多层板内层 GND 平面：内层 Gerber 非空、区域数对得上、无异网过孔落在平面里。

用法：python tools/check_inner_planes.py [D E ...]
数据来源：cases/<id>/out/manufacture/*_gerber.zip 的内层 G1..G4，
          过孔取自 pcb/PCB1.epcb2 的 VIA 记录（mil → mm 用 0.0254 换算）。
"""
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = ["D", "E"]


def vias(case: str):
    out = []
    for line in (ROOT / "cases" / case / "out" / "pcb" / "PCB1.epcb2").read_text(encoding="utf-8", errors="replace").splitlines():
        if '"type":"VIA"' not in line or "||" not in line:
            continue
        body = line.split("||", 1)[1].rstrip("|")
        if not body.strip():
            continue
        try:
            d = json.loads(body)
        except Exception:
            continue
        out.append((d.get("netName") or "", d.get("centerX") or 0, d.get("centerY") or 0))
    return out


def regions(txt: str):
    polys, cur = [], None
    for line in txt.splitlines():
        s = line.strip()
        if s == "G36*":
            cur = []
            continue
        if s.startswith("G37"):
            if cur:
                polys.append(cur)
            cur = None
            continue
        if cur is not None:
            for x, y in re.findall(r"X(-?\d+)Y(-?\d+)", s):
                cur.append((int(x) / 100.0, int(y) / 100.0))
    return polys


def inside(pt, poly):
    x, y = pt
    c = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if ((y1 > y) != (y2 > y)) and (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1):
            c = not c
    return c


def check(case: str) -> tuple[bool, str]:
    zips = sorted((ROOT / "cases" / case / "out" / "manufacture").glob("*gerber.zip"))
    if not zips:
        return False, "缺少 gerber.zip"
    z = zipfile.ZipFile(zips[0])
    inner = [n for n in z.namelist() if "InnerLayer" in n]
    if not inner:
        return False, "没有内层 Gerber（可能只铺了 1/2 层）"
    vs = [v for v in vias(case) if v[0] and v[0].upper() != "GND"]
    msgs, ok = [], True
    for n in sorted(inner):
        data = z.read(n)
        polys = [p for p in regions(data.decode("utf-8", errors="replace")) if len(p) >= 3]
        hit = set()
        for p in polys:
            for net, x, y in vs:
                if inside((x * 0.0254, y * 0.0254), p):
                    hit.add(net)
        msgs.append(f"{n.split('.')[0]} 区域 {len(polys)}，异网孔落入 {len(hit)}")
        if len(polys) == 0 or hit:
            ok = False
    return ok, "；".join(msgs)


def main() -> int:
    cases = sys.argv[1:] or CASES
    bad = []
    for c in cases:
        ok, msg = check(c)
        print(f"{c}: {'OK ' if ok else 'FAIL'} {msg}")
        if not ok:
            bad.append(c)
    print("ALL OK" if not bad else f"{len(bad)} 块不通过")
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
