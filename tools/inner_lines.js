// 检查「平面层上是否有走线」：内层（id>=15）上任何 LINE 都算违规
const lines = await eda.pcb_PrimitiveLine.getAll();
const by = {};
for (const l of lines) {
  const layer = l.getState_Layer ? l.getState_Layer() : null;
  if (layer === null || layer < 15) continue;
  const x1 = l.getState_StartX(), y1 = l.getState_StartY();
  const x2 = l.getState_EndX(), y2 = l.getState_EndY();
  const len = Math.hypot(x2 - x1, y2 - y1);
  const net = l.getState_Net ? l.getState_Net() : '';
  const k = String(layer);
  by[k] = by[k] || {segments: 0, lengthMil: 0, nets: {}};
  by[k].segments += 1;
  by[k].lengthMil += len;
  by[k].nets[net] = (by[k].nets[net] || 0) + 1;
}
let segs = 0, mil = 0;
for (const k in by) { segs += by[k].segments; mil += by[k].lengthMil; }
return {innerSegments: segs, innerLengthMil: Math.round(mil), byLayer: by};
