const A = __args || {};
const S = eda.pcb_PrimitiveString, P = eda.pcb_PrimitivePad;
const sAll = await S.getAll(); const ss = Array.isArray(sAll) ? sAll : [];
const pAll = await P.getAll(); const pads = Array.isArray(pAll) ? pAll : [];
function padsBoxes() {
  return pads.map(o => {
    const x = Number(o.getState_X ? o.getState_X() : 0), y = Number(o.getState_Y ? o.getState_Y() : 0);
    let w = 40, h = 40;
    try { const p = o.getState_Pad && o.getState_Pad(); if (Array.isArray(p)) { w = Number(p[1]) || w; h = Number(p[2]) || h; } } catch (e) {}
    return [x - w / 2, y - h / 2, x + w / 2, y + h / 2];
  });
}
function bbox(o) {
  const t = String(o.getState_Text()); const f = Number(o.getState_FontSize()) || 28;
  const x = Number(o.getState_X()), y = Number(o.getState_Y());
  let em = 0; for (const ch of t) em += (ch.codePointAt(0) > 0x2E80 ? 1.0 : 0.58);
  const w = em * f, h = f * 1.25;
  return [x - w / 2, y - h / 2, x + w / 2, y + h / 2];
}
const target = ss.find(o => String(o.getState_Text ? o.getState_Text() : '') === A.text);
if (!target) return { error: 'not found', text: A.text };
const boxes = padsBoxes();
function hits(bb) { return boxes.some(b => !(bb[2] <= b[0] || b[2] <= bb[0] || bb[3] <= b[1] || b[3] <= bb[1])); }
const f = Number(target.getState_FontSize()) || 28;
const x0 = Number(target.getState_X()), y0 = Number(target.getState_Y());
let chosen = null;
for (const k of [1, -1, 2, -2, 3, -3, 4, -4]) {
  const ny = Math.round(y0 + k * f * 1.15);
  const bb = bbox(Object.assign(Object.create(Object.getPrototypeOf(target)), {})); // placeholder
  // 用真实 bbox 需按新 y 计算
  const w = (bbox(target)[2] - bbox(target)[0]) / 2;
  const cand = [x0 - w, ny - f * 0.62, x0 + w, ny + f * 0.62];
  if (!hits(cand)) { chosen = { x: x0, y: ny }; break; }
}
if (!chosen) return { error: 'no free spot', text: A.text, x0, y0 };
target.setState_X(chosen.x);
target.setState_Y(chosen.y);
if (typeof target.done === 'function') { await target.done(); }
await eda.pcb_Document.save();
return { moved: A.text, from: [x0, y0], to: [chosen.x, chosen.y] };
