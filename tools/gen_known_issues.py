#!/usr/bin/env python3
"""从 cases/<id>/out/drc-client.json 生成各板"已知问题"清单（docs/KNOWN_ISSUES.md）。"""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = "ABDEKLMNPQRT"
NAMES = {}


def main() -> None:
    rows = []
    total = 0
    for c in CASES:
        p = ROOT / "cases" / c / "out" / "drc-client.json"
        if not p.exists():
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        errs = d.get("errors") or []
        total += len(errs)
        if not errs:
            rows.append(f"| {c} | 0 | — |")
            continue
        detail = []
        for e in errs:
            suf = " ↔ ".join(x or "—" for x in (e.get("suffix") or []))
            md = e.get("minDist")
            cl = e.get("clearance")
            extra = f"（{md} / {cl} mil）" if md is not None else ""
            detail.append(f"{e.get('type')}{extra}：{suf}")
        rows.append(f"| {c} | {len(errs)} | " + "<br>".join(detail) + " |")

    # 归类按实测生成：封装内部几何 vs 其它
    bad = [r.split("|")[1].strip() + " " + r.split("|")[2].strip()
           for r in rows if "| 0 |" not in r]
    zero = [r.split("|")[1].strip() for r in rows if "| 0 |" in r]
    cls_lines = []
    if bad:
        cls_lines.append("- **逐板剩余**：" + "、".join(bad) + "。")
    cls_lines.append("- **零违例**：" + ("、".join(zero) if zero else "无") + "。")
    kinds = set()
    for c in CASES:
        p2 = ROOT / "cases" / c / "out" / "drc-client.json"
        if not p2.exists():
            continue
        for e in (json.loads(p2.read_text(encoding="utf-8")).get("errors") or []):
            kinds.add(str(e.get("type")))
    if kinds:
        cls_lines.append("- **违例类型**：" + "、".join(sorted(kinds)) + "。")
    cls_lines.append("- **性质**：E 的 pad-via + GND 未连通、K 的封装槽与 GND 填充接触，")
    cls_lines.append("  都是转换封装的内部几何，板级改铜改不动，需换封装或挖空连接器下方铺铜。")

    md = [
        "# 已知问题清单（客户端 DRC）",
        "",
        "由 `tools/gen_known_issues.py` 从各板 `drc-client.json` 生成，与交付目录 `数据.json` 同源。",
        "规则集：`JLCPCB Capability(Two Layers Board)`，安全间距 6 mil。",
        "",
        "| 板 | 剩余违例 | 明细 |",
        "|---|---|---|",
        *rows,
        "",
        f"合计 **{total}** 条；12 块板里 {sum(1 for r in rows if '| 0 |' in r)} 块零违例。",
        "",
        "## 归类",
        "",
        *cls_lines,
        "",
        "## 已做过的排除实验",
        "",
        "铺铜净空 12/14/16/18/20/24、按网络单独加大、离线补线、客户端 API 补线、tombstone 清理、",
        "同网叠孔合并（L/M 8→2）、冗余过孔删除（L/M 2→0）、同网槽孔避让（K 3→7，回滚）、",
        "按坐标删/裁剪贴槽填充（K 3→5，回滚）。详见 `docs/PROGRESS.md` §3.19–§3.33。",
        "",
    ]
    out = ROOT / "docs" / "KNOWN_ISSUES.md"
    out.write_text("\n".join(md), encoding="utf-8")
    print("wrote", out, "total", total)


if __name__ == "__main__":
    main()
