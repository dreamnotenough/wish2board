#!/usr/bin/env python3
"""核对每颗料的料号与封装：design.json 的位号/封装 必须与 datasheets/lcsc-map.json 对得上。

判定三条：
  1) design 里的每个位号在 map 里有料号；
  2) map 里的 fp_expected 与 design 的 footprint 名匹配（前缀或全等，允许库里的 _1/_PWR 后缀）；
  3) 同一位号的值（10uF/5.1k…）与 map 的 value 一致（有写 value 时）。

任何一条不过 → 退出码 1，报告里逐条列「缺什么、差在哪」。
"""
from __future__ import annotations
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAP_PATH = ROOT / "datasheets" / "lcsc-map.json"
CODE_RE = re.compile(r"^C\d{5,}$")


def load_map() -> dict:
    return json.loads(MAP_PATH.read_text(encoding="utf-8"))


def norm(s: str) -> str:
    return (s or "").strip().upper().replace(" ", "")


def fp_match(expected: str, actual: str) -> bool:
    e, a = norm(expected), norm(actual)
    if not e or not a:
        return False
    return a == e or a.startswith(e) or e.startswith(a)


def check_case(case: str, cmap: dict) -> list[str]:
    design = json.loads((ROOT / "cases" / case / "design.json").read_text(encoding="utf-8"))
    problems: list[str] = []
    for part in design.get("parts", []):
        pid = part.get("id")
        sym, fp = part.get("symbol"), part.get("footprint")
        fp_name = fp.get("name") if isinstance(fp, dict) else (fp or "")
        value = part.get("value") or ""
        row = cmap.get(f"{case}:{pid}") or cmap.get(pid)
        if not row:
            problems.append(f"{case} {pid}: 没有料号记录")
            continue
        if row.get("bom", True) and not CODE_RE.match(row.get("lcsc", "")):
            problems.append(f"{case} {pid}: 料号格式不对（{row.get('lcsc')}）")
        inline = bool(fp_name) and not str(fp_name).startswith("None")
        if inline and not fp_match(row.get("fp_expected", ""), fp_name):
            problems.append(
                f"{case} {pid}: 封装对不上，map={row.get('fp_expected')} design={fp_name}")
        if row.get("value") and norm(row["value"]) != norm(value):
            problems.append(f"{case} {pid}: 值对不上，map={row['value']} design={value}")
    return problems


def main() -> int:
    cases = sys.argv[1:] or ["A", "B", "D", "E"]
    cmap = load_map()
    all_problems: list[str] = []
    for case in cases:
        probs = check_case(case, cmap)
        all_problems += probs
        status = "PASS" if not probs else f"FAIL {len(probs)}"
        print(f"{case}: {status}（{len(json.loads((ROOT / 'cases' / case / 'design.json').read_text(encoding='utf-8')).get('parts', []))} 颗）")
        for p in probs:
            print("   -", p)

    print("\n料号表：")
    for pid in sorted(cmap):
        r = cmap[pid]
        print(f"  {pid:<3} {r['lcsc']:<13} {r.get('value',''):<7} {r['package']:<10} {r['mpn']}")
    print(f"\n结论：{'全部通过' if not all_problems else f'{len(all_problems)} 条待修'}")
    return 0 if not all_problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
