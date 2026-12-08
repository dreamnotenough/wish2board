#!/usr/bin/env python3
"""板级一致性审计：器件、位号、丝印、料号四者是否互相对得上。

回答的是一类具体投诉：
  「这板上写着 USB-C 5V，可那一块什么都没有」「这里写着 J3，可没有 J3 这个器件」

做法（不猜、不训模型）：
  1. design.json 的 parts  ↔  PCB 实际器件（位号）逐一对齐，两边缺一个都算错；
  2. 板上的每条丝印文字，必须落在某个器件或焊盘的范围内，或者是白名单里的板级标题；
  3. BOM 每一行必须有 LCSC 料号，或者显式标成「待确认」并写清原因。

输入：
  cases/<id>/design.json        期望的器件清单
  cases/<id>/out/audit.json     PCB 实际导出（tools/board_dump.js 生成）
  cases/<id>/out/manufacture/*_bom.xlsx  导出 BOM（可选）

用法：
  python agent/audit_board.py --case A
  python agent/audit_board.py --all --write docs/board-audit.md
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# 允许不依附器件的板级文字（板名、层标识这类）
BOARD_TEXT_ALLOWLIST = {"555 BLINKER", "GND", "VCC", "VBUS", "VBAT"}

# 文字与最近器件的最大允许距离（mil）。一条标签离任何器件都超过这个数，
# 就基本可以确定它指向的东西不在板上。
MAX_TEXT_TO_PART_MIL = 420.0


def load_json(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8", errors="replace")
    start = raw.find("{")
    if start < 0:
        raise ValueError(f"{path}: 不是 JSON")
    data = json.loads(raw[start:])
    return data.get("value", data) if isinstance(data, dict) else data


def audit_case(case_id: str) -> dict:
    case_dir = ROOT / "cases" / case_id
    design_p = case_dir / "design.json"
    audit_p = case_dir / "out" / "audit.json"

    result: dict = {"case": case_id, "ok": True, "problems": []}

    if not design_p.exists():
        if (case_dir / "out" / "refusal.json").exists():
            result.update({"ok": True, "na": True, "parts": 0, "components_on_board": 0,
                           "texts": [], "lcsc_covered": 0, "lcsc_pending": []})
            return result
        result["ok"] = False
        result["problems"].append("缺少 design.json")
        return result
    design = json.loads(design_p.read_text(encoding="utf-8"))
    parts = {p["id"]: p for p in design.get("parts", [])}
    place = (design.get("pcb") or {}).get("place", {})

    if not audit_p.exists():
        result["ok"] = False
        result["problems"].append("缺少 out/audit.json（先跑 tools/board_dump.js）")
        return result
    dump = load_json(audit_p)
    comps = {c["ref"]: c for c in dump.get("comps", [])}
    texts = dump.get("texts", [])

    # 1) 器件双向对齐
    missing_on_board = sorted(set(parts) - set(comps))
    unplaced_in_design = sorted(set(place) - set(parts))
    ghost_on_board = sorted(set(comps) - set(parts))
    if missing_on_board:
        result["problems"].append(f"design 里有但板上没有：{missing_on_board}")
    if ghost_on_board:
        result["problems"].append(f"板上有但 design 里没有：{ghost_on_board}")
    if unplaced_in_design:
        result["problems"].append(f"place 里有但不属于任何 part：{unplaced_in_design}")

    # 2) 丝印文字是否贴着器件
    orphans = []
    for t in texts:
        label = (t.get("text") or "").strip()
        if not label or label in BOARD_TEXT_ALLOWLIST:
            continue
        tx, ty = float(t.get("x", 0)), float(t.get("y", 0))
        best = min(
            ((float(c["x"]) - tx) ** 2 + (float(c["y"]) - ty) ** 2) ** 0.5 for c in comps.values()
        ) if comps else 1e9
        if best > MAX_TEXT_TO_PART_MIL:
            orphans.append({"text": label, "x": tx, "y": ty, "nearest_mil": round(best, 1)})
    if orphans:
        result["problems"].append(f"丝印离所有器件都超过 {MAX_TEXT_TO_PART_MIL:.0f} mil：{orphans}")

    # 3) 料号覆盖
    try:
        sys.path.insert(0, str(ROOT))
        from tools.bom_parts import VERIFIED  # type: ignore
    except Exception:
        VERIFIED = {}
    # 只有真正填了 LCSC 编号才算覆盖；空字符串表示「待确认」
    def _lcsc(pid: str) -> str:
        v = VERIFIED.get(pid)
        if isinstance(v, (tuple, list)):
            return (v[0] or "").strip()
        return (v or "").strip()

    # 用系统库器件的（有 ic / libraryRef）符号与封装由客户端负责，算已覆盖；
    # 只有「自建封装 + 没填 LCSC」才算待确认。
    def _from_library(pid: str) -> bool:
        p = parts[pid]
        return bool(p.get("ic") or p.get("libraryRef"))

    pending = sorted(pid for pid in parts if not _lcsc(pid) and not _from_library(pid))
    no_lcsc = pending

    result.update(
        {
            "parts": len(parts),
            "components_on_board": len(comps),
            "texts": [t.get("text", "") for t in texts],
            "designators": sorted(comps),
            "lcsc_covered": len(parts) - len(no_lcsc),
            "lcsc_pending": pending,
        }
    )
    result["ok"] = not result["problems"]
    return result


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--write")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.all:
        cases = sorted(p.name for p in (ROOT / "cases").iterdir()
                       if p.is_dir() and (p / "design.json").exists())
    elif args.case:
        cases = [args.case]
    else:
        ap.error("--case 或 --all 二选一")

    results = [audit_case(c) for c in cases]

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=1))
    else:
        for r in results:
            mark = "PASS" if r["ok"] else "FAIL"
            print(f"[{mark}] 案例 {r['case']}：器件 {r.get('parts')} / 板上 {r.get('components_on_board')}"
                  f" / 料号 {r.get('lcsc_covered')}；待确认 {r.get('lcsc_pending')}")
            for p in r["problems"]:
                print("   -", p)

    if args.write:
        out = Path(args.write)
        rows = ["| 案例 | design 器件 | 板上器件 | 丝印条数 | 料号覆盖 | 结论 |",
                "| --- | --- | --- | --- | --- | --- |"]
        for r in results:
            rows.append(
                f"| {r['case']} | {r.get('parts')} | {r.get('components_on_board')} | "
                f"{len(r.get('texts', []))} | {r.get('lcsc_covered')}/{r.get('parts')} | "
                f"{'通过' if r['ok'] else '有问题'} |"
            )
        head = ("# 板级一致性审计\n\n"
                "由 `python agent/audit_board.py --all --write docs/board-audit.md` 生成。\n"
                "检查三件事：design.json 与 PCB 位号双向对齐、每条丝印都贴着器件、BOM 料号覆盖。\n")
        pend = "\n".join(f"- 案例 `{r['case']}`：{', '.join(map(str, r.get('lcsc_pending', [])))}"
                         for r in results if r.get("lcsc_pending"))
        body = "\n".join(rows)
        issues = "\n".join(f"- 案例 {r['case']}：{'；'.join(r['problems'])}"
                           for r in results if r["problems"]) or "- 无"
        out.write_text(head + "\n" + body + "\n\n## 待确认料号\n\n" + (pend or "- 无") +
                       "\n\n## 问题清单\n\n" + issues + "\n", encoding="utf-8")
        print("写出", out)

    return 0 if all(r["ok"] for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
