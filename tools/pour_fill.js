// 在客户端里用填充矩形拼出铺铜（API 无「重建覆铜」，用它替代）
// 运行：node <skill>/scripts/eda.js run --dir <project> --file tools/pour_fill.js --pcb
//
// 参数（可由外部注入 const __ARGS = {...} 覆盖）：
//   { w:2150, h:1250, inset:25, grid:10, clear:15, layers:[1,2], net:'GND',
//     planes:[{layer:15,net:'GND'},...], dryRun:false }
//   给了 planes 就按平面逐层铺（内层电源平面），否则按 layers 全铺 net。

const A = (typeof args !== 'undefined' && args) ? args
  : (typeof __ARGS !== 'undefined' ? __ARGS : {});
const BW = A.w || 2150, BH = A.h || 1250;
const INSET = A.inset != null ? A.inset : 25;
const GRID = A.grid || 10;
const CLEAR = A.clear != null ? A.clear : 15;
// padExtraNetRaw 形如 "V33:12,3V3:12"（避免在生成的 JS 里塞嵌套引号）
const NET_EXTRA = {};
if (A.padExtraNetRaw) String(A.padExtraNetRaw).split(",").forEach(s => {
  const i = s.indexOf(":");
  if (i > 0) { const k = s.slice(0, i).trim(); const v = parseFloat(s.slice(i + 1)); if (k && !isNaN(v)) NET_EXTRA[k] = v; }
}); // 15 − 半格对角 7.07 ≈ 8 mil 净空，稳过 6 mil 规则
const DRY = !!A.dryRun;
const FILL_KO = A.keepout || (A.stitch && A.stitch.keepout) || [];
try { // diag

const targets = A.planes
  ? A.planes.map(p => ({ layer: p.layer, net: p.net || 'GND' }))
  : (A.layers || [1, 2]).map(l => ({ layer: l, net: A.net || 'GND' }));

const nx = Math.floor((BW - 2 * INSET) / GRID);
const ny = Math.floor((BH - 2 * INSET) / GRID);
const x0 = INSET, y0 = INSET;

function segDist(px, py, x1, y1, x2, y2) {
  const dx = x2 - x1, dy = y2 - y1;
  const L2 = dx * dx + dy * dy;
  let t = L2 > 0 ? ((px - x1) * dx + (py - y1) * dy) / L2 : 0;
  t = Math.max(0, Math.min(1, t));
  return Math.hypot(px - (x1 + t * dx), py - (y1 + t * dy));
}

const pads = ((await eda.pcb_PrimitivePad.getAll()) || []);
const lines = ((await eda.pcb_PrimitiveLine.getAll()) || []);
const vias = ((await eda.pcb_PrimitiveVia.getAll()) || []);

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
  if (!w || !h) { w = 80; h = 80; } // 异形焊盘兜底，宁可多留
  // 旋转焊盘：padBox 只拿到本体的 w×h，轴对齐包围盒要按旋转角放大，
  // 否则斜放（45°/90°）焊盘的角会伸到障碍框外，铺铜压上去（Q/R/T 的 Fill→SMD Pad 就是这条）。
  const rot = (() => { try { return Number(p.getState_Rotation()) || 0; } catch (e) { return 0; } })();
  if (rot) {
    const th = (rot * Math.PI) / 180;
    const c = Math.abs(Math.cos(th)), s = Math.abs(Math.sin(th));
    const W = w * c + h * s, H = w * s + h * c;
    return { w: W, h: H };
  }
  return { w, h };
}

