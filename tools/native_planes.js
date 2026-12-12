// 在当前工程的 PCB 页面内执行。仅对存在的原生地和电源边界重建铜区。
const pr=await eda.dmt_Project.getCurrentProjectInfo();
const doc=await eda.dmt_SelectControl.getCurrentDocumentInfo();
if(!pr || !doc || doc.documentType!==3) throw new Error('未打开目标 PCB');
const available=(await eda.pcb_Drc.getAllRuleConfigurations(true)).map(c=>c.name);
const borders=await eda.pcb_PrimitivePour.getAll();
if(!borders.length) throw new Error('找不到 GND 铺铜边界');
const wanted=borders.length>2?'JLCPCB Capability(Multiple Layers Board)':'JLCPCB Capability(Two Layers Board)';
const expected=await eda.pcb_Drc.getRuleConfiguration(wanted);
if(!expected) throw new Error('缺少工艺参数');
const results=[];
for(const p of borders) results.push(Boolean(await p.rebuildCopperRegion()));
const count=(await eda.pcb_PrimitivePoured.getAll()).length;
const saved=await eda.pcb_Document.save();
const rule=await eda.pcb_Drc.getCurrentRuleConfigurationName();
const passed=await eda.pcb_Drc.check(true,false,false);
const details=passed?[]:await eda.pcb_Drc.check(true,false,true);
return {available,expected,results,count,saved,rule,wanted,passed,details};

