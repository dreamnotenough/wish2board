// 在编辑器里执行：导出 Gerber、BOM 与坐标文件（CPL），返回 base64（由 Python 侧落盘）
// 传参（eda.js run --args）：{ gerberName?, bomName?, bomType?, cplName? }
// 说明：坐标文件（PickAndPlace）是嘉立创下单的必需项之一，和 Gerber、BOM 一起才算
// 「可直接下单」。字段名沿用 __args（eda.js 注入的对象），同时兼容旧写法 __CLI__.args。
const args =
  (typeof __args !== 'undefined' && __args) ||
  (typeof __CLI__ !== 'undefined' && __CLI__.args) ||
  {};
const gerberName = args.gerberName || 'wishboard_gerber';
const bomName = args.bomName || 'wishboard_bom';
const cplName = args.cplName || 'wishboard_cpl';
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

// 坐标文件：嘉立创下单要 CPL（贴片坐标），缺失时不是「可直接下单」的产物
let cpl = null;
try {
  cpl = await eda.pcb_ManufactureData.getPickAndPlaceFile(cplName);
} catch (e) {
  steps.push({ step: 'cpl', error: String((e && e.message) || e) });
}
if (!cpl) throw new Error('坐标文件（PickAndPlace）导出失败：返回空');
const cplB64 = await toBase64(cpl);
steps.push({ step: 'cpl', name: cpl.name, size: cpl.size });

return {
  steps,
  gerber: { name: gerber.name, size: gerber.size, b64: gerberB64 },
  bom: { name: bom.name, size: bom.size, b64: bomB64 },
  cpl: { name: cpl.name, size: cpl.size, b64: cplB64 },
};