function buildObstacles(NET, layer) {
  const boxes = [], segs = [], circles = [];
  for (const p of pads) {
    if ((p.getState_Net ? p.getState_Net() : '') === NET) continue;
    const hole = p.getState_Hole ? p.getState_Hole() : null;
    const lay = p.getState_Layer();
    if (!hole && lay !== layer) continue;
    const { w, h } = padBox(p);
    // 槽孔（SLOT）焊盘的铜体往往比 getState_Pad 给出的尺寸大：getState_Hole() 返回
    // ["SLOT", w, h]，把它并进包围盒，否则铺铜会压进槽（客户端报 Fill Region to Slot Region）。
    const hs = hole && Array.isArray(hole) ? Math.max(hole[1] || 0, hole[2] || 0) : 0;
    // padExtra：只给焊盘多加的净空（客户端 Fill→SMD Pad 违例时逐板加）
    // padExtraNet：按网络再加（例如 V33/3V3/SW 这类贴大铜皮的焊盘）
    let extra = A.padExtra || 0;
    const pn = p.getState_Net ? p.getState_Net() : null;
    if (pn && NET_EXTRA[pn] != null) extra = Math.max(extra, NET_EXTRA[pn]);
    const half = Math.max(w, h, hs) / 2 + CLEAR + extra;
    const x = p.getState_X(), y = p.getState_Y();
    boxes.push({ x1: x - half, x2: x + half, y1: y - half, y2: y + half });
  }
  for (const l of lines) {
    if ((l.getState_Net ? l.getState_Net() : '') === NET) continue;
    if (l.getState_Layer() !== layer) continue;
    segs.push({ x1: l.getState_StartX(), y1: l.getState_StartY(),
                x2: l.getState_EndX(), y2: l.getState_EndY(),
                r: (l.getState_LineWidth() || 10) / 2 + CLEAR });
  }
  for (const v of vias) {
    if ((v.getState_Net ? v.getState_Net() : '') === NET) continue;
    circles.push({ x: v.getState_X(), y: v.getState_Y(),
                   r: (v.getState_Diameter() || 24) / 2 + CLEAR });
  }
  // 泪滴等「后加的异网铜」：由 teardrops.js 以 bbox 形式传进来（A.tearBoxes），
  // 铺铜必须为它们让出净空，否则客户端会报 Fill Region to Fill Region。
  for (const b of (A.tearBoxes || [])) {
    if (!Array.isArray(b) || b.length < 5) continue;
    if (Number(b[4]) !== layer) continue;
    boxes.push({ x1: b[0] - CLEAR, y1: b[1] - CLEAR, x2: b[2] + CLEAR, y2: b[3] + CLEAR });
  }
  return { boxes, segs, circles, tearCount: (A.tearBoxes || []).length };
}

