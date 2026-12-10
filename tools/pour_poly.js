// 多边形铺铜：按栅格算「该铺/不该铺」→ 取轮廓 → RDP 简化成带 45° 斜边的多边形 → 用 FILL 一次画一整块
// 与 pour_fill.js 的区别：不再拼矩形，而是每个连通区一个多边形（孔洞先开一条通道并到外边界）。
// 运行：node <skill>/scripts/eda.js run --dir <project> --file tools/pour_poly.js --pcb --save
// 参数：{ w,h,inset:10,grid:5,clear:12,layers:[1,2],net:'GND',thermal:true,simplify:4,dryRun:false }
const A = (typeof CONFIG !== 'undefined' && CONFIG) ? CONFIG : {};
const BW = A.w || 2150, BH = A.h || 1250;
const INSET = A.inset != null ? A.inset : 10;
const GRID = A.grid || 5;
const CLEAR = A.clear != null ? A.clear : 12;
const SIMP = A.simplify != null ? A.simplify : 4;
const DRY = !!A.dryRun;
const targets = A.planes ? A.planes.map(p => ({ layer: p.layer, net: p.net || 'GND' }))
  : (A.layers || [1, 2]).map(l => ({ layer: l, net: A.net || 'GND' }));

const nx = Math.floor((BW - 2 * INSET) / GRID);
const ny = Math.floor((BH - 2 * INSET) / GRID);
const x0 = INSET, y0 = INSET;

