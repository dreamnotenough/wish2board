// ⚠️ 实验性：单跑会破坏客户端 DRC（A 板 69 个泪滴 → 102 条违例，
//   类型为 Fill Region to Track / Fill Region to Fill Region）。
//   原因：泪滴多边形越过焊盘的 pour 净空环，落在 GND 铺铜上，拓扑上变成异网重叠；
//   正解是「泪滴 → 以泪滴为障碍重新铺铜」两步走（pour_fill 需支持把顶层 FILL 当障碍）。
//   目前仅保留算法供后续接入，不要直接跑进交付链路。
// 泪滴：在「走线端点落在同网焊盘/过孔上」处，补一块四边形铜皮（pad 边 → 线宽的收口）。
// 形状用多边形源数组描述（[x1,y1,'L',x2,y2,...,x1,y1]），直接 pcb_PrimitiveFill 落盘。
// 参数：A = { maxWidth: 30, lenFactor: 1.6, minLen: 12, maxPerBoard: 400, dry: false }
const A = (typeof __ARGS !== 'undefined' && __ARGS) ? __ARGS : {};
const MAXW = A.maxWidth != null ? A.maxWidth : 30;      // 只给 ≤ 该线宽的走线做泪滴
const LF = A.lenFactor != null ? A.lenFactor : 1.6;     // 泪滴长度 = 焊盘半径 × LF
const MINL = A.minLen != null ? A.minLen : 12;
const CAP = A.maxPerBoard != null ? A.maxPerBoard : 400;
const MIN_ALLOW = A.minAllowed != null ? A.minAllowed : 5;   // 允许的净空余量下限（mil）
const DRY = !!A.dry;

const pads = ((await eda.pcb_PrimitivePad.getAll()) || []);
const vias = ((await eda.pcb_PrimitiveVia.getAll()) || []);
const lines = ((await eda.pcb_PrimitiveLine.getAll()) || []);
const report = { ok: true, created: 0, skipped: 0, pairs: 0, samples: [], boxes: [] };
const placed = [];   // 已放泪滴的 bbox，用来避免泪滴之间相撞

function padInfo(p) {
  let st = {};
  try { st = JSON.parse(p.getState_Pad()); } catch (e) { st = {}; }
  const w = Number(st.width) || 60, h = Number(st.height) || 60;
  return { x: p.getState_X(), y: p.getState_Y(), r: Math.max(w, h) / 2,
           net: p.getState_Net(), layer: p.getState_Layer(), hole: p.getState_Hole ? p.getState_Hole() : null };
}

const padList = pads.map(padInfo).filter(p => p.net);
const viaList = vias.map(v => ({ x: v.getState_X(), y: v.getState_Y(),
                                 r: (v.getState_Diameter() || 24) / 2,
                                 net: v.getState_Net() }));

function targetsFor(net, layer) {
  const out = [];
  for (const p of padList) {
    if (p.net !== net) continue;
    if (p.layer !== layer && !p.hole) continue;
    out.push(p);
  }
  for (const v of viaList) if (v.net === net) out.push(v);
  return out;
}

function segDistP(px, py, x1, y1, x2, y2) {
  const dx = x2 - x1, dy = y2 - y1;
  const L2 = dx * dx + dy * dy;
  let t = L2 > 0 ? ((px - x1) * dx + (py - y1) * dy) / L2 : 0;
  t = Math.max(0, Math.min(1, t));
  return Math.hypot(px - (x1 + t * dx), py - (y1 + t * dy));
}

function polyFor(cx, cy, r, ux, uy, L, w, bw) {
  const px = -uy, py = ux;                 // 垂直方向
  const bx = cx + ux * r * 0.9, by = cy + uy * r * 0.9;
  const tx = cx + ux * (r + L), ty = cy + uy * (r + L);
  const half = w / 2 + 1;
  const pts = [
    bx + bw * px, by + bw * py,
    'L', tx + half * px, ty + half * py,
    tx - half * px, ty - half * py,
    bx - bw * px, by - bw * py,
    bx + bw * px, by + bw * py,
  ];
  return pts;
}

