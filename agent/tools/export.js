// 在编辑器里执行：导出 Gerber 与 BOM，返回 base64（由 Python 侧落盘）
// 传参：__CLI__.args = { gerberName?: string, bomName?: string, bomType?: 'xlsx'|'csv' }
const args = (typeof __CLI__ !== 'undefined' && __CLI__.args) || {};
const gerberName = args.gerberName || 'wishboard_gerber';
const bomName = args.bomName || 'wishboard_bom';
const bomType = args.bomType || 'xlsx';

const steps = [];

const pcbList = await eda.dmt_Pcb.getAllPcbsInfo();
if (!pcbList || pcbList.length === 0) throw new Error('工程内没有 PCB');
steps.push({ step: 'listPcb', count: pcbList.length, names: pcbList.map((p) => p.name) });
const tabId = await eda.dmt_EditorControl.openDocument(pcbList[0].uuid);
if (!tabId) throw new Error('打开 PCB 失败');
await eda.dmt_EditorControl.waitForDocumentReady(tabId);
steps.push({ step: 'openPcb', tabId });

const toBase64 = (blob) =>
  new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result).split(',')[1] || '');
    reader.onerror = () => reject(new Error('读取文件失败'));
    reader.readAsDataURL(blob);
  });

const gerber = await eda.pcb_ManufactureData.getGerberFile(gerberName);
if (!gerber) throw new Error('Gerber 导出失败：返回空');
const gerberB64 = await toBase64(gerber);
steps.push({ step: 'gerber', name: gerber.name, size: gerber.size });

const bom = await eda.pcb_ManufactureData.getBomFile(bomName, bomType);
if (!bom) throw new Error('BOM 导出失败：返回空');
const bomB64 = await toBase64(bom);
steps.push({ step: 'bom', name: bom.name, size: bom.size });

return {
  steps,
  gerber: { name: gerber.name, size: gerber.size, b64: gerberB64 },
  bom: { name: bom.name, size: bom.size, b64: bomB64 }
};