const pads = await eda.pcb_PrimitivePad.getAll();
const lines = await eda.pcb_PrimitiveLine.getAll();
const vias = await eda.pcb_PrimitiveVia.getAll();
const segDist = (px, py, x1, y1, x2, y2) => {
  const dx = x2 - x1, dy = y2 - y1, L2 = dx * dx + dy * dy;
  let t = L2 > 0 ? ((px - x1) * dx + (py - y1) * dy) / L2 : 0;
  t = Math.max(0, Math.min(1, t));
  return Math.hypot(px - (x1 + t * dx), py - (y1 + t * dy));
};
function padBox(p) {
  let w = 0, h = 0;
  const arr = (() => { try { return JSON.parse(p.getState_Pad()); } catch (e) { return null; } })();
  if (Array.isArray(arr)) {
    const kind = String(arr[0] || '').toUpperCase();
    if (['RECT', 'CIRCLE', 'ELLIPSE', 'OVAL'].includes(kind)) { w = +arr[1] || 0; h = +arr[2] || 0; }
    else { const nums = arr.slice(1).filter(v => typeof v === 'number'); for (let k = 0; k + 1 < nums.length; k += 2) { w = Math.max(w, Math.abs(nums[k]) * 2); h = Math.max(h, Math.abs(nums[k + 1]) * 2); } }
  }
  if (!w || !h) { w = 80; h = 80; }
  return { w, h };
}
function buildObstacles(NET, layer) {
  const boxes = [], segs = [], circles = [];
  for (const p of pads) {
    if ((p.getState_Net ? p.getState_Net() : '') === NET) continue;
    const hole = p.getState_Hole ? p.getState_Hole() : null;
    if (!hole && p.getState_Layer() !== layer) continue;
    const b = padBox(p), half = Math.max(b.w, b.h) / 2 + CLEAR;
    const x = p.getState_X(), y = p.getState_Y();
    boxes.push({ x1: x - half, x2: x + half, y1: y - half, y2: y + half });
  }
  for (const l of lines) {
    if ((l.getState_Net ? l.getState_Net() : '') === NET) continue;
    if (l.getState_Layer() !== layer) continue;
    segs.push({ x1: l.getState_StartX(), y1: l.getState_StartY(), x2: l.getState_EndX(), y2: l.getState_EndY(), r: (l.getState_LineWidth() || 10) / 2 + CLEAR });
  }
  for (const v of vias) {
    if ((v.getState_Net ? v.getState_Net() : '') === NET) continue;
    circles.push({ x: v.getState_X(), y: v.getState_Y(), r: (v.getState_Diameter() || 24) / 2 + CLEAR });
  }
  return { boxes, segs, circles };
}
function onNetCopper(cx, cy, layer, NET) {
  for (const p of pads) {
    if ((p.getState_Net ? p.getState_Net() : '') !== NET) continue;
    const hole = p.getState_Hole ? p.getState_Hole() : null;
    if (p.getState_Layer() !== layer && !hole) continue;
    const b = padBox(p), half = Math.max(b.w, b.h) / 2;
    if (Math.abs(cx - p.getState_X()) <= half && Math.abs(cy - p.getState_Y()) <= half) return true;
  }
  for (const l of lines) {
    if ((l.getState_Net ? l.getState_Net() : '') !== NET || l.getState_Layer() !== layer) continue;
    if (segDist(cx, cy, l.getState_StartX(), l.getState_StartY(), l.getState_EndX(), l.getState_EndY()) <= (l.getState_LineWidth() || 10) / 2) return true;
  }
  for (const v of vias) {
    if ((v.getState_Net ? v.getState_Net() : '') !== NET) continue;
    if (Math.hypot(cx - v.getState_X(), cy - v.getState_Y()) <= (v.getState_Diameter() || 24) / 2) return true;
  }
  return false;
}
// RDP
function rdp(pts, eps) {
  if (pts.length < 4) return pts;
  let dmax = 0, idx = 0;
  const [ax, ay] = pts[0], [bx, by] = pts[pts.length - 1];
  const dx = bx - ax, dy = by - ay, L = Math.hypot(dx, dy) || 1;
  for (let i = 1; i < pts.length - 1; i++) {
    const d = Math.abs((pts[i][0] - ax) * dy - (pts[i][1] - ay) * dx) / L;
    if (d > dmax) { dmax = d; idx = i; }
  }
  if (dmax <= eps) return [pts[0], pts[pts.length - 1]];
  const l = rdp(pts.slice(0, idx + 1), eps), r = rdp(pts.slice(idx), eps);
  return l.slice(0, -1).concat(r);
}
// 取所有连通块的外轮廓（孔洞先开通道）
function traceLoops(keep) {
  const loops = [];
  const verts = new Map();
  const key = (x, y) => x + ',' + y;
  const edges = new Map(); // start -> array of ends
  const add = (x1, y1, x2, y2) => {
    const k = key(x1, y1);
    if (!edges.has(k)) edges.set(k, []);
    edges.get(k).push([x2, y2]);
  };
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
    if (!keep[i][j]) continue;
    const X0 = x0 + i * GRID, X1 = X0 + GRID, Y0 = y0 + j * GRID, Y1 = Y0 + GRID;
    if (!keep[i][j - 1] || j === 0) add(X0, Y0, X1, Y0);       // bottom edge (y0 side) left→right
    if (!keep[i][j + 1] || j === ny - 1) add(X1, Y1, X0, Y1); // top edge right→left
    if (!keep[i - 1] || !keep[i - 1][j] || i === 0) add(X0, Y1, X0, Y0); // left edge top→bottom
    if (!keep[i + 1] || !keep[i + 1][j] || i === nx - 1) add(X1, Y0, X1, Y1); // right edge bottom→top
  }
  const used = new Set();
  for (const [k, ends] of edges) {
    for (let e = 0; e < ends.length; e++) {
      const ek = k + '|' + ends[e][0] + ',' + ends[e][1] + '|' + e;
      if (used.has(ek)) continue;
      const loop = [];
      let cx = +k.split(',')[0], cy = +k.split(',')[1];
      let guard = 0;
      while (guard++ < 1e6) {
        loop.push([cx, cy]);
        const kk = key(cx, cy);
        const list = edges.get(kk) || [];
        let next = null, ni = -1;
        for (let t = 0; t < list.length; t++) {
          const cand = list[t];
          const ck = kk + '|' + cand[0] + ',' + cand[1] + '|' + t;
          if (used.has(ck)) continue;
          next = cand; ni = t; break;
        }
        if (!next) break;
        used.add(kk + '|' + next[0] + ',' + next[1] + '|' + ni);
        cx = next[0]; cy = next[1];
        if (cx === loop[0][0] && cy === loop[0][1]) break;
      }
      if (loop.length > 3) {
        let area = 0;
        for (let q = 0; q < loop.length; q++) {
          const [x1, y1] = loop[q], [x2, y2] = loop[(q + 1) % loop.length];
          area += x1 * y2 - x2 * y1;
        }
        loops.push({ pts: loop, area: area / 2 });
      }
    }
  }
  return loops;
}

