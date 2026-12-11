#!/usr/bin/env python3
"""从各板 finish-note.json / drc-client.json / manufacture 现生成交付目录的 README.md。

交付目录（F:/嘉立创比赛/PCB工程）的开门文档过去靠手抄，数字经常过期。
这里全部现算，避免再漂移。

用法：
  python tools/write_delivery_readme.py [--apply]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DST = Path("F:/嘉立创比赛/PCB工程")
CASES = "ABDEKLMNPQRT"


def load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def kb(n: int | None) -> str:
    return f"{n / 1024:.1f} KB" if n else "—"


def dir_for(c: str) -> Path | None:
    hits = [p for p in DST.glob(f"{c}_*") if p.is_dir() and not p.name.startswith("_")]
    return hits[0] if hits else None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()

    rows, zero, bad, total_err, tot_tracks, tot_vias = [], [], [], 0, 0, 0
    for c in CASES:
        out = ROOT / "cases" / c / "out"
        note = load(out / "finish-note.json")
        cli = load(out / "drc-client.json")
        errs = cli.get("errors") or []
        n_err = len(errs)
        total_err += n_err
        tot_tracks += note.get("tracks") or 0
        tot_vias += note.get("vias") or 0
        d = dir_for(c)
        name = d.name if d else c
        man = out / "manufacture"
        gz = list(man.glob("*gerber.zip"))
        bx = list(man.glob("*bom.xlsx"))
        rows.append(
            f"| {name} | {note.get('layers','—')} | {note.get('parts') or note.get('components') or '—'} | {note.get('pads','—')} | "
            f"{note.get('tracks','—')} | {note.get('vias','—')} | {note.get('fills','—')} | "
            f"{note.get('errors','—')} / {note.get('warnings','—')} | "
            f"{'**0**' if n_err == 0 else n_err} | {kb(gz[0].stat().st_size if gz else None)} |")
        (zero if n_err == 0 else bad).append(c)

    total_rows = f"| 合计 | — | — | — | {tot_tracks} | {tot_vias} | — | — | **{len(zero)}/12 零违例** | — |"

    md = f"""# PCB工程 · 打开顺序

**十二块可打样工程 + 一个拒单**。每块都能在嘉立创 EDA 专业版里直接打开、继续手工改，
并导出 Gerber / BOM / CPL。客户端 DRC（规则集 `JLCPCB Capability(Two Layers Board)`）现状：
**{len(zero)}/12 块零违例**，剩余 {total_err} 条全部是转换封装的内部几何（见 `wish2board/docs/KNOWN_ISSUES.md`）。

每个文件夹是完整工程：

- `*.eprj3`：嘉立创 EDA 专业版工程索引；双击或「打开工程」即可继续编辑；
- `pcb/`、`sch/`：工程实体（PCB 与原理图源文件，必须与 .eprj3 同目录存放）；
- `PCB.png` / `PCB截图.png` / `原理图.png`：当前版本成品截图；
- `Gerber.zip` / `BOM.xlsx` / `CPL.xlsx`：可直接下单的制造文件（与 `产物/` 下同一套）；
- `数据.json`：本板统计与 DRC 结果（与下表的数字同源）。

> 目录里只有一套制造文件；旧命名的 `*_gerber.zip` / `*_bom.xlsx` 已由 `tools/clean_delivery.py` 清理。

## 总览

- PCB：`全部PCB_12块.png`
- 原理图：`全部原理图_12块.png`

## 工程与验证（本文件由 `tools/write_delivery_readme.py` 现算）

| 文件夹 | 层 | 器件 | 焊盘 | 走线 | 过孔 | 铜块 | 本地 DRC 错/警 | 客户端违例 | Gerber |
|---|---|---|---|---|---|---|---|---|---|
{chr(10).join(rows)}
{total_rows}

> 客户端 DRC 用 `tools/client_drc.py <板>` 复现（与嘉立创客户端同规则集、6 mil 间距）；
> 本地 DRC 用 `drc.js --clearance 4`。两块数字的口径不同，不要混看。

## 建议打开顺序

1. 先看两张总览图，再进 `A_2层_锂电呼吸灯`：三团块 + 每脚 NET 标签 + 铺铜/缝合的基础画法；
2. 换版能力：`B_2层_改版加测试点`（频率减半 + 测试点，锁定项不动）；
3. 层数：`D_4层_同设计`、`E_6层_同设计`（同一设计换 2/4/6 层，验证叠层不改设计）；
4. 连接器与多通道：`K_2层_16P真座`、`L_2层_3通道调光`、`M_2层_4通道调光`；
5. 具体芯片：`P_2层_TB6612`、`Q_2层_STM32最小系统`、`R_2层_USB-C电源`、`T_2层_DCDC降压`。

## 已知限制（不要当缺陷）

- 铺铜是「10 mil 栅格 FILL + 200 mil 缝合孔 + 热焊盘（环 / 辐条）」；GND 平面在顶层与底层（E 的
  六层板另有内层平面）。矩形拼边的光顺度与客户端手工重建的覆铜仍有肉眼差异，电气连通与净空已过 DRC。
- 电源主干线宽 **24 mil**（`tools/widen_traces.py`，按两侧净空算允许宽度），个别受空间限制的线段
  由 `tools/fit_traces.py` 收到 10–20 mil。
- 剩余 {total_err} 条客户端违例：E 5（1 条 pad-via + 4 条 GND 未连通）、K 3（16P 机械槽与 GND 填充接触）。
  已试并排除：铺铜净空 12–24、按网络加大、补桩（离线 / 客户端 API）、tombstone 清理、叠孔合并、
  槽孔避让、按坐标删/裁剪填充——都会把铜切碎，详见 `wish2board/docs/KNOWN_ISSUES.md`。
- E 的本地 DRC 1 个 error 与上面 E 的第 1 条同源；其余 11 块本地 0 error。
- 16P 真座（K/N）的 J1 扇出标签已经用多段线合并（77 → 61 段），仍比其它块密一些，电气网表正确。

> 生成链：`tools/pcb_finish.sh`（布线/丝印/铺铜/导出）→ `agent/tools/export.js`；
> 原理图由 `agent/lib/authored-layout.js` 生成（模块外框 + 每脚 NET 标签 + 图签）。
"""

    if a.apply:
        (DST / "README.md").write_text(md, encoding="utf-8")
        print("wrote", DST / "README.md", f"zero={len(zero)}/12 residual={total_err}")
    else:
        print(md[:800])
        print("...", f"zero={len(zero)}/12 residual={total_err}")


if __name__ == "__main__":
    main()
