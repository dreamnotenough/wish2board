// 布线质量原始统计：按层汇总走线长度/数量/线宽，统计过孔与网络
const lines = await eda.pcb_PrimitiveLine.getAll();
const vias = await eda.pcb_PrimitiveVia.getAll();
const byLayer = {};
let total = 0;
for (const l of lines) {
  const s = l.getState_StartX ? {x1: l.getState_StartX(), y1: l.getState_StartY(), x2: l.getState_EndX(), y2: l.getState_EndY()} : null;
  if (!s) continue;
  const layer = l.getState_Layer ? l.getState_Layer() : null;
  const w = l.getState_LineWidth ? l.getState_LineWidth() : null;
  const len = Math.hypot(s.x2 - s.x1, s.y2 - s.y1);
  const k = String(layer);
  byLayer[k] = byLayer[k] || {segments: 0, lengthMil: 0, widths: {}};
  byLayer[k].segments += 1;
  byLayer[k].lengthMil += len;
  byLayer[k].widths[String(w)] = (byLayer[k].widths[String(w)] || 0) + 1;
  total += len;
}
return {
  lines: lines.length,
  vias: vias.length,
  totalLengthMil: Math.round(total),
  byLayer,
};
