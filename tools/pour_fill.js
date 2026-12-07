// 在客户端里用矩形填充拼出 GND 铺铜（API 无「重建覆铜」，用它替代）
// 运行：node <skill>/scripts/eda.js run --dir <project> --file tools/pour_fill.js --pcb
// 参数（可通过 --args JSON 覆盖）：{ w:2150, h:1250, inset:25, grid:10, clear:12, layers:[1,2], net:'GND', dryRun:false }

const A = (typeof args !== 'undefined' && args) ? args : {};
const BW = A.w || 2150, BH = A.h || 1250;
const INSET = A.inset != null ? A.inset : 25;
const GRID = A.grid || 10;
const CLEAR = A.clear != null ? A.clear : 15;  // 15 - 半格对角 7.07 ≈ 8 mil 净空，稳过 6 mil 规则
const LAYERS = A.layers || [1, 2];
const NET = A.net || 'GND';
const DRY = !!A.dryRun;

const nx = Math.floor((BW - 2 * INSET) / GRID);
const ny = Math.floor((BH - 2 * INSET) / GRID);
const x0 = INSET, y0 = INSET; // 左下角（栅格原点）

function segDist(px, py, x1, y1, x2, y2) {
  const dx = x2 - x1, dy = y2 - y1;
  const L2 = dx * dx + dy * dy;
  let t = L2 > 0 ? ((px - x1) * dx + (py - y1) * dy) / L2 : 0;
  t = Math.max(0, Math.min(1, t));
  const qx = x1 + t * dx, qy = y1 + t * dy;
  return Math.hypot(px - qx, py - qy);
}

const pads = await eda.pcb_PrimitivePad.getAll();
const lines = await eda.pcb_PrimitiveLine.getAll();
const vias = await eda.pcb_PrimitiveVia.getAll();

const obstacles = []; // {x1,x2,y1,y2} 轴对齐
const segs = [];      // {x1,y1,x2,y2,r}
const circles = [];   // {x,y,r}

for (const p of pads) {
  const net = p.getState_Net ? p.getState_Net() : '';
  if (net === NET) continue;
  const layer = p.getState_Layer();
  const hole = p.getState_Hole ? p.getState_Hole() : null;
  const through = !!hole;
  const shapes = [];
  try { shapes.push(JSON.parse(p.getState_Pad())); } catch (e) {}
  let w = 0, h = 0;
  for (const s of shapes) {
    if (!Array.isArray(s)) continue;
    const kind = String(s[0] || '').toUpperCase();
    if (kind === 'RECT' || kind === 'CIRCLE' || kind === 'ELLIPSE' || kind === 'OVAL') {
      w = Math.max(w, Number(s[1]) || 0); h = Math.max(h, Number(s[2]) || 0);
    } else {
      // 多边形等复杂焊盘：扫描所有数值点求外接框
      const nums = s.slice(1).filter(v => typeof v === 'number');
      for (let k = 0; k + 1 < nums.length; k += 2) { w = Math.max(w, Math.abs(nums[k]) * 2); h = Math.max(h, Math.abs(nums[k + 1]) * 2); }
    }
  }
  if (!w || !h) { w = 80; h = 80; }   // 兜底按大焊盘处理，宁可多留空隙
  const half = Math.max(w, h) / 2 + CLEAR;
  const x = p.getState_X(), y = p.getState_Y();
  obstacles.push({ x1: x - half, x2: x + half, y1: y - half, y2: y + half, layer: through ? 0 : layer });
}
for (const l of lines) {
  const net = l.getState_Net ? l.getState_Net() : '';
  if (net === NET) continue;
  segs.push({ x1: l.getState_StartX(), y1: l.getState_StartY(), x2: l.getState_EndX(), y2: l.getState_EndY(),
              r: (l.getState_LineWidth() || 10) / 2 + CLEAR, layer: l.getState_Layer() });
}
for (const v of vias) {
  const net = v.getState_Net ? v.getState_Net() : '';
  if (net === NET) continue;
  circles.push({ x: v.getState_X(), y: v.getState_Y(), r: (v.getState_Diameter() || 24) / 2 + CLEAR, layer: 0 });
}