outer:
for (const l of lines) {
  const net = l.getState_Net ? l.getState_Net() : '';
  const layer = l.getState_Layer();
  const w = l.getState_LineWidth() || 10;
  if (!net || w > MAXW) continue;
  const segs = [
    [l.getState_StartX(), l.getState_StartY(), l.getState_EndX(), l.getState_EndY()],
  ];
  const tg = targetsFor(net, layer);
  for (const [sx, sy, ex, ey] of segs) {
    for (const [P, Q] of [[[sx, sy], [ex, ey]], [[ex, ey], [sx, sy]]]) {
      const [jx, jy] = P, [ox, oy] = Q;
      let hit = null;
      for (const t of tg) {
        const d = Math.hypot(jx - t.x, jy - t.y);
        if (d <= t.r + 2.5) { hit = t; break; }
      }
      if (!hit) continue;
      report.pairs++;
      if (report.created >= CAP) break outer;
      const dx = ox - hit.x, dy = oy - hit.y;
      const len = Math.hypot(dx, dy) || 1;
      const ux = dx / len, uy = dy / len;
      if (len < hit.r * 1.2) { report.skipped++; continue; }
      // 邻网（同层）距离必须大于 焊盘半径 + 10 mil，否则不做泪滴，免得压到旁边的线/焊盘
      let near = 1e9;
      for (const q of padList) {
        if (q.net === net || (q.layer !== layer && !q.hole)) continue;
        near = Math.min(near, Math.hypot(q.x - hit.x, q.y - hit.y) - q.r);
      }
      for (const v of viaList) {
        if (v.net === net) continue;
        near = Math.min(near, Math.hypot(v.x - hit.x, v.y - hit.y) - v.r);
      }
      for (const l of lines) {
        if ((l.getState_Net ? l.getState_Net() : '') === net) continue;
        if (l.getState_Layer() !== layer) continue;
        const d2 = segDistP(hit.x, hit.y, l.getState_StartX(), l.getState_StartY(), l.getState_EndX(), l.getState_EndY());
        near = Math.min(near, d2 - (l.getState_LineWidth() || 10) / 2);
      }
      // 动态闸门：可用余量 = 到邻网铜的距离 − 焊盘半径 − 6 mil 规则 − 1 mil 余量
      const allowed = near - hit.r - 7;
      if (allowed < MIN_ALLOW) { report.skipped++; continue; }
      const L = Math.min(Math.min(Math.max(hit.r * LF, MINL), len * 0.6), allowed * 0.8);
      const bw = Math.min(hit.r * 0.55, Math.max(4, allowed * 0.45));
      if (L < 4 || bw < 3) { report.skipped++; continue; }
      if (report.samples.length < 6) report.samples.push({
        pad: [Math.round(hit.x), Math.round(hit.y)], r: Math.round(hit.r),
        net: net, layer: layer, w: w, end: [Math.round(jx), Math.round(jy)], other: [Math.round(ox), Math.round(oy)]
      });
      if (DRY) { report.created++; continue; }
      try {
        const pts = polyFor(hit.x, hit.y, hit.r, ux, uy, L, w, bw);
        const txs = [], tys = [];
        for (let i = 0; i < pts.length; i += 2) { txs.push(pts[i]); tys.push(pts[i + 1]); }
        // 障碍用「外接正方形（焊盘中心 ± 最大顶点距离）」而不是 bbox：
        // 斜置四边形按 bbox 在某个轴向会算窄，导致铺铜漏挖（L 板单条 Fill→Fill 的成因）。
        let rad = 0;
        for (let i = 0; i < txs.length; i++) rad = Math.max(rad, Math.hypot(txs[i] - hit.x, tys[i] - hit.y));
        const bb = [hit.x - rad, hit.y - rad, hit.x + rad, hit.y + rad];
        // 与已放泪滴保持 ≥6 mil（客户端规则），否则跳过
        let clash = false;
        for (const q of placed) {
          const dx = Math.max(0, Math.max(q[0] - bb[2], bb[0] - q[2]));
          const dy = Math.max(0, Math.max(q[1] - bb[3], bb[1] - q[3]));
          if (Math.hypot(dx, dy) < 6) { clash = true; break; }
        }
        if (clash) { report.skipped++; continue; }
        const poly = eda.pcb_MathPolygon.createPolygon(pts);
        const f = await eda.pcb_PrimitiveFill.create(layer, poly, net, 0, 10, false);
        if (f) {
          report.created++;
          const xs = [], ys = [];
          for (let i = 0; i < pts.length; i += 2) { xs.push(pts[i]); ys.push(pts[i + 1]); }
          report.boxes.push([bb[0], bb[1], bb[2], bb[3], layer]);
          placed.push(bb);
        } else report.skipped++;
      } catch (e) { report.skipped++; }
    }
  }
}
if (!DRY) await eda.pcb_Document.save();
if (typeof console !== 'undefined') console.log('BOXES=' + JSON.stringify(report.boxes || []));
return report;
