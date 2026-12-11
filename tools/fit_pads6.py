#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""只收敛「走线 vs 异网焊盘」的间距到客户端 Safe Spacing 6 mil（焊盘间距），
不碰走线之间（本地按 4 mil 已过）。用于客户端 JLC 规则集的近失.

用法: python tools/fit_pads6.py --epcb <pcb> --pads <pads.json> [--gap 6] [--min-w 8] [--apply]
"""
from __future__ import annotations
import argparse, json, math
from pathlib import Path

def rect_pad(p):
    x, y = float(p['x']), float(p['y'])
    w, h = (float(p['pad'][1]), float(p['pad'][2])) if p.get('pad') else (40.0, 40.0)
    if p.get('pad') and p['pad'][0] in ('CIRCLE', 'OVAL'):
        d = max(w, h)
        return (x - d / 2, y - d / 2, x + d / 2, y + d / 2)
    return (x - w / 2, y - h / 2, x + w / 2, y + h / 2)

def dist_seg_rect(x1, y1, x2, y2, r):
    """点到矩形距离的近似：采样 + 端点，够用（栅格 1 mil）。"""
    best = 1e9
    n = max(2, int(math.hypot(x2 - x1, y2 - y1)) + 1)
    for i in range(n + 1):
        t = i / n
        x = x1 + (x2 - x1) * t; y = y1 + (y2 - y1) * t
        dx = max(r[0] - x, 0, x - r[2]); dy = max(r[1] - y, 0, y - r[3])
        best = min(best, math.hypot(dx, dy))
    return best

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--epcb', required=True); ap.add_argument('--pads', required=True)
    ap.add_argument('--gap', type=float, default=6.0); ap.add_argument('--min-w', type=float, default=8.0)
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()
    pads = json.loads(Path(a.pads).read_text(encoding='utf-8'))
    pads = (pads.get('value') or pads)['pads']
    prec = [(p, rect_pad(p)) for p in pads]
    p = Path(a.epcb); raw = p.read_text(encoding='utf-8', errors='replace').splitlines(True)
    out = []; changed = 0; samples = []
    for ln in raw:
        if not ln.startswith('{"type":"LINE"'):
            out.append(ln); continue
        head, body = ln.split('||', 1)
        d = json.loads(body.strip().rstrip('|'))
        net = d.get('netName'); lay = d.get('layerId')
        x1, y1, x2, y2 = d['startX'], d['startY'], d['endX'], d['endY']
        w = float(d.get('width') or 10)
        worst = None
        for pd, r in prec:
            if pd.get('net') == net or not pd.get('net'):
                continue
            if lay not in (1, 2):
                continue
            if pd.get('layer') not in (lay, 12) and pd.get('layer') is not None:
                continue
            g = dist_seg_rect(x1, y1, x2, y2, r) - w / 2
            if worst is None or g < worst[0]:
                worst = (g, pd)
        if worst and worst[0] < a.gap:
            need = a.gap - worst[0]
            nw = max(a.min_w, w - 2 * need - 0.05)
            if nw < w - 0.01:
                d['width'] = round(nw, 2)
                ln = head + '||' + json.dumps(d) + '|\n'
                changed += 1
                if len(samples) < 8:
                    samples.append({'net': net, 'pad': [worst[1].get('ref'), worst[1].get('num')],
                                    'gap': round(worst[0], 2), 'w': round(w, 2), 'new': round(nw, 2)})
        out.append(ln)
    print(json.dumps({'changed': changed, 'samples': samples}, ensure_ascii=False))
    if a.apply:
        p.write_text(''.join(out), encoding='utf-8'); print('applied')

if __name__ == '__main__':
    main()
