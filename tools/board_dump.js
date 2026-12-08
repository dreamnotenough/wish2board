// 导出 PCB 上的器件与丝印文字，给 agent/audit_board.py 用。
// 用法：node scripts/eda.js run --dir cases/A/out --file tools/board_dump.js --pcb
const comps = await eda.pcb_PrimitiveComponent.getAll();
const texts = await eda.pcb_PrimitiveString.getAll();
return {
  comps: comps.map(c => ({ref: c.getState_Designator(), x: c.getState_X(), y: c.getState_Y()})),
  texts: texts.map(s => ({
    text: (s.getState_String && s.getState_String()) || (s.getState_Text && s.getState_Text()) || '',
    x: s.getState_X(), y: s.getState_Y(), layer: s.getState_Layer()
  }))
};
