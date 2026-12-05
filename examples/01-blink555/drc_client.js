const list = await eda.dmt_Pcb.getAllPcbsInfo();
if (!list || !list.length) throw new Error('no pcb');
const tab = await eda.dmt_EditorControl.openDocument(list[0].uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab);
const cfg = await eda.pcb_Drc.getCurrentRuleConfiguration();
const passed = await eda.pcb_Drc.check(true, false, false);
let details = null;
if (!passed) {
  try { details = await eda.pcb_Drc.check(true, false, true); } catch (e) { details = 'ERR ' + (e && e.message || e); }
}
return { cfgName: cfg && cfg.name, cfgKeys: cfg && Object.keys(cfg).slice(0, 20), passed,
         count: Array.isArray(details) ? details.length : null,
         sample: Array.isArray(details) ? details.slice(0, 12) : details };
