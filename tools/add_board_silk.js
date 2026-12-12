// 给 PCB 顶层丝印补「板名 · 层数 · 版本」（幂等 + 网格搜索最大净空位置）
// 用法：eda.js run --dir cases/<id>/out --file tools/add_board_silk.js --pcb --args '{"text":"...","w":2200,"h":1250}'
// 实测要点：
//   · pcb_PrimitiveString.create 只有前 7 个位置参数可用（layer,x,y,text,fontFamily,fontSize,lineWidth），
//     多传会读 undefined.primitiveId 报错；layer 3 = TopSilkscreen。
//   · 位置：在 3 行 × 5 列的候选格里，按"文字框到最近障碍（焊盘/已有丝印）的距离"取最大者。
const A = (typeof __args !== 'undefined' && __args) || {};
const text = String(A.text || '').trim();
const W = Number(A.w || 0), H = Number(A.h || 0);
if (!text || !W || !H) return { error: 'text/w/h required' };

const S = eda.pcb_PrimitiveString, P = eda.pcb_PrimitivePad;
const sAll = await S.getAll(); const strings = Array.isArray(sAll) ? sAll : [];
const pAll = await P.getAll(); const pads = Array.isArray(pAll) ? pAll : [];

const font = Math.max(40, Math.round(Math.min(W, H) / 26));
const lineW = Math.max(6, Math.round(font / 7));
let em = 0;                         // 中文字宽按 1.0em、ASCII 按 0.55em 估
for (const ch of text) em += (ch.codePointAt(0) > 0x2E80 ? 1.0 : 0.55);
const tw = Math.round(em * font);
const th = Math.round(font * 1.25);

function padBox(o) {
  const x = Number(o.getState_X ? o.getState_X() : 0), y = Number(o.getState_Y ? o.getState_Y() : 0);
  let w = 40, h = 40;
  try { const p = o.getState_Pad && o.getState_Pad(); if (Array.isArray(p)) { w = Number(p[1]) || w; h = Number(p[2]) || h; } } catch (e) {}
  const r = Math.max(w, h) / 2;
  return [x - r, y - r, x + r, y + r];
}
const boxes = [];
for (const o of pads) boxes.push(padBox(o));
for (const o of strings) {
  const t = String(o.getState_Text ? o.getState_Text() : '').trim();
  if (!t || t === text) continue;
  const x = Number(o.getState_X ? o.getState_X() : 0), y = Number(o.getState_Y ? o.getState_Y() : 0);
  let e2 = 0; for (const ch of t) e2 += (ch.codePointAt(0) > 0x2E80 ? 1.0 : 0.55);
  // 已有丝印按 1.35 倍宽 + 上下各 1 个字高放大，避免贴边挤压
  boxes.push([x - font * 0.3, y - th * 1.4, x + e2 * font * 0.75, y + th * 1.0]);
}
function clearance(x, y) {                 // 文字框到最近障碍的间隙（负=相交）
  const r = [x, y - th, x + tw, y + th];
  let best = Infinity;
  for (const b of boxes) {
    const dx = Math.max(b[0] - r[2], r[0] - b[2], 0);
    const dy = Math.max(b[1] - r[3], r[1] - b[3], 0);
    const d = (dx === 0 && dy === 0) ? -1 : Math.hypot(dx, dy);
    if (d < best) best = d;
  }
  return best === Infinity ? 999 : best;
}
const m = Math.round(Math.min(W, H) * 0.04);
const xs = [m, Math.round((W - tw) / 2), W - tw - m, Math.round(m + W * 0.12), Math.round(W - tw - m - W * 0.12)];
const ys = [Math.round(font * 2.0), Math.round(H * 0.5), Math.round(H - font * 1.7)];
let best = { x: m, y: ys[0], c: -999 };
if (A.force === 'bottom-left') { best = { x: m, y: ys[0], c: 0 }; }
else if (A.force === 'bottom-right') { best = { x: W - tw - m, y: ys[0], c: 0 }; }
else if (A.force === 'top-right') { best = { x: W - tw - m, y: ys[2], c: 0 }; }
for (const x of xs) for (const y of ys) {
  if (A.force) break;
  const c = clearance(x, y);
  if (c > best.c) best = { x, y, c };
}

const same = strings.filter(o => String(o.getState_Text ? o.getState_Text() : '').trim() === text);
const misplaced = same.filter(o => Math.abs(Number(o.getState_X ? o.getState_X() : 0) - best.x) > 2 ||
                                   Math.abs(Number(o.getState_Y ? o.getState_Y() : 0) - best.y) > 2);
if (misplaced.length) await S.delete(misplaced.map(o => o.getState_PrimitiveId()));
else if (same.length) return { skipped: true, x: best.x, y: best.y, clearance: Math.round(best.c) };

await S.create(3, best.x, best.y, text, 'Microsoft YaHei', font, lineW);
await eda.pcb_Document.save();
return { added: text, x: best.x, y: best.y, font, tw, clearance: Math.round(best.c) };
