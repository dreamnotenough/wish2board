// 给 PCB 顶层丝印补「板名 · 层数 · 版本」文字（幂等 + 自动避让已有标题）
// 用法：eda.js run --dir cases/<id>/out --file tools/add_board_silk.js --pcb --args '{"text":"...","w":2200,"h":1250}'
// 实测：pcb_PrimitiveString.create 只有前 7 个位置参数可用（再传会读 undefined.primitiveId 报错）；
//       layer 3 = TopSilkscreen（K 板既有 "16P 555 BLINKER" 同在 layer 3，已实测）。
const A = (typeof __args !== 'undefined' && __args) || {};
const text = String(A.text || '').trim();
const W = Number(A.w || 0);
const H = Number(A.h || 0);
if (!text || !W || !H) return { error: 'text/w/h required' };

const S = eda.pcb_PrimitiveString;
const all = await S.getAll();
const arr = Array.isArray(all) ? all : [];

const fontSize = Math.max(40, Math.round(Math.min(W, H) / 24));
const topY = Math.round(H - fontSize * 1.7);
const botY = Math.round(fontSize * 2.2);

// 顶部若已有别的标题文字（y 落在上 30%），我们改放底部，避免叠字
const occupiedTop = arr.some(o => {
  const t = String(o.getState_Text ? o.getState_Text() : '').trim();
  const y = Number(o.getState_Y ? o.getState_Y() : 0);
  return t && t !== text && y > H * 0.70;
});
const y = occupiedTop ? botY : topY;
const x = Math.round(W * 0.06);

// 幂等：已有同名文字且位置正确 → 跳过；位置不对 → 先删再建
const same = arr.filter(o => String(o.getState_Text ? o.getState_Text() : '').trim() === text);
const misplaced = same.filter(o => Math.abs(Number(o.getState_Y ? o.getState_Y() : 0) - y) > 2);
if (misplaced.length) {
  await S.delete(misplaced.map(o => o.getState_PrimitiveId()));
} else if (same.length) {
  return { skipped: true, y, why: 'already placed' };
}

await S.create(3, x, y, text, 'Microsoft YaHei', fontSize, Math.max(6, Math.round(fontSize / 7)));
await eda.pcb_Document.save();
return { added: text, x, y, fontSize, movedFromTop: occupiedTop };
