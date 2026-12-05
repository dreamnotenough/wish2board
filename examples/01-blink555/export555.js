// 在编辑器里执行：导出 Gerber 与 BOM，返回 base64（由 tools/export.sh 落盘）
// 传参：__CLI__.args = { gerberName?: string, bomName?: string, bomType?: 'xlsx'|'csv' }
// invoke 的 --code-file 接收的是「async 函数体」，所以这里只写语句 + return。
const args = (typeof __CLI__ !== 'undefined' && __CLI__.args) || {};
const gerberName = args.gerberName || 'wishboard_gerber';
const bomName = args.bomName || 'wishboard_bom';
const bomType = args.bomType || 'xlsx';

const steps = [];

// 1) 选中工程里的第一块 PCB，并打开它（画布类 API 要求文档已打开且激活）
const pcbList = await eda.dmt_Pcb.getAllPcbsInfo();
if (!pcbList || pcbList.length === 0) throw new Error('工程内没有 PCB');
steps.push({ step: 'listPcb', count: pcbList.length, names: pcbList.map((p) => p.name) });
const tabId = await eda.dmt_EditorControl.openDocument(pcbList[0].uuid);
if (!tabId) throw new Error('打开 PCB 失败');
await eda.dmt_EditorControl.waitForDocumentReady(tabId);
steps.push({ step: 'openPcb', tabId });

// 2) 文件 → base64（FileReader 是编辑器里把 Blob 转成 JSON 可传字符串的做法）
const toBase64 = (blob) =>
  new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result).split(',')[1] || '');
    reader.onerror = () => reject(new Error('读取文件失败'));
    reader.readAsDataURL(blob);
  });

// 3) Gerber
const gerber = await eda.pcb_ManufactureData.getGerberFile(gerberName);
if (!gerber) throw new Error('Gerber 导出失败：返回空');
const gerberB64 = await toBase64(gerber);
steps.push({ step: 'gerber', name: gerber.name, size: gerber.size });

// 4) BOM
const bom = await eda.pcb_ManufactureData.getBomFile(bomName, bomType);
if (!bom) throw new Error('BOM 导出失败：返回空');
const bomB64 = await toBase64(bom);
steps.push({ step: 'bom', name: bom.name, size: bom.size });

return {
  steps,
  gerber: { name: gerber.name, size: gerber.size, b64: gerberB64 },
  bom: { name: bom.name, size: bom.size, b64: bomB64 }
};
