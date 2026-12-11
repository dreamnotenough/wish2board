#!/usr/bin/env python3
"""把一块板的焊盘几何 dump 成 pads.json（含位号/脚号/坐标/尺寸/旋转/层/网络/孔）。"""
from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EDA = Path("D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts/eda.js")
JS = r"""
const comps = await eda.pcb_PrimitiveComponent.getAll();
const byId = {};
for (const c of comps) byId[c.getState_PrimitiveId()] = c.getState_Designator();
const pads = await eda.pcb_PrimitivePad.getAll();
const out = [];
for (const p of pads) {
  out.push({
    comp: byId[p.getState_Component()] || '',
    number: p.getState_PadNumber(),
    x: p.getState_X(), y: p.getState_Y(),
    rot: p.getState_Rotation(),
    layer: p.getState_Layer(),
    net: p.getState_Net(),
    pad: p.getState_Pad(),
    hole: p.getState_Hole(),
    holeDiameter: p.getState_HoleDiameter()
  });
}
return out;
"""


def main() -> int:
    case = sys.argv[1]
    out = ROOT / "cases" / case / "out"
    tmp = out / "_dump_pads.js"
    tmp.write_text(JS, encoding="utf-8")
    r = subprocess.run(["node", str(EDA), "run", "--dir", str(out), "--file", str(tmp), "--pcb"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    tmp.unlink(missing_ok=True)
    data = json.loads(r.stdout)
    if not data.get("ok"):
        print("dump failed", data.get("error"))
        return 1
    (out / "pads.json").write_text(json.dumps(data["value"], ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{case}: {len(data['value'])} pads -> pads.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