let holesTotal = 0;
const report = { grid: GRID, nx, ny, inset: INSET, layers: {}, polys: 0, holes: 0 };
const created = [];
// 先清掉同网络的旧 FILL（栅格铺铜），否则新多边形被旧块盖住、DRC 也会重复计
if (!DRY && A.cleanExisting !== false) {
  try {
    const targetNets = new Set(targets.map(t => t.net));
    const targetLayers = new Set(targets.map(t => t.layer));
    const old = await eda.pcb_PrimitiveFill.getAll();
    let removed = 0;
    const killIds = [];
    for (const f of old) {
      const n = f.getState_Net ? f.getState_Net() : '';
      const l = f.getState_Layer ? f.getState_Layer() : null;
      if (targetNets.has(n) && (targetLayers.has(l) || l === undefined || l === null)) {
        killIds.push(f.getState_PrimitiveId());
      }
    }
    if (killIds.length) { await eda.pcb_PrimitiveFill.delete(killIds); removed = killIds.length; }
    report.removedFills = removed;
  } catch (e) { report.cleanError = String(e); }
}


for (const { layer, net } of targets) {
  const obs = buildObstacles(net, layer);
  const blocked = (cx, cy) => {
    for (const o of obs.boxes) if (cx >= o.x1 && cx <= o.x2 && cy >= o.y1 && cy <= o.y2) return true;
    for (const s of obs.segs) if (segDist(cx, cy, s.x1, s.y1, s.x2, s.y2) <= s.r) return true;
    for (const c of obs.circles) if (Math.hypot(cx - c.x, cy - c.y) <= c.r) return true;
    return false;
  };
  const TH = A.thermal !== false, TH_RING = A.thermalRing != null ? A.thermalRing : 10, TH_SPOKE = A.thermalSpoke != null ? A.thermalSpoke : 8;
  const thPads = TH ? pads.filter(p => (p.getState_Net ? p.getState_Net() : '') === net && (p.getState_Hole ? p.getState_Hole() : null) && p.getState_Layer() === layer)
    .map(p => { const b = padBox(p); return { x: p.getState_X(), y: p.getState_Y(), half: Math.max(b.w, b.h) / 2 }; }) : [];
  const inGap = (cx, cy) => {
    for (const t of thPads) {
      const dx = Math.abs(cx - t.x), dy = Math.abs(cy - t.y), d = Math.max(dx, dy);
      if (d > t.half && d <= t.half + TH_RING && dx > TH_SPOKE && dy > TH_SPOKE) return true;
    }
    return false;
  };
  const free = [], gnd = [];
  for (let i = 0; i < nx; i++) {
    const rf = [], rg = [];
    for (let j = 0; j < ny; j++) {
      const cx = x0 + (i + 0.5) * GRID, cy = y0 + (j + 0.5) * GRID;
      rf.push(!blocked(cx, cy) && !inGap(cx, cy));
      rg.push(onNetCopper(cx, cy, layer, net));
    }
    free.push(rf); gnd.push(rg);
  }
  const seen = free.map(r => r.map(() => false)), keep = free.map(r => r.map(() => false));
  const dirs = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]];
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
    if (!free[i][j] || seen[i][j]) continue;
    const comp = [], queue = [[i, j]]; seen[i][j] = true; let touch = false;
    while (queue.length) {
      const [a, b] = queue.pop(); comp.push([a, b]);
      for (const [da, db] of dirs) {
        const na = a + da, nb = b + db;
        if (na < 0 || nb < 0 || na >= nx || nb >= ny) continue;
        if (gnd[na][nb]) touch = true;
        if (free[na][nb] && !seen[na][nb]) { seen[na][nb] = true; queue.push([na, nb]); }
      }
    }
    if (touch) for (const [a, b] of comp) keep[a][b] = true;
  }

  // 开孔：外轮廓取 |area| 最大者，其余若落在其内部即为孔洞 → 向上开 1 格通道连到外部
  const pointInPoly = (px, py, pts) => {
    let inside = false;
    for (let a = 0, b = pts.length - 1; a < pts.length; b = a++) {
      const [ax, ay] = pts[a], [bx, by] = pts[b];
      if (((ay > py) !== (by > py)) && (px < (bx - ax) * (py - ay) / ((by - ay) || 1e-9) + ax)) inside = !inside;
    }
    return inside;
  };
  let holesOpened = 0;
  for (let pass = 0; pass < 40; pass++) {
    const loops = traceLoops(keep);
    if (!loops.length) break;
    loops.sort((a, b) => Math.abs(b.area) - Math.abs(a.area));
    const outer = loops[0];
    const hole = loops.slice(1).find(l => Math.abs(l.area) < Math.abs(outer.area) * 0.9 && pointInPoly(l.pts[0][0], l.pts[0][1], outer.pts));
    if (!hole) break;
    let sx = 0, sy = 0;
    for (const q of hole.pts) { sx += q[0]; sy += q[1]; }
    sx /= hole.pts.length; sy /= hole.pts.length;
    const ci = Math.max(0, Math.min(nx - 1, Math.floor((sx - x0) / GRID)));
    const cj = Math.max(0, Math.min(ny - 1, Math.floor((sy - y0) / GRID)));
    let done = false;
    for (const di of [0, 2, -2, 4, -4]) {
      const i2 = ci + di;
      if (i2 < 0 || i2 >= nx) continue;
      for (const dir of [1, -1]) {
        let j = cj, guard = 0;
        while (j >= 0 && j < ny && !keep[i2][j] && guard++ < ny) j += dir;   // 跳过孔内空格
        if (j < 0 || j >= ny) continue;
        let cleared = 0;
        while (j >= 0 && j < ny && keep[i2][j] && cleared < ny) { keep[i2][j] = false; j += dir; cleared++; }
        if (cleared > 0) { done = true; break; }
      }
      if (done) break;
    }
    if (!done) break;
    holesOpened++;
  }
  const loops = traceLoops(keep).filter(l => l.area > 0);
  report.layers[`${layer}:${net}`] = { kept: keep.flat().filter(Boolean).length, loops: loops.length, holesOpened };
  if (DRY) continue;
  for (const lp of loops) {
    let pts = lp.pts.map(([x, y]) => [x, y]);
    // 闭合点去掉，RDP 用开放折线
    if (pts.length > 4) pts = rdp(pts.concat([]), SIMP);
    if (pts.length < 4) continue;
    const src = [];
    for (const [x, y] of pts) { src.push(x, y); src.push('L'); }
    src.pop(); src.push(pts[0][0], pts[0][1]);
    const poly = eda.pcb_MathPolygon.createPolygon(src);
    if (!poly) { report.polysFailed = (report.polysFailed || 0) + 1; continue; }
    const f = await eda.pcb_PrimitiveFill.create(layer, poly, net, 0, 10, false);
    if (f) { report.polys++; created.push(f.getState_PrimitiveId()); }
  }
}

if (!DRY && created.length) { try { await eda.pcb_Document.save(); } catch (e) { report.saveError = String(e); } }
report.holesOpened = holesTotal;
return report;
