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
        "- **封装内部几何**（E 5 / K 7 / N 7）：锁定/槽形焊盘与封装自带填充之间的距离，板级改铜改不了，需换封装。",
        "- 其余 9 块（A B D L M P Q R T）：0 条。",
        "",
        "## 已做过的排除实验",
        "",
        "铺铜净空 12/14/16/18/20/24、按网络单独加大、离线补线、客户端 API 补线、tombstone 清理、",
        "同网叠孔合并（L/M 8→2）、冗余过孔删除（L/M 2→0）。详见 `docs/PROGRESS.md` §3.19–§3.28。",
        "",
    ]
    out = ROOT / "docs" / "KNOWN_ISSUES.md"
    out.write_text("\n".join(md), encoding="utf-8")
    print("wrote", out, "total", total)


if __name__ == "__main__":
    main()
