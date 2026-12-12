// THT 焊盘泪滴：在焊盘中心与出线方向的反向加一段加宽短线。
// 用法：node eda.js run --dir cases/A/out --file tools/teardrops.js --pcb --save
const pads = await eda.pcb_PrimitivePad.getAll();
const lines = await eda.pcb_PrimitiveLine.getAll();

function padBox(p) {
  let w = 0, h = 0;
  const raw = p.getState_Pad ? p.getState_Pad() : null;
  const arr = Array.isArray(raw) ? raw
            : (() => { try { return JSON.parse(raw); } catch (e) { return null; } })();
  if (Array.isArray(arr)) {
    const kind = String(arr[0] || '').toUpperCase();
    if (kind === 'RECT' || kind === 'CIRCLE' || kind === 'ELLIPSE' || kind === 'OVAL') {
      w = Number(arr[1]) || 0; h = Number(arr[2]) || 0;
    }
  }
  if (!w || !h) return null;            // 异形焊盘跳过，宁可不动
  return { w, h };
}

const list = [];
for (const p of pads) {
  const box = padBox(p);
  if (!box) continue;
  const net = (p.getState_Net ? p.getState_Net() : '') || '';
  if (!net) continue;
  list.push({ x: p.getState_X(), y: p.getState_Y(), w: box.w, h: box.h, net });
}

let added = 0, skipped = 0;
const made = [];
for (const l of lines) {
  const net = (l.getState_Net ? l.getState_Net() : '') || '';
  if (!net) continue;
  const lw = l.getState_LineWidth ? (l.getState_LineWidth() || 10) : 10;
  const lay = l.getState_Layer ? l.getState_Layer() : 1;
  const sx = l.getState_StartX(), sy = l.getState_StartY();
  const ex = l.getState_EndX(), ey = l.getState_EndY();
  for (const [px, py, ox, oy] of [[sx, sy, ex, ey], [ex, ey, sx, sy]]) {
    const cand = list.filter(p => p.net === net);
    let best = null, bestD = 1e9;
    for (const p of cand) {
      const d = Math.hypot(px - p.x, py - p.y);
      const reach = Math.max(p.w, p.h) / 2 + 3;
      if (d <= reach && d < bestD) { best = p; bestD = d; }
    }
    if (!best) continue;
    const dx = ox - best.x, dy = oy - best.y;
    const len = Math.hypot(dx, dy);
    if (len < 1) { skipped++; continue; }
    const ux = dx / len, uy = dy / len;
    const r = Math.min(best.w, best.h) / 2;
    const A = __args || {};
    const w = Math.max(lw + (A.wadd || 4), Math.min(r * (A.wmul || 1.1), A.wcap || 18));
    const inner = (bestD < 1) ? r * 0.15 : r * 0.55;
    const from = [best.x + ux * inner, best.y + uy * inner];
    const to = [best.x + ux * (inner + Math.max(6, r * 0.45)), best.y + uy * (inner + Math.max(6, r * 0.45))];
    const key = from.map(v => v.toFixed(2)).join(',') + '>' + to.map(v => v.toFixed(2)).join(',') + '@' + lay;
    if (made.includes(key)) { skipped++; continue; }
    await eda.pcb_PrimitiveLine.create(net, lay, from[0], from[1], to[0], to[1], w);
    made.push(key); added++;
  }
}
return { pads: list.length, teardrops: added, skipped };
