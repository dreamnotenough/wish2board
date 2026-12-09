// 删除工程里所有铺铜填充（重新铺铜前清理，避免叠加）
const all = await eda.pcb_PrimitiveFill.getAll();
let n = 0;
for (const f of all) {
  const id = f.getState_PrimitiveId();
  if (id) { await eda.pcb_PrimitiveFill.delete(id); n++; }
}
await eda.pcb_Document.save();
return { removed: n };
