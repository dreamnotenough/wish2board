// 删除铺铜脚本批量加的缝合孔（GND、drill 12、diameter 24），保留原生过孔
const vias = await eda.pcb_PrimitiveVia.getAll();
let removed = 0, kept = 0;
for (const v of vias) {
  const net = v.getState_Net ? v.getState_Net() : '';
  const drill = v.getState_HoleDiameter ? v.getState_HoleDiameter() : 0;
  const dia = v.getState_Diameter ? v.getState_Diameter() : 0;
  const isStitch = net === 'GND' && drill === 12 && dia === 24;
  if (!isStitch) { kept++; continue; }
  await eda.pcb_PrimitiveVia.delete(v.getState_PrimitiveId());
  removed++;
}
await eda.pcb_Document.save();
return { removed, kept, total: vias.length };