function onNetCopper(cx, cy, layer, NET) {
  for (const p of pads) {
    if ((p.getState_Net ? p.getState_Net() : '') !== NET) continue;
    const hole = p.getState_Hole ? p.getState_Hole() : null;
    if (p.getState_Layer() !== layer && !hole) continue;
    const { w, h } = padBox(p);
    const half = Math.max(w, h) / 2;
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

const report = { grid: GRID, nx, ny, layers: {}, createdFills: 0, tearBoxesIn: (A.tearBoxes || []).length };
const keeps = {};
const created = [];

for (const { layer, net } of targets) {
  const obs = buildObstacles(net, layer);
  const blocked = (cx, cy) => {
    // 顶层铺铜禁区（连接器封装内部的 slot 区无法从 API 取几何，用矩形整体回避，见 PROGRESS §3.53）
    for (const r of FILL_KO) if (cx >= r[0] && cx <= r[2] && cy >= r[1] && cy <= r[3]) return true;
    for (const o of obs.boxes) if (cx >= o.x1 && cx <= o.x2 && cy >= o.y1 && cy <= o.y2) return true;
    for (const s of obs.segs) if (segDist(cx, cy, s.x1, s.y1, s.x2, s.y2) <= s.r) return true;
    for (const c of obs.circles) if (Math.hypot(cx - c.x, cy - c.y) <= c.r) return true;
    return false;
  };

  // 热焊盘：同网通孔焊盘周围留环，只开 4 条辐条（更像人工铺铜）
  const TH = A.thermal !== false;
  const TH_RING = A.thermalRing != null ? A.thermalRing : 10;   // 焊盘外留环宽
  const TH_SPOKE = A.thermalSpoke != null ? A.thermalSpoke : 8;  // 辐条半宽
  // 通孔焊盘在客户端里 layer=12（不是 1/2），所以不能按 layer 过滤，否则热焊盘永远不生效。
  const thPads = TH ? pads.filter(p => {
    if ((p.getState_Net ? p.getState_Net() : '') !== net) return false;
    const hole = p.getState_Hole ? p.getState_Hole() : null;
    return !!hole;
  }).map(p => { const b = padBox(p); return { x: p.getState_X(), y: p.getState_Y(), half: Math.max(b.w, b.h) / 2 }; }) : [];
  const inThermalGap = (cx, cy) => {
    for (const t of thPads) {
      const dx = Math.abs(cx - t.x), dy = Math.abs(cy - t.y);
      const d = Math.max(dx, dy);
      if (d > t.half && d <= t.half + TH_RING) {
        if (dx > TH_SPOKE && dy > TH_SPOKE) return true;  // 环内但不在十字辐条上 → 不通
      }
    }
    return false;
  };

  const free = [], gnd = [];
  for (let i = 0; i < nx; i++) {
    const rowF = [], rowG = [];
    for (let j = 0; j < ny; j++) {
      const cx = x0 + (i + 0.5) * GRID, cy = y0 + (j + 0.5) * GRID;
      rowF.push(!blocked(cx, cy) && !inThermalGap(cx, cy));
      rowG.push(onNetCopper(cx, cy, layer, net));
    }
    free.push(rowF); gnd.push(rowG);
  }

  // 只保留与目标网络铜相连的连通块，避免悬空孤岛（否则客户端报 Connection Error）
  const seen = free.map(r => r.map(() => false));
  const keep = free.map(r => r.map(() => false));
  const dirs = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]];
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
    if (!free[i][j] || seen[i][j]) continue;
    const comp = [], queue = [[i, j]]; seen[i][j] = true; let touch = false;
    while (queue.length) {
      const [a, b] = queue.pop(); comp.push([a, b]);
      for (let d = 0; d < 8; d++) {
        const na = a + dirs[d][0], nb = b + dirs[d][1];
        if (na < 0 || nb < 0 || na >= nx || nb >= ny) continue;
        if (gnd[na][nb]) touch = true;
        if (free[na][nb] && !seen[na][nb]) { seen[na][nb] = true; queue.push([na, nb]); }
      }
    }
    if (touch) for (const [a, b] of comp) keep[a][b] = true;
  }
  // 无同网铜的层按「整层平面」处理：该层还没有任何 GND 焊盘/走线（如无元件的底层）时，
  // 连通性剪枝会误删整层孤岛，导致「底层几乎没铜」。此时保留所有自由单元，让缝合孔后续连通。
  const layerHasNetCopper = gnd.some(row => row.some(Boolean));
  const planeFallback = (A.planeFallback !== false) && !layerHasNetCopper;
  if (planeFallback) report.layers[`${layer}:${net}`] = report.layers[`${layer}:${net}`] || {};
  if (planeFallback) for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) if (free[i][j]) keep[i][j] = true;
  if (A.keepIslands) { for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) if (free[i][j]) keep[i][j] = true; }

  // 贪心矩形合并
  const used = keep.map(r => r.map(() => false));
  const rects = [];
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    if (!keep[i][j] || used[i][j]) continue;
    let w = 1;
    while (i + w < nx && keep[i + w][j] && !used[i + w][j]) w++;
    let h = 1;
    outer: while (j + h < ny) {
      for (let k = 0; k < w; k++) if (!keep[i + k][j + h] || used[i + k][j + h]) break outer;
      h++;
    }
    for (let a = 0; a < w; a++) for (let b = 0; b < h; b++) used[i + a][j + b] = true;
    rects.push({ x: x0 + i * GRID, y: y0 + j * GRID, w: w * GRID, h: h * GRID });
  }

  // 二次合并：把上下相邻、x 范围完全一致的两个矩形并成一个，减少碎片
  let mergedPass = true;
  while (mergedPass) {
    mergedPass = false;
    for (let a = 0; a < rects.length && !mergedPass; a++) {
      for (let b = a + 1; b < rects.length; b++) {
        const A1 = rects[a], B1 = rects[b];
        if (A1.x !== B1.x || A1.w !== B1.w) continue;
        if (A1.y + A1.h === B1.y) { A1.h += B1.h; rects.splice(b, 1); mergedPass = true; break; }
        if (B1.y + B1.h === A1.y) { B1.h += A1.h; rects.splice(a, 1); mergedPass = true; break; }
      }
    }
  }

  // —— 连通性裁剪（几何真值兜底）——
  // 栅格剪枝只保证「与含铜格子相邻」，客户端仍可能报孤立 Fill：这里按矩形做并查集，
  // 每个连通块再和同网铜（焊盘/走线/过孔）做 bbox 相交测试，不相交的整块删掉。
  {
    const netBoxes = [];
    for (const p of pads) {
      if ((p.getState_Net ? p.getState_Net() : '') !== net) continue;
      const hole = p.getState_Hole ? p.getState_Hole() : null;
      if (p.getState_Layer() !== layer && !hole) continue;
      const { w, h } = padBox(p);
      const x = p.getState_X(), y = p.getState_Y();
      netBoxes.push({ x1: x - w / 2, x2: x + w / 2, y1: y - h / 2, y2: y + h / 2 });
    }
    for (const l of lines) {
      if ((l.getState_Net ? l.getState_Net() : '') !== net || l.getState_Layer() !== layer) continue;
      const r = (l.getState_LineWidth() || 10) / 2;
      const sx = l.getState_StartX(), sy = l.getState_StartY(), ex = l.getState_EndX(), ey = l.getState_EndY();
      netBoxes.push({ line: { x1: sx, y1: sy, x2: ex, y2: ey, r },
                      x1: Math.min(sx, ex) - r, x2: Math.max(sx, ex) + r, y1: Math.min(sy, ey) - r, y2: Math.max(sy, ey) + r });
    }
    for (const v of vias) {
      if ((v.getState_Net ? v.getState_Net() : '') !== net) continue;
      const r = (v.getState_Diameter() || 24) / 2;
      netBoxes.push({ circle: { x: v.getState_X(), y: v.getState_Y(), r },
                      x1: v.getState_X() - r, x2: v.getState_X() + r, y1: v.getState_Y() - r, y2: v.getState_Y() + r });
    }
    // cell → rect 反查
    const owner = keep.map(r => r.map(() => -1));
    rects.forEach((r, idx) => {
      const i0 = Math.round((r.x - x0) / GRID), j0 = Math.round((r.y - y0) / GRID);
      const i1 = Math.round((r.x + r.w - x0) / GRID) - 1, j1 = Math.round((r.y + r.h - y0) / GRID) - 1;
      for (let i = Math.max(0, i0); i <= Math.min(nx - 1, i1); i++)
        for (let j = Math.max(0, j0); j <= Math.min(ny - 1, j1); j++) owner[i][j] = idx;
    });
    // 矩形并查集（4 邻域接触即连通）
    const uf = rects.map((_, i) => i);
    const find = a => { while (uf[a] !== a) { uf[a] = uf[uf[a]]; a = uf[a]; } return a; };
    const uni = (a, b) => { a = find(a); b = find(b); if (a !== b) uf[b] = a; };
    for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
      const o = owner[i][j]; if (o < 0) continue;
      if (i + 1 < nx && owner[i + 1][j] >= 0) uni(o, owner[i + 1][j]);
      if (j + 1 < ny && owner[i][j + 1] >= 0) uni(o, owner[i][j + 1]);
    }
    // 每个连通块的 bbox
    const groups = new Map();
    rects.forEach((r, idx) => {
      const k = find(idx);
      const g = groups.get(k) || { x1: 1e9, y1: 1e9, x2: -1e9, y2: -1e9, ids: [] };
      g.x1 = Math.min(g.x1, r.x); g.y1 = Math.min(g.y1, r.y);
      g.x2 = Math.max(g.x2, r.x + r.w); g.y2 = Math.max(g.y2, r.y + r.h);
      g.ids.push(idx); groups.set(k, g);
    });
    const drop = new Set();
    for (const g of groups.values()) {
      let hit = false;
      for (const b of netBoxes) {
        if (b.x2 > g.x1 + 0.01 && b.x1 < g.x2 - 0.01 && b.y2 > g.y1 + 0.01 && b.y1 < g.y2 - 0.01) { hit = true; break; }
      }
      if (!hit) for (const id of g.ids) drop.add(id);
    }
    if (drop.size) {
      for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
        const o = owner[i][j];
        if (o >= 0 && drop.has(o)) keep[i][j] = false;
      }
      const kept = rects.filter((_, idx) => !drop.has(idx));
      report.prunedRects = (report.prunedRects || 0) + drop.size;
      rects.length = 0;
      for (const r of kept) rects.push(r);
    }
    report.groups = (report.groups || 0) + groups.size;
    report.prunedGroups = (report.prunedGroups || 0) + drop.size;
  }

  keeps[layer] = keep;
  report.layers[`${layer}:${net}`] = {
    planeFallback,
    freeCells: keep.flat().filter(Boolean).length,
    totalCells: nx * ny,
    rects: rects.length,
  };
  if (DRY) continue;
  for (const r of rects) {
    // 外扩 1 mil：相邻矩形互相搭接，避免孤岛（同网铜重叠合规）
    const poly = eda.pcb_MathPolygon.createPolygon(['R', r.x - 1, r.y + r.h + 1, r.w + 2, r.h + 2, 0, 0]);
    const f = await eda.pcb_PrimitiveFill.create(layer, poly, net, 0, 10, false);
    if (f) created.push(f.getState_PrimitiveId());
  }
}
// 缝合前用「中立网络」重算各层自由格：任何网络（含同名网络）的铜都算障碍
{
  const LS = Array.from(new Set([1, 2, ...targets.map(t => t.layer)])).sort((a, b) => a - b);
  // 缝合孔本体半径也要计入净空，否则「孔中心离焊盘 1.4 mil」这类违例仍会出现
  const VIA_R = ((A.stitch && A.stitch.diameter) || 26) / 2;
  for (const L of LS) {
    const obs2 = buildObstacles('__VIA__', L);
    obs2.boxes = obs2.boxes.map(o => ({ ...o, x1: o.x1 - VIA_R, y1: o.y1 - VIA_R, x2: o.x2 + VIA_R, y2: o.y2 + VIA_R }));
    obs2.segs = obs2.segs.map(g => ({ ...g, r: g.r + VIA_R }));
    obs2.circles = obs2.circles.map(c => ({ ...c, r: c.r + VIA_R }));
    const keep = [];
    for (let i = 0; i < nx; i++) {
      const row = [];
      for (let j = 0; j < ny; j++) {
        const cx = x0 + (i + 0.5) * GRID, cy = y0 + (j + 0.5) * GRID;
        let b = false;
        for (const o of obs2.boxes) if (!b && cx >= o.x1 && cx <= o.x2 && cy >= o.y1 && cy <= o.y2) b = true;
        if (!b) for (const sg of obs2.segs) if (segDist(cx, cy, sg.x1, sg.y1, sg.x2, sg.y2) <= sg.r) { b = true; break; }
        if (!b) for (const c of obs2.circles) if (Math.hypot(cx - c.x, cy - c.y) <= c.r) { b = true; break; }
        row.push(!b);
      }
      keep.push(row);
    }
    keeps[L] = keep;
  }
}

