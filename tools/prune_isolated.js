// 删除客户端 DRC 报「单对象」错误的孤岛 Fill / Via（按 PrimitiveId 精确匹配）
const list = await eda.dmt_Pcb.getAllPcbsInfo();
const tab = await eda.dmt_EditorControl.openDocument(list[0].uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab);
const raw = await eda.pcb_Drc.check(true, false, true) || [];
const ids = { fill: [], via: [] };
function walk(x) {
  if (Array.isArray(x)) { x.forEach(walk); return; }
  if (!x || typeof x !== 'object') return;
  if (x.errorObjType && (!x.obj2 || !x.obj2.suffix)) {
    const ed = ((x.explanation || {}).errData) || {};
    if (ed.obj1) {
      if (x.errorObjType === 'Fill Region') ids.fill.push(ed.obj1);
      if (x.errorObjType === 'Via') ids.via.push(ed.obj1);
    }
  }
  Object.values(x).forEach(walk);
}
walk(raw);
let delF = 0, delV = 0, noDelete = false;
for (const id of ids.fill) {
  for (const f of await eda.pcb_PrimitiveFill.getAll()) {
    if (f.getState_PrimitiveId && f.getState_PrimitiveId() === id) {
      if (typeof f.delete !== 'function') { noDelete = true; break; }
      f.delete(); delF++; break;
    }
  }
}
for (const id of ids.via) {
  for (const v of await eda.pcb_PrimitiveVia.getAll()) {
    if (v.getState_PrimitiveId && v.getState_PrimitiveId() === id) {
      if (typeof v.delete !== 'function') { noDelete = true; break; }
      v.delete(); delV++; break;
    }
  }
}
if (delF || delV) await eda.pcb_Document.save();
return { want: { fill: ids.fill.length, via: ids.via.length }, delF, delV, noDelete };
