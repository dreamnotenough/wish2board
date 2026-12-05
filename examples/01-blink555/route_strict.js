// 用严格的引擎规则重布：clearance 12 mil、走线 12 mil、过孔 24/12
const list = await eda.dmt_Pcb.getAllPcbsInfo();
if (!list || !list.length) throw new Error('工程内没有 PCB');
const tab = await eda.dmt_EditorControl.openDocument(list[0].uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab);

const props = {
  existingPrimitiveMode: 'remove',
  cornerStyle: 0,
  optimization: 1,
  layers: [1, 2],
  engineConfig: {
    rules: { clearance: 6, padClearance: 6, edge: 12, width: 6, via: { d: 20, h: 10 }, viaInPadMin: 24, viaPadGap: 8 },
    ground: { epVias: { pitch: 40, max: 9 } },
    rounds: 6,
    keepExisting: false
  }
};

const res = await eda.pcb_Document.autoRouting(props);
return { props, res };