// 缝合过孔：两层都必须安全（通孔影响 1/2 层）
// 缝合孔要避开「所有」孔（含同网通孔与已存在的缝合孔），否则客户端报 Hole to Hole：
// 同网孔不进 buildObstacles，只能在这里单独挡。
const allHoles = [];
for (const p of pads) {
  const hs = p.getState_Hole ? p.getState_Hole() : null;
  if (hs) {
    const d = Array.isArray(hs) ? Math.max(hs[1] || 0, hs[2] || 0) : 0;
    if (d) allHoles.push({ x: p.getState_X(), y: p.getState_Y(), r: d / 2 });
  }
}
for (const v of vias) {
  // 注意：没有 getState_HoleDiameter()，孔径要用 getState_ViaDrill()
  const d = (v.getState_ViaDrill ? v.getState_ViaDrill() : 0) || 0;
  if (d) allHoles.push({ x: v.getState_X(), y: v.getState_Y(), r: d / 2 });
}

if (A.stitch && !DRY && keeps[1] && keeps[2]) {
  const SP = A.stitch.spacing || 260;
  const DR = A.stitch.drill || 12;
  const DIA = A.stitch.diameter || 26;
  const step = Math.max(1, Math.round(SP / GRID));
  // 丝印禁布区：A.stitch.keepout = [[x0,y0,x1,y1], ...]（单位 mil），落在其中的候选孔位跳过，
  // 避免缝合孔压在 "555 BLINKER" / "J1 USB-C 5V" 这类丝印文字上。
  const KO = (A.stitch && A.stitch.keepout) || [];
  const inKeep = (x, y) => KO.some(r => x >= r[0] && x <= r[2] && y >= r[1] && y <= r[3]);
  const net = (targets[0] && targets[0].net) || 'GND';
  for (let j = 3; j < ny - 3; j += step) {
    for (let i = 3; i < nx - 3; i += step) {
      let safe = true;
      const LS = Object.keys(keeps).map(Number);
      // 窗口 = (2*margin+1)² 格；默认 margin=2（5×5，21 mil）。
      // 大了会少打边缘缝合孔，可能把 GND 拆成两组（K/L/M 实测 D004），所以按板配置。
      const MG = A.stitch.margin != null ? A.stitch.margin : 2;
      for (let a = -MG; a <= MG && safe; a++)
        for (let b = -MG; b <= MG && safe; b++) {
          const ii = i + a, jj = j + b;
          if (ii < 0 || jj < 0 || ii >= nx || jj >= ny) { safe = false; break; }
          for (const L of LS) if (!keeps[L] || !keeps[L][ii] || !keeps[L][ii][jj]) { safe = false; break; }
        }
      if (!safe) continue;
      const cx = x0 + (i + 0.5) * GRID, cy = y0 + (j + 0.5) * GRID;
      // 内层/外层所有非本网铜皮都要避让：内层长线跨过缝合孔会变成 0 mil 违例
      let blocked = false;
      for (const L of [1, 2, 15, 16, 17, 18]) {
        const obs = buildObstacles(net, L);
        // 只加孔半径时，孔中心可以贴到焊盘边上（Q 板 U2.4 实测 0.0 mil）——
        // 必须再让出 CLEAR，否则 DRC 报 D001
        const rad = DIA / 2 + CLEAR;
        for (const b of obs.boxes) if (cx > b.x1 - rad && cx < b.x2 + rad && cy > b.y1 - rad && cy < b.y2 + rad) { blocked = true; break; }
        if (!blocked) for (const sg of obs.segs) if (segDist(cx, cy, sg.x1, sg.y1, sg.x2, sg.y2) < sg.r + rad) { blocked = true; break; }
        if (!blocked) for (const c of obs.circles) if (Math.hypot(cx - c.x, cy - c.y) < c.r + rad) { blocked = true; break; }
        if (blocked) break;
      }
      if (!blocked) {
        // 客户端 Hole→Hole 要求 r_hole + r_via + 6；只让 3 会留下 0–3 mil 违例
        const vr = DIA / 2 + (A.stitch.holeGap != null ? A.stitch.holeGap : 6);
        for (const hh of allHoles) {
          if (Math.hypot(cx - hh.x, cy - hh.y) < hh.r + vr) { blocked = true; report.holeVias = (report.holeVias || 0) + 1; break; }
        }
      }
      if (!blocked && inKeep(cx, cy)) { blocked = true; report.keepoutVias = (report.keepoutVias || 0) + 1; }
      if (blocked) { report.skippedVias = (report.skippedVias || 0) + 1; continue; }
      try {
        const v = await eda.pcb_PrimitiveVia.create(net, cx, cy, DR, DIA);
        if (v) report.vias = (report.vias || 0) + 1;
      } catch (e) {}
    }
  }
}
if (!DRY) await eda.pcb_Document.save();
report.createdFills = created.length;
return report;
} catch (e) { return { ok:false, error:{ code:"POUR_EX", message:(e && e.stack) ? e.stack : String(e) } }; }
