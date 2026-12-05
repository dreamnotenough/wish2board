// 在编辑器里执行：用嘉立创自己的规则档跑 PCB DRC，返回布尔 + 规则集名。
// 传参：__CLI__.args 可给 { verbose: true } 取前 12 条明细
const args = (typeof __CLI__ !== 'undefined' && __CLI__.args) || {};

const list = await eda.dmt_Pcb.getAllPcbsInfo();
if (!list || !list.length) throw new Error('工程内没有 PCB');
const tab = await eda.dmt_EditorControl.openDocument(list[0].uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab);

const cfg = await eda.pcb_Drc.getCurrentRuleConfiguration();
const passed = await eda.pcb_Drc.check(true, false, false);

let details = null;
if (args.verbose || !passed) {
  try {
    details = await eda.pcb_Drc.check(true, false, true);
  } catch (e) {
    details = 'ERR ' + ((e && e.message) || e);
  }
}

return {
  cfgName: cfg && cfg.name,
  passed,
  count: Array.isArray(details) ? details.length : null,
  sample: Array.isArray(details) ? details.slice(0, 12) : details
};
