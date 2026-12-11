#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""清理孤立铜（铺铜碎片、孤立缝合孔）并给孤立的 GND 焊盘补一小段 24 mil 短桩。

用法:
  python tools/pour_repair.py --epcb cases/E/out/pcb/PCB1.epcb2 [--apply] [--stub 40]

判定（全部按 GND 网）：
  · 节点 = FILL 矩形(层1/2) / PAD / LINE / VIA；bbox 相交（外扩 2 mil）即连通；
  · VIA 跨层，把上下层并到一个图里；
  · 不含任何 PAD / LINE 端点的连通块 = 孤立铜 → 删（FILL/VIA）；
  · 修完之后仍不被任何 FILL/LINE/VIA 覆盖的 GND PAD → 从中心往最近的 FILL 边打一段短桩。
"""
from __future__ import annotations
import argparse, json, math
from pathlib import Path

def rec(line: str):
    if '||' not in line:
        return None
    t = line.split('"type":"', 1)[1].split('"', 1)[0] if '"type":"' in line else None
    try:
        body = json.loads(line.split('||', 1)[1].strip().rstrip('|'))
    except Exception:
        return None
    return t, body

def rect_of(kind, b):
    if kind == 'FILL':
        p = b.get('path') or []
        if p and isinstance(p[0], list) and p[0] and p[0][0] == 'R':
            _, x, y, w, h, _, _ = p[0]
            return (min(x, x + w), min(y, y + h), max(x, x + w), max(y, y + h))
        return None
    if kind == 'PAD':
        pad = b.get('pad') or []
        if len(pad) >= 3 and pad[0] in ('RECT', 'OVAL'):
            w, h = float(pad[1]), float(pad[2])
        else:
            w = h = 40.0
        x, y = float(b['x']), float(b['y'])
        return (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
    if kind == 'VIA':
        d = float(b.get('viaDiameter') or 24)
        x, y = float(b['centerX']), float(b['centerY'])
        return (x - d / 2, y - d / 2, x + d / 2, y + d / 2)
    return None

def lines_bbox(b):
    if 'startX' not in b:
        return None, []
    xs = [float(b['startX']), float(b['endX'])]
    ys = [float(b['startY']), float(b['endY'])]
    w = float(b.get('width') or 10) / 2
    return (min(xs) - w, min(ys) - w, max(xs) + w, max(ys) + w), list(zip(xs, ys))

def hit(a, b, tol=2.0):
    return not (a[2] + tol < b[0] or b[2] + tol < a[0] or a[3] + tol < b[1] or b[3] + tol < a[1])

class DSU:
    def __init__(s, n): s.p = list(range(n))
    def f(s, x):
        while s.p[x] != x:
            s.p[x] = s.p[s.p[x]]; x = s.p[x]
        return x
    def u(s, a, b):
        a, b = s.f(a), s.f(b)
        if a != b: s.p[b] = a

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--epcb', required=True)
    ap.add_argument('--pads', required=True)
    ap.add_argument('--stub', type=float, default=40.0)
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()
    p = Path(a.epcb)
    raw = p.read_text(encoding='utf-8', errors='replace').splitlines(True)

    pads_path = a.pads
    pads = []
    if pads_path:
        d = json.loads(Path(pads_path).read_text(encoding='utf-8'))
        pads = (d.get('value') or d)['pads']
    items = []  # (idx, kind, body, layer, bbox, is_gnd)
    for i, ln in enumerate(raw):
        r = rec(ln)
        if not r: continue
        k, b = r
        if k not in ('FILL', 'LINE', 'VIA'): continue
        lay = b.get('layerId', b.get('layer'))
        if k == 'LINE':
            bb, _ = lines_bbox(b)
        else:
            bb = rect_of(k, b)
        if bb is None: continue
        items.append([i, k, b, lay, bb, (b.get('netName') or b.get('net') or '') == 'GND'])

    for pd in pads:
        if pd.get('net') != 'GND':
            continue
        w, h = (float(pd['pad'][1]), float(pd['pad'][2])) if pd.get('pad') else (40.0, 40.0)
        x, y = float(pd['x']), float(pd['y'])
        lay = pd['layer'] if pd.get('hole') is None else 'TH'
        items.append([None, 'PAD', {'ref': pd.get('ref'), 'num': pd.get('num'), 'x': x, 'y': y},
                      lay, (x - w / 2, y - h / 2, x + w / 2, y + h / 2), True])
    gnd = [it for it in items if it[5]]
    dsu = DSU(len(gnd))
    for i in range(len(gnd)):
        for j in range(i + 1, len(gnd)):
            li, lj = gnd[i][3], gnd[j][3]
            if li in (1, 2) and lj in (1, 2) and li != lj:
                continue  # 不同层：不连通（VIA 记为跨层，不参与此分支）
            if hit(gnd[i][4], gnd[j][4]):
                dsu.u(i, j)
    groups = {}
    for i, it in enumerate(gnd):
        groups.setdefault(dsu.f(i), []).append(it)
    isolated = []
    for root, members in groups.items():
        if any(m[1] in ('PAD', 'LINE') for m in members):
            continue
        isolated += members
    dead = [m for m in isolated if m[1] in ('FILL', 'VIA')]

    # 孤立 GND 焊盘 → 补短桩到最近的 FILL
    fills = [it for it in gnd if it[1] == 'FILL']
    stubs = []
    byidx = {id(m): m for m in gnd}
    for root, members in groups.items():
        for m in members:
            if m[1] != 'PAD':
                continue
            if any(x[1] in ('FILL', 'LINE', 'VIA') and x is not m for x in members):
                continue
            px = float(m[2]['x']); py = float(m[2]['y'])
            best = None
            for f in fills:
                if f[3] != m[3] and m[3] not in (1, 2):
                    pass
                a1, b1, c1, d1 = f[4]
                dx = max(a1 - px, 0, px - c1); dy = max(b1 - py, 0, py - d1)
                dist = math.hypot(dx, dy)
                if best is None or dist < best[0]:
                    best = (dist, f)
            if best and best[0] <= a.stub:
                f = best[1]
                a1, b1, c1, d1 = f[4]
                tx = min(max(px, a1), c1); ty = min(max(py, b1), d1)
                stubs.append((m, (px, py), (tx, ty)))

    print(json.dumps({
        'gnd_objects': len(gnd), 'groups': len(groups),
        'isolated_objects': [(m[1], (m[2].get('id') if m[1] != 'LINE' else None)) for m in isolated],
        'delete': [(m[1], m[2].get('id')) for m in dead],
        'stubs': [{'pad': [m[2].get('ref'), m[2].get('num')], 'from': [round(x, 1), round(y, 1)],
                   'to': [round(q, 1), round(r, 1)], 'dist': round(math.hypot(q - x, r - y), 1)}
                  for m, (x, y), (q, r) in stubs],
    }, ensure_ascii=False, indent=1))
    if not a.apply:
        return
    drop = {m[0] for m in dead}
    out = [ln for i, ln in enumerate(raw) if i not in drop]
    for m, (x, y), (q, r) in stubs:
        body = {'groupId': 0, 'netName': 'GND', 'layerId': m[3] if m[3] in (1, 2) else 1,
                'width': 24, 'path': [[round(x, 3), round(y, 3), 'L', round(q, 3), r]],
                'locked': False, 'zIndex': 40}
        out.append('{"type":"LINE","ticket":900,"id":"pr' + str(len(out)) + '"}||' + json.dumps(body) + '|\n')
    p.write_text(''.join(out), encoding='utf-8')
    print('applied: -%d lines, +%d stubs' % (len(drop), len(stubs)))

if __name__ == '__main__':
    main()
