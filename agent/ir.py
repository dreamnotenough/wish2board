#!/usr/bin/env python3
"""把一个案例摊平成「设计意图」的中间表示（IR），并给出两个 IR 的语义差分。

为什么要这层：`.eprj3` 是「一行一条 JSON、id 随机、坐标密集」的文本，直接 diff 是几万行噪声；
而评审真正关心的是「哪颗器件、哪个网络、哪条约束变了」。IR 只保留这些稳定字段：

  components: ref / value / footprint / lcsc / layer / x / y / pins{net}
  nets:       name → [ref.pin, ...]
  rules:      设计里声明的规则（线宽、间距、锁定项）
  digest:     几何摘要（板框、器件数、网络数），用于快速判断"是不是同一块板"

稳定键沿用实测经验（参考 docs/reference-notes.md）：
  位号 ref 是唯一稳定键；网络名是设计师给的语义 id，改名即视为变更；
  坐标只用于判断"是否挪动"，不参与是否同一器件的判定。

用法：
  python agent/ir.py --case A                 # 打印 IR 摘要
  python agent/ir.py --case A --json          # 输出完整 IR
  python agent/ir.py --diff A B               # A→B 的语义变更（案例 B 用）
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8", errors="replace"))


def build_ir(case_id: str) -> dict:
    case = ROOT / "cases" / case_id
    design_p = case / "design.json"
    if not design_p.exists():
        raise SystemExit(f"缺少 {design_p}")
    d = _load(design_p)
    dump_p = case / "out" / "audit.json"
    dump = _load(dump_p) if dump_p.exists() else {}
    pos = {c["ref"]: c for c in dump.get("comps", [])}
    lcsc = {}
    map_p = ROOT / "datasheets" / "lcsc-map.json"
    if map_p.exists():
        lcsc = _load(map_p)

    comps, nets = [], {}
    for p in d.get("parts", []):
        ref = p["id"]
        pins = p.get("pins") or {}
        for pin, net in pins.items():
            if net and net not in ("NC",) and not str(net).startswith("NC"):
                nets.setdefault(net, []).append(f"{ref}.{pin}")
        c = pos.get(ref) or {}
        m = lcsc.get(ref) or {}
        comps.append({
            "ref": ref,
            "value": p.get("value") or p.get("ic") or "",
            "footprint": p.get("footprint") or (p.get("ic") and f"ic:{p['ic']}") or "",
            "lcsc": m.get("lcsc") or "",
            "layer": "bottom" if float(c.get("layer", 1) or 1) not in (1, 2) else "top",
            "x": round(float(c.get("x", 0) or 0), 1),
            "y": round(float(c.get("y", 0) or 0), 1),
            "pins": {k: v for k, v in pins.items() if v},
        })
    comps.sort(key=lambda c: c["ref"])
    rules = ((d.get("pcbSpec") or {}).get("rules") or {})
    board = d.get("board") or {}
    digest_src = json.dumps({
        "board": [board.get("width"), board.get("height"), board.get("layers")],
        "refs": [c["ref"] for c in comps],
        "nets": sorted(nets),
    }, sort_keys=True)
    return {
        "case": case_id,
        "board": {"width": board.get("width"), "height": board.get("height"), "layers": board.get("layers")},
        "components": comps,
        "nets": {k: sorted(v) for k, v in sorted(nets.items())},
        "rules": rules,
        "digest": hashlib.sha256(digest_src.encode("utf-8")).hexdigest()[:16],
    }


def diff_ir(a: dict, b: dict) -> dict:
    ca = {c["ref"]: c for c in a["components"]}
    cb = {c["ref"]: c for c in b["components"]}
    added = sorted(set(cb) - set(ca))
    removed = sorted(set(ca) - set(cb))
    changed = []
    for ref in sorted(set(ca) & set(cb)):
        x, y = ca[ref], cb[ref]
        fields = {}
        for k in ("value", "footprint", "lcsc", "layer"):
            if x[k] != y[k]:
                fields[k] = [x[k], y[k]]
        if x["pins"] != y["pins"]:
            fields["pins"] = {"was": x["pins"], "now": y["pins"]}
        moved = (round(x["x"] - y["x"], 1), round(x["y"] - y["y"], 1))
        if moved != (0.0, 0.0):
            fields["moved_mil"] = list(moved)
        if fields:
            changed.append({"ref": ref, **fields})
    nets_a, nets_b = a["nets"], b["nets"]
    net_delta = {
        "added": sorted(set(nets_b) - set(nets_a)),
        "removed": sorted(set(nets_a) - set(nets_b)),
        "changed": {n: {"was": nets_a[n], "now": nets_b[n]}
                    for n in sorted(set(nets_a) & set(nets_b)) if nets_a[n] != nets_b[n]},
    }
    return {"from": a["case"], "to": b["case"], "added": added, "removed": removed,
            "changed": changed, "nets": net_delta,
            "same_board_size": a["board"] == b["board"]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case")
    ap.add_argument("--diff", nargs=2, metavar=("FROM", "TO"))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if a.diff:
        d = diff_ir(build_ir(a.diff[0]), build_ir(a.diff[1]))
        print(json.dumps(d, ensure_ascii=False, indent=2))
        return 0
    if not a.case:
        ap.error("需要 --case 或 --diff")
    ir = build_ir(a.case)
    if a.json:
        print(json.dumps(ir, ensure_ascii=False, indent=2))
        return 0
    print(f"案例 {ir['case']}  digest {ir['digest']}")
    print(f"  板 {ir['board']['width']}×{ir['board']['height']} mil · {ir['board']['layers']} 层"
          f" · {len(ir['components'])} 器件 · {len(ir['nets'])} 网络")
    print(f"  器件 {', '.join(c['ref'] for c in ir['components'])}")
    print(f"  网络 {', '.join(ir['nets'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
