// 实验结论（2026-12-10）：几何简化版泪滴会在大焊盘旁形成「鼓包」，比不画更乱；保留作实验，不进交付链路。
// 给「走线接到焊盘」的落点补泪滴（用 FILL 多边形画，API 无 TEARDROP 创建口）
// 运行：node <skill>/scripts/eda.js run --dir <project> --file tools/teardrops.js --pcb --save
// 参数：{ maxGap: 6, grow: 0.9, tipScale: 0.55, dryRun: false }
const A = (typeof args !== 'undefined' && args) ? args : (typeof __ARGS !== 'undefined' ? __ARGS : {});
const MAXGAP = A.maxGap != null ? A.maxGap : 6;
const GROW = A.grow != null ? A.grow : 0.9;
const TIP = A.tipScale != null ? A.tipScale : 0.55;
const DRY = !!A.dryRun;

const pads = await eda.pcb_PrimitivePad.getAll();
const lines = await eda.pcb_PrimitiveLine.getAll();

function padBox(p) {
  let w = 0, h = 0;
  const arr = (() => { try { return JSON.parse(p.getState_Pad()); } catch (e) { return null; } })();
  if (Array.isArray(arr)) {
    const kind = String(arr[0] || '').toUpperCase();
    if (kind === 'RECT' || kind === 'CIRCLE' || kind === 'ELLIPSE' || kind === 'OVAL') {
      w = Number(arr[1]) || 0; h = Number(arr[2]) || 0;
    } else {
      const nums = arr.slice(1).filter(v => typeof v === 'number');
      for (let k = 0; k + 1 < nums.length; k += 2) {
        w = Math.max(w, Math.abs(nums[k]) * 2); h = Math.max(h, Math.abs(nums[k + 1]) * 2);
      }
    }
  }
  if (!w || !h) { w = 80; h = 80; }
  return { w, h };
}

const P = [];
for (const p of pads) {
  const x = p.getState_X(), y = p.getState_Y();
  const net = p.getState_Net ? p.getState_Net() : '';
  if (!net) continue;
  const b = padBox(p);
  const layer = p.getState_Layer ? p.getState_Layer() : 1;
  P.push({ id: p.getState_PrimitiveId(), x, y, net, layer, hw: b.w / 2, hh: b.h / 2 });
}

const created = [];
const out = { pads: P.length, lines: lines.length, teardrops: 0, skipped: 0 };

for (const l of lines) {
  const net = l.getState_Net ? l.getState_Net() : '';
  if (!net) continue;
  const layer = l.getState_Layer();
  if (layer !== 1 && layer !== 2) continue;
  const w = l.getState_LineWidth ? l.getState_LineWidth() : 10;
  const x1 = l.getState_StartX(), y1 = l.getState_StartY();
  const x2 = l.getState_EndX(), y2 = l.getState_EndY();
  const n = P.filter(p => p.net === net && (p.layer === layer || p.layer === 0 || p.layer === 2));
  for (const [ex, ey, ox, oy] of [[x1, y1, x2, y2], [x2, y2, x1, y1]]) {
    // 端点落在焊盘盒内？
    let hit = null;
    for (const p of n) {
      if (Math.abs(ex - p.x) <= p.hw + MAXGAP && Math.abs(ey - p.y) <= p.hh + MAXGAP) { hit = p; break; }
    }
    if (!hit) continue;
    const dx = ox - hit.x, dy = oy - hit.y;
    const d = Math.hypot(dx, dy) || 1;
    const ux = dx / d, uy = dy / d;
    const px = -uy, py = ux;
    // 焊盘沿走线方向的半长（矩形近似），以及垂直半宽
    const halfAlong = Math.abs(ux) * hit.hw + Math.abs(uy) * hit.hh;
    const halfPerp = Math.abs(px) * hit.hw + Math.abs(py) * hit.hh;
    const pe = [hit.x + ux * (halfAlong * GROW), hit.y + uy * (halfAlong * GROW)];
    const tipD = Math.min(d, Math.max(w, halfAlong + w * 1.5));
    const tip = [hit.x + ux * tipD * TIP + ux * w * 0.2, hit.y + uy * tipD * TIP + uy * w * 0.2];
    const hp = Math.max(w * 0.5, halfPerp * 0.55);
    const pts = [
      [tip[0] + px * w * 0.5, tip[1] + py * w * 0.5],
      [pe[0] + px * hp, pe[1] + py * hp],
      [pe[0] - px * hp, pe[1] - py * hp],
      [tip[0] - px * w * 0.5, tip[1] - py * w * 0.5],
    ];
    if (DRY) { out.teardrops++; continue; }
    const src = [pts[0][0], pts[0][1], 'L', pts[1][0], pts[1][1], 'L', pts[2][0], pts[2][1], 'L', pts[3][0], pts[3][1], 'L', pts[0][0], pts[0][1]];
    const poly = eda.pcb_MathPolygon.createPolygon(src);
    if (!poly) { out.skipped++; continue; }
    const f = await eda.pcb_PrimitiveFill.create(layer, poly, net, 0, 10, false);
    if (f) { out.teardrops++; created.push(f.getState_PrimitiveId()); } else out.skipped++;
  }
}

if (!DRY && created.length) {
  try { await eda.pcb_Document.save(); } catch (e) { out.saveError = String(e); }
}
out.createdIds = created.slice(0, 200);
return out;
