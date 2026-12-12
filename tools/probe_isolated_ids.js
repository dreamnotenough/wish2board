const list = await eda.dmt_Pcb.getAllPcbsInfo();
const tab = await eda.dmt_EditorControl.openDocument(list[0].uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab);
const raw = await eda.pcb_Drc.check(true, false, true) || [];
const out = [];
function walk(x) {
  if (Array.isArray(x)) { x.forEach(walk); return; }
  if (!x || typeof x !== 'object') return;
  if (x.errorObjType && (!x.obj2 || !x.obj2.suffix)) {
    const ed = ((x.explanation || {}).errData) || {};
    out.push({ t: x.errorObjType, id: ed.obj1, pos: ed.position });
  }
  Object.values(x).forEach(walk);
}
walk(raw);
return out;