function onGndCopper(cx, cy, layer) {
  for (const p of pads) {
    const net = p.getState_Net ? p.getState_Net() : '';
    if (net !== NET) continue;
    const ly = p.getState_Layer();
    if (ly !== layer && !(p.getState_Hole && p.getState_Hole())) continue;
    const padArr = (() => { try { return JSON.parse(p.getState_Pad()); } catch (e) { return null; } })();
    let w = 30, h = 30;
    if (Array.isArray(padArr)) { w = Number(padArr[1]) || 30; h = Number(padArr[2]) || 30; }
    const half = Math.max(w, h) / 2;
    if (Math.abs(cx - p.getState_X()) <= half && Math.abs(cy - p.getState_Y()) <= half) return true;
  }
  for (const l of lines) {
    const net = l.getState_Net ? l.getState_Net() : '';
    if (net !== NET || l.getState_Layer() !== layer) continue;
    if (segDist(cx, cy, l.getState_StartX(), l.getState_StartY(), l.getState_EndX(), l.getState_EndY()) <= (l.getState_LineWidth() || 10) / 2) return true;
  }
  for (const v of vias) {
    const net = v.getState_Net ? v.getState_Net() : '';
    if (net !== NET) continue;
    if (Math.hypot(cx - v.getState_X(), cy - v.getState_Y()) <= (v.getState_Diameter() || 24) / 2) return true;
  }
  return false;
}

function blocked(cx, cy, layer) {
  for (const o of obstacles) {
    if (o.layer !== 0 && o.layer !== layer) continue;
    if (cx >= o.x1 && cx <= o.x2 && cy >= o.y1 && cy <= o.y2) return true;
  }
  for (const s of segs) {
    if (s.layer !== layer) continue;
    if (segDist(cx, cy, s.x1, s.y1, s.x2, s.y2) <= s.r) return true;
  }
  for (const c of circles) {
    if (Math.hypot(cx - c.x, cy - c.y) <= c.r) return true;
  }
  return false;
}

const report = { grid: GRID, nx, ny, layers: {} };
const created = [];

for (const layer of LAYERS) {
  const free = [];
  const gnd = [];
  for (let i = 0; i < nx; i++) {
    const rowF = [], rowG = [];
    for (let j = 0; j < ny; j++) {
      const cx = x0 + (i + 0.5) * GRID, cy = y0 + (j + 0.5) * GRID;
      rowF.push(!blocked(cx, cy, layer));
      rowG.push(onGndCopper(cx, cy, layer));
    }
    free.push(rowF); gnd.push(rowG);
  }
  // 只保留与 GND 铜连通的连通块，避免出现悬空孤岛（否则客户端报 Connection Error）
  const seen = free.map(r => r.map(() => false));
  const keep = free.map(r => r.map(() => false));
  const dirs = [[1,0],[-1,0],[0,1],[0,-1],[1,1],[1,-1],[-1,1],[-1,-1]];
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
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) free[i][j] = keep[i][j];
  // 贪心矩形合并
  const used = free.map(r => r.map(() => false));
  const rects = [];
  for (let j = 0; j < ny; j++) {
    for (let i = 0; i < nx; i++) {
      if (!free[i][j] || used[i][j]) continue;
      let w = 1;
      while (i + w < nx && free[i + w][j] && !used[i + w][j]) w++;
      let h = 1;
      outer: while (j + h < ny) {
        for (let k = 0; k < w; k++) if (!free[i + k][j + h] || used[i + k][j + h]) break outer;
        h++;
      }
      for (let a = 0; a < w; a++) for (let b = 0; b < h; b++) used[i + a][j + b] = true;
      rects.push({ x: x0 + i * GRID, y: y0 + j * GRID, w: w * GRID, h: h * GRID });
    }
  }
  report.layers[layer] = { freeCells: free.flat().filter(Boolean).length, totalCells: nx * ny, rects: rects.length };
  if (DRY) continue;
  for (const r of rects) {
    // 外扩 1 mil：相邻矩形互相搭接，避免出现悬空孤岛（同网铜皮重叠不违规）
    const poly = eda.pcb_MathPolygon.createPolygon(['R', r.x - 1, r.y + r.h + 1, r.w + 2, r.h + 2, 0, 0]);
    const f = await eda.pcb_PrimitiveFill.create(layer, poly, NET, 0, 10, false);
    if (f) created.push(f.getState_PrimitiveId());
  }
}
if (!DRY) await eda.pcb_Document.save();
report.createdFills = created.length;
return report;
