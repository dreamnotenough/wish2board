const list = await eda.dmt_Pcb.getAllPcbsInfo();
const tab = await eda.dmt_EditorControl.openDocument(list[0].uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab);
const ids = await eda.pcb_PrimitiveComponent.getAllPrimitiveId();
const comps = await eda.pcb_PrimitiveComponent.getAll();
const sample = (comps || []).slice(0, 6).map((c) => ({
  designator: c.designator || c.name, x: c.x, y: c.y, rotation: c.rotation, layer: c.layerId
}));
const passed = await eda.pcb_Drc.check(true, false, false);
return { pcb: list[0].name, componentCount: (comps || []).length, sample, drcPassed: passed };
