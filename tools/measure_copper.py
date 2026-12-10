#!/usr/bin/env python3
"""量铜：按 epcb2 里的 FILL 多边形栅格化，输出顶层/底层铜皮覆盖率。

用法: python tools/measure_copper.py cases/A/out/pcb/PCB1.epcb2 [--res 0.1]
输出 JSON: {board_area_mm2, top_mm2, bottom_mm2, top_pct, bottom_pct, top_fills, bottom_fills}
"""
import json
import sys
from pathlib import Path

import numpy as np


def load_records(path: Path):
    txt = path.read_text(encoding="utf-8", errors="replace")
    for line in txt.splitlines():
        line = line.strip()
        if not line:
            continue
        payload = line.split('||', 1)[1] if '||' in line else line
        payload = payload.rstrip('|')
        try:
            yield json.loads(payload)
        except Exception:
            # 可能是文本节点包装：取第一个 '{' 到最后一个 '}'
            a, b = line.find("{"), line.rfind("}")
            if a >= 0 and b > a:
                try:
                    yield json.loads(line[a : b + 1])
                except Exception:
                    continue


def poly_area(pts):
    x = np.array([p[0] for p in pts], dtype=float)
    y = np.array([p[1] for p in pts], dtype=float)
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def rasterize(polys, x0, y0, w, h, res):
    gw, gh = int(w / res) + 2, int(h / res) + 2
    img = np.zeros((gh, gw), dtype=bool)
    for pts in polys:
        if len(pts) < 3:
            continue
        xs = np.array([p[0] for p in pts], float)
        ys = np.array([p[1] for p in pts], float)
        minx, maxx = xs.min(), xs.max()
        miny, maxy = ys.min(), ys.max()
        i0 = max(0, int((minx - x0) / res)); i1 = min(gw - 1, int((maxx - x0) / res) + 1)
        j0 = max(0, int((miny - y0) / res)); j1 = min(gh - 1, int((maxy - y0) / res) + 1)
        if i1 <= i0 or j1 <= j0:
            continue
        gx = x0 + (np.arange(i0, i1 + 1) + 0.5) * res
        gy = y0 + (np.arange(j0, j1 + 1) + 0.5) * res
        X, Y = np.meshgrid(gx, gy)
        inside = np.zeros(X.shape, bool)
        n = len(pts)
        for k in range(n):
            x1, y1 = pts[k]
            x2, y2 = pts[(k + 1) % n]
            cond = ((y1 > Y) != (y2 > Y))
            with np.errstate(divide="ignore", invalid="ignore"):
                xint = (x2 - x1) * (Y - y1) / (y2 - y1) + x1
            inside ^= cond & (X < xint)
        img[j0 : j1 + 1, i0 : i1 + 1] |= inside
    return float(img.sum()) * res * res


def main():
    path = Path(sys.argv[1])
    res = 0.1
    if "--res" in sys.argv:
        res = float(sys.argv[sys.argv.index("--res") + 1])
    fills = {"top": [], "bottom": []}
    xs, ys = [], []
    for rec in load_records(path):
        if not isinstance(rec, dict) or rec.get("type") not in ("FILL", "POLY"):
            continue
        layer = rec.get("layer")
        pts = rec.get("points") or rec.get("polygon")
        if not pts:
            continue
        # epcb2 点可能是 [x,y] 或 {x,y}
        pp = [[p[0], p[1]] if isinstance(p, (list, tuple)) else [p["x"], p["y"]] for p in pts]
        key = "top" if layer in (1, "1", "TOP") else "bottom"
        fills[key].append(pp)
        xs += [p[0] for p in pp]; ys += [p[1] for p in pp]
    if not xs:
        print(json.dumps({"error": "no FILL polygons found", "path": str(path)}))
        return
    x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    # 板框按 10% padding 估算（FILL 通常贴着板框铺）
    pad = 0.05 * max(x1 - x0, y1 - y0)
    bx0, by0 = x0 - pad, y0 - pad
    bw, bh = (x1 - x0) + 2 * pad, (y1 - y0) + 2 * pad
    area = bw * bh
    out = {"path": str(path), "board_mm2_est": round(area, 1), "res_mm": res,
           "top_fills": len(fills["top"]), "bottom_fills": len(fills["bottom"])}
    for k in ("top", "bottom"):
        if fills[k]:
            a = rasterize(fills[k], bx0, by0, bw, bh, res)
            out[f"{k}_mm2"] = round(a, 1)
            out[f"{k}_pct"] = round(100 * a / area, 1)
        else:
            out[f"{k}_mm2"], out[f"{k}_pct"] = 0.0, 0.0
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
