#!/usr/bin/env python3
"""把网格铺铜 FILL（5 mil 台阶）平滑成少点大边多边形。

读 <dir>/pcb/PCB1.epcb2，对所有 layerId in (1,2) 且 netName=GND 的 FILL：
  1) 取出 path[0] 扁平环 [x,y,'L',x,y,...]
  2) 闭合环（首尾同点）
  3) Douglas-Peucker 简化（epsilon 默认 3.5 mil）
  4) 写回，保持记录其余字段不变
用法: python tools/fill_smooth.py cases/A/out [--eps 3.5] [--dry-run]
"""
import json, sys, pathlib, argparse

def ring_to_pts(ring):
    pts = []
    i = 0
    while i < len(ring):
        if isinstance(ring[i], str):
            i += 1; continue
        pts.append((float(ring[i]), float(ring[i+1]))); i += 2
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts = pts[:-1]
    return pts

def dp(pts, eps):
    if len(pts) < 3: return pts
    # closed ring: split at farthest pair for stability -> simple: run on open list then close
    def dp_open(p):
        if len(p) < 3: return p
        (x1,y1),(x2,y2) = p[0], p[-1]
        dx, dy = x2-x1, y2-y1
        L = (dx*dx+dy*dy) ** 0.5 or 1e-9
        dmax, idx = 0.0, 0
        for i in range(1, len(p)-1):
            x0, y0 = p[i]
            d = abs(dy*(x0-x1) - dx*(y0-y1)) / L
            if d > dmax: dmax, idx = d, i
        if dmax > eps:
            a = dp_open(p[:idx+1]); b = dp_open(p[idx:])
            return a[:-1] + b
        return [p[0], p[-1]]
    # 闭环：取距首点最远的点作第二锚点，拆成两段分别 DP 再拼接
    (x0, y0) = pts[0]
    far, idx = -1.0, 1
    for i, (x, y) in enumerate(pts):
        d = (x - x0) ** 2 + (y - y0) ** 2
        if d > far:
            far, idx = d, i
    if idx == 0 or idx >= len(pts) - 1:
        return dp_open(pts + [pts[0]])[:-1]
    a = dp_open(pts[:idx + 1])
    b = dp_open(pts[idx:] + [pts[0]])
    return a[:-1] + b[:-1]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dir'); ap.add_argument('--eps', type=float, default=3.5)
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    p = pathlib.Path(a.dir) / 'pcb' / 'PCB1.epcb2'
    lines = p.read_text(encoding='utf-8', errors='ignore').splitlines(True)
    out = []; stat = {}
    for l in lines:
        if '"type":"FILL"' not in l or '}||{' not in l:
            out.append(l); continue
        head, _, rest = l.partition('}||{')
        body = '{' + rest.rstrip('\r\n')
        if body.endswith('|'): body = body[:-1]
        try: j = json.loads(body)
        except Exception: out.append(l); continue
        if j.get('layerId') in (1, 2) and j.get('netName') == 'GND':
            before = 0; after = 0
            new_paths = []
            for ring in j.get('path') or []:
                pts = ring_to_pts(ring)
                before += len(pts)
                s = dp(pts, a.eps)
                after += len(s)
                flat = []
                for k, (x, y) in enumerate(s):
                    if k == 0: flat += [round(x, 2), round(y, 2), 'L']
                    else: flat += [round(x, 2), round(y, 2)]
                flat += [round(s[0][0], 2), round(s[0][1], 2)]
                new_paths.append(flat)
            j['path'] = new_paths
            stat[j['layerId']] = stat.get(j['layerId'], [0, 0, 0])
            stat[j['layerId']][0] += 1
            stat[j['layerId']][1] += before
            stat[j['layerId']][2] += after
            out.append(head + '}||{' + json.dumps(j, ensure_ascii=False, separators=(',', ':')) + '|\n')
        else:
            out.append(l)
    print('layers', {k: {'fills': v[0], 'pts_before': v[1], 'pts_after': v[2]} for k, v in stat.items()})
    if not a.dry_run:
        p.write_text(''.join(out), encoding='utf-8')
        print('written', p, p.stat().st_size)
    else:
        print('dry-run only')

if __name__ == '__main__':
    main()
