#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""【STATUS：未生效，留作诊断/后续尝试】
把 design.json 里标了 `label: false` 的导线，在已生成的 .esch2 里真的隐藏网络标签。

实测结局（2026-12-11 20:20）：本脚本能把 23 个 NET 属性的 `valueVisible` 改成 false
（文件里确实变成 false），但**客户端渲染截图里标签照样显示**——`eda.js screenshot` 会
从磁盘打开工程（headless），所以不是"没重载"，而是客户端画网络名不看这个属性。
要继续，得在客户端里找到真正控制网络名显示的字段（`sch_PrimitiveAttribute` 的其他键，
或 WIRE 自身的显示位），否则这条路走不通。

为什么需要这一步：K/N 这类板用了客户端系统库器件（LCSC），`build.js` 会走
`clientBuild` 分支——导线由客户端 `eda.sch_SourcePrimitiveWire.add()` 画，
那个接口**总是把标签打开**；随后 `lib/cli-lib.js` 会尝试 `attribute.modify(..., {valueVisible:false})`
把它关掉，但（实测）这一步失败时不报错、标签依旧可见，于是 design.json 里的
`label:false` 对最终图纸完全无效（K 板 23 条被静音的线，输出里 77 个 NET 标签全部可见）。

这个脚本直接改生成出来的 `.esch2`：按导线端点几何找到对应 WIRE 的 `lineGroup`，
再把该 WIRE 的 `NET` 属性 `valueVisible` 置 false。只动这一个字段，几何一律不碰。

用法：
  python tools/sch_hide_labels.py --dir cases/K/out [--sch Schematic1 --sheet P1] [--apply]
默认 dry-run，打印将要隐藏的标签坐标与数量。
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

EPS = 0.51


def load_records(path: Path) -> list[tuple[dict, dict]]:
    out = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        if "||" not in ln:
            continue
        head, rest = ln.split("||", 1)
        try:
            h = json.loads(head)
        except Exception:
            continue
        body = rest.rstrip("|")
        try:
            b = json.loads(body)
        except Exception:
            b = {}
        out.append((h, b))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="case 的 out 目录")
    ap.add_argument("--sch", default="Schematic1")
    ap.add_argument("--sheet", default="P1")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()

    out = Path(a.dir)
    design = json.loads((out.parent / "design.json").read_text(encoding="utf-8"))
    wires = design["sch"]["wires"]
    hide = []
    for w in wires:
        if w.get("label") is False:
            for k in range(len(w["points"]) - 1):
                hide.append((tuple(w["points"][k]), tuple(w["points"][k + 1])))

    esch = out / "sch" / a.sch / f"{a.sheet}.esch2"
    recs = load_records(esch)

    def match(seg, start, end) -> bool:
        return (abs(start[0] - seg[0][0]) <= EPS and abs(start[1] - seg[0][1]) <= EPS
                and abs(end[0] - seg[1][0]) <= EPS and abs(end[1] - seg[1][1]) <= EPS)

    groups = set()
    for h, b in recs:
        if h.get("type") != "LINE":
            continue
        start = (b.get("startX"), b.get("startY"))
        end = (b.get("endX"), b.get("endY"))
        if any(match(s, start, end) for s in hide):
            groups.add(b.get("lineGroup"))

    visible = 0
    for h, b in recs:
        if h.get("type") != "ATTR" or b.get("key") != "NET":
            continue
        if b.get("parentId") in groups and b.get("valueVisible") is not False:
            visible += 1
            b["valueVisible"] = False

    print(f"{esch.name}: design 静音 {len(hide)} 段 → 命中 {len(groups)} 条 WIRE，"
          f"可隐藏 {visible} 个 NET 标签")
    if not a.apply:
        print("dry-run：加 --apply 才写盘")
        return

    # 只改需要改的那些行，其余整行原样写回（空 body 的 ATTR|| 也不能重排成 {}）。
    raw = esch.read_text(encoding="utf-8").splitlines()
    done = 0
    for i, ln in enumerate(raw):
        if "\\" not in ln and "||" not in ln:
            continue
        if '"key":"NET"' not in ln:
            continue
        head, rest = ln.split("||", 1)
        try:
            h = json.loads(head)
            b = json.loads(rest.rstrip("|"))
        except Exception:
            continue
        if h.get("type") != "ATTR" or b.get("key") != "NET":
            continue
        if b.get("parentId") in groups and b.get("valueVisible") is not False:
            raw[i] = ln.replace('"valueVisible":true', '"valueVisible":false')
            done += 1
    esch.write_text("\n".join(raw) + "\n", encoding="utf-8")
    print(f"已写盘（改 {done} 行）")


if __name__ == "__main__":
    main()
