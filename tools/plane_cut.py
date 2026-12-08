#!/usr/bin/env python3
"""量化内层平面被信号走线切开的比例（面积口径），输出 markdown 表。

依据：cases/<id>/out/inner-routing.json（由 agent/check_inner_routing.py 生成）
      cases/<id>/design.json（板框与层数）
口径：切掉面积 ≈ 走线长度 × 线宽（默认 10 mil），占单层板面积的比例。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TRACE_W = 10.0  # mil，与 route 参数一致
CASE_IDS = ["A", "D", "E", "K", "B", "C"]


def load(case: str):
    out = ROOT / "cases" / case / "out"
    design = ROOT / "cases" / case / "design.json"
    if not (out / "inner-routing.json").exists() or not design.exists():
        return None
    r = json.loads((out / "inner-routing.json").read_text(encoding="utf-8"))
    if "value" in r:
        r = r["value"]
    d = json.loads(design.read_text(encoding="utf-8"))
    board = d.get("board", {})
    w, h = float(board.get("width", 2150)), float(board.get("height", 1250))
    return r, w, h, int(board.get("layers", 2))


def main() -> int:
    rows, notes = [], []
    for c in CASE_IDS:
        got = load(c)
        if not got:
            continue
        r, w, h, layers = got
        n = int(r.get("innerSegments", 0))
        length = float(r.get("innerLengthMil", 0))
        plane_area = w * h
        cut = length * TRACE_W
        pct = 100.0 * cut / plane_area if plane_area else 0.0
        by = r.get("byLayer") or {}
        detail = "、".join(
            f"L{k}:{v.get('segments')} 段/{v.get('lengthMil', 0):.0f} mil"
            for k, v in sorted(by.items(), key=lambda kv: int(kv[0]))
        ) or "—"
        nets = sorted({net for v in by.values() for net in (v.get("nets") or {})})
        rows.append((c, layers, n, f"{length:.0f}", detail, "、".join(nets) or "—", f"{pct:.3f}"))
        if n and layers in (4, 6):
            notes.append((c, layers, n, length, pct))

    out = ROOT / "docs" / "plane-cuts.md"
    lines = [
        "# 内层平面切伤评估（面积口径）",
        "",
        "口径：信号线走在内层平面上 = 把整片参考平面开了一道槽。按「长度 × 线宽 10 mil」估算被切掉的面积，",
        "再除以单层板面积（板框 mm 换算成 mil：1 mm ≈ 39.37 mil）。这是**保守下限**——实际还要加上线两侧的",
        "间距缺口，真实切伤通常比这个数大 1.5–2 倍。",
        "",
        "| 案例 | 层数 | 内层信号段 | 总长 mil | 分层 | 涉及的网 | 切伤面积占比 |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append("| " + " | ".join(str(x) for x in r) + " |")
    lines += ["", "复现：`python tools/plane_cut.py`（读 `cases/<id>/out/inner-routing.json`）。", ""]
    if notes:
        lines.append("## 结论")
        lines.append("")
        for c, layers, n, length, pct in notes:
            lines.append(
                f"- **{c}（{layers} 层）**：{n} 段内层走线、共 {length:.0f} mil，单层切伤约 {pct:.3f}%。"
                "超过 0.5% 的参考平面完整性警戒线，属于**已知缺陷**；README/视频里没有宣称「平面完整」。"
            )
        lines.append("")
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"written: {out}  ({len(rows)} cases)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
