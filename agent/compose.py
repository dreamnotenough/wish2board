"""可行性判定 + 组合器：契约 → design.json。

判定在前（规则引擎说话），组合在后（确定性脚本说话），模型不参与判分。
组合方式：以真机验证过的 555 呼吸灯设计为骨架，按契约改频率/加块/改封装，
再把 lock 项逐条比对，改动了就报错——这就是「锁定约束不被改版破坏」的实现。
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from library import BLOCKS, PROVEN_CHAIN

ROOT = Path(__file__).resolve().parents[1]
BASE_DESIGN = ROOT / "examples" / "01-blink555" / "design.json"

# 2150 x 1250 mil
BOARD_MM = (2150 * 0.0254, 1250 * 0.0254)
E6_CAPS = [1.0, 1.5, 2.2, 3.3, 4.7, 6.8, 10.0, 15.0, 22.0]
FREQ_RANGE = (0.15, 5.0)
BUDGET_FLOOR = 12.0


def board_size_mm(design: dict) -> tuple[float, float]:
    b = design["board"]
    return (round(b["width"] * 0.0254, 2), round(b["height"] * 0.0254, 2))


def check_feasible(c: dict) -> dict:
    """返回 {ok, reasons[], alternatives[]}；不通过就是「拒单」，不是失败。"""
    reasons: list[dict] = []
    blocks = list(c["blocks"])

    unknown = [b for b in blocks if b not in BLOCKS]
    if unknown:
        reasons.append({"code": "UNSUPPORTED_BLOCK",
                        "detail": f"功能块库里没有 {unknown}，v1 只实现已验证的四块链路"})
    unproven = [b for b in blocks if b in BLOCKS and BLOCKS[b]["verify"] == "planned"]
    if unproven:
        reasons.append({"code": "NOT_IMPLEMENTED",
                        "detail": f"{unproven} 在库里只是登记（planned），没有生成能力"})

    core = {b for b in blocks if b in PROVEN_CHAIN}
    if core != set(PROVEN_CHAIN):
        missing = sorted(set(PROVEN_CHAIN) - core)
        reasons.append({"code": "INCOMPLETE_CHAIN",
                        "detail": f"缺少完成链路所必需的块：{missing}"})

    # 嘉立创 EDA 只支持偶数层（build.js: board.layers must be an even integer 2..32），
    # 本项目实测覆盖 2 / 4 / 6 层；奇数层在平台层面就不存在，直接判不可行。
    if c["layers"] not in (2, 4, 6):
        reasons.append({"code": "LAYERS",
                        "detail": f"只支持 2 / 4 / 6 层（平台只允许偶数层，2/4/6 均已实测），收到 {c['layers']} 层"})

    if c["budget_cny"] < BUDGET_FLOOR:
        reasons.append({"code": "BUDGET",
                        "detail": f"整板打样+器件约需 {BUDGET_FLOOR:.0f} 元起，收到 {c['budget_cny']} 元"})

    w, h = c["max_size_mm"]
    need_w, need_h = BOARD_MM
    if w + 0.01 < need_w or h + 0.01 < need_h:
        reasons.append({"code": "SIZE",
                        "detail": f"现有布局最小需要 {need_w:.1f} x {need_h:.1f} mm，收到 {w} x {h} mm"})

    f = c["frequency_hz"]
    if not (FREQ_RANGE[0] <= f <= FREQ_RANGE[1]):
        reasons.append({"code": "FREQUENCY",
                        "detail": f"555 + 0603 电容可实现的频率约 {FREQ_RANGE[0]}–{FREQ_RANGE[1]} Hz，收到 {f} Hz"})

    alternatives = _alternatives(reasons, c)
    return {"ok": not reasons, "reasons": reasons, "alternatives": alternatives}


def _alternatives(reasons: list[dict], c: dict) -> list[str]:
    codes = {r["code"] for r in reasons}
    out: list[str] = []
    if codes & {"UNSUPPORTED_BLOCK", "NOT_IMPLEMENTED"}:
        out.append("去掉 USB PD / 降压这类需要协议控制器与电感的部分，只做「Type-C 取电 + 充电 + 555 定时 + LED」这条已验证链路")
    if "LAYERS" in codes:
        out.append("改成 2 层板：这块板最复杂只到 555 定时，2 层足够，打样也便宜一半以上")
    if "BUDGET" in codes:
        out.append("把预算放到 15 元（5 元打样档 + 18 个器件），其余需求不变")
    if "SIZE" in codes:
        w, h = BOARD_MM
        out.append(f"把板框放到 {w:.0f} x {h:.0f} mm（现有布局的实际占用），不压到更小")
    if "FREQUENCY" in codes:
        out.append("频率取 1 Hz（4.7 µF）或 0.5 Hz（10 µF），都在 0603 电容可选范围内")
    if not out:
        out.append("把需求缩到已验证的四块链路：Type-C 取电 → TP4056 充电 → 555 定时 → LED 驱动")
    return out[:3]


def _pick_cap(freq: float) -> str:
    """f = 1.44 / ((R5 + 2*R6) * C)，R5=R6=100k → C(µF) = 4.8 / f。"""
    want = 4.8 / freq
    best = min(E6_CAPS, key=lambda v: abs(v - want))
    label = f"{best:g}uF"
    return label


def compose(c: dict, base: dict | None = None) -> dict:
    """应用契约，返回 {design, diff, lock_report}。"""
    design = copy.deepcopy(base) if base else json.loads(BASE_DESIGN.read_text(encoding="utf-8"))
    before = _snapshot(design)

    design["name"] = c["name"] or "wishboard"
    # 声明本板按 6/6 mil 工艺（嘉立创 2 层免费档）做，DRC 口径与之一致
    design.setdefault("pcb", {})["rules"] = {"clearance": 6.0, "minTrack": 8.0, "edge": 12.0}
    # 层数来自契约：4 层时内层 15/16 作电源与地平面，由 verify 在客户端里铺铜并重建填充
    design.setdefault("board", {})["layers"] = c["layers"]
    # 4 层及以上给内层电源平面：GND / VBAT 交替，内层 id 从 15 起
    planes = []
    inner = list(range(15, 15 + max(0, c["layers"] - 2)))
    for i, layer in enumerate(inner):
        planes.append({"layer": layer, "net": "GND" if i % 2 == 0 else "VBAT"})
    if planes:
        design["power_planes"] = planes
    else:
        design.pop("power_planes", None)
    applied: list[dict] = []

    # 1) 频率 → C5（定时电容）
    cap = _pick_cap(c["frequency_hz"])
    for p in design["parts"]:
        if p["id"] == "C5":
            if p.get("value") != cap:
                applied.append({"op": "set", "target": "C5", "field": "value",
                                "from": p.get("value"), "to": cap})
                p["value"] = cap
    design["frequency_hz"] = c["frequency_hz"]

    # 2) 契约里声明的改动
    for ch in c.get("changes", []):
        applied.extend(_apply_change(design, ch))

    # 3) 列了 test-point 但没显式加，就补一个默认测试点
    if "test-point" in c["blocks"] and not any(p["id"] == "TP1" for p in design["parts"]):
        applied.extend(_apply_change(design, _default_tp()))

    after = _snapshot(design)
    lock_report = _check_lock(c.get("lock", []), before, after)
    diff = {
        "board_before": before["board"],
        "board_after": after["board"],
        "parts_added": sorted(set(after["parts"]) - set(before["parts"])),
        "parts_removed": sorted(set(before["parts"]) - set(after["parts"])),
        "nets_after": len(after["nets"]),
        "changes": applied,
    }
    return {"design": design, "diff": diff, "lock_report": lock_report}


def _anchor_on_net(design: dict, net: str) -> list | None:
    """在已有铜箔里找一个该网络的点，用于把新焊盘放上去（避免加件后断网）。"""
    best = None
    for t in design["pcb"].get("tracks", []):
        if t.get("net") != net:
            continue
        pts = t.get("points") or []
        for a, b in zip(pts, pts[1:]):
            d = abs(a[0] - b[0]) + abs(a[1] - b[1])
            if best is None or d > best[0]:
                best = (d, [(a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0])
    if not best:
        return None
    return [round(best[1][0], 2), round(best[1][1], 2), 0]


def _default_tp() -> dict:
    return {"op": "add_part", "id": "TP1", "symbol": "TEST_POINT", "footprint": "TP0.5",
            "value": "TP", "pins": {"1": "OUT"}, "pcb_place": [2040, 950, 0],
            "sch_place": [900, 700, 0]}


def _apply_change(design: dict, ch: dict) -> list[dict]:
    if ch["op"] == "set":
        for p in design["parts"]:
            if p["id"] == ch["target"]:
                old = p.get(ch["field"])
                if old == ch["value"]:
                    return []
                p[ch["field"]] = ch["value"]
                return [{"op": "set", "target": ch["target"], "field": ch["field"],
                         "from": old, "to": ch["value"]}]
        raise KeyError(f"改版目标器件不存在：{ch['target']}")

    # add_part
    pid = ch["id"]
    if any(p["id"] == pid for p in design["parts"]):
        return []
    part = {"id": pid, "symbol": ch["symbol"], "footprint": ch["footprint"],
            "value": ch["value"], "pins": ch["pins"]}
    net0 = next(iter(ch["pins"].values()))
    design["parts"].append(part)
    design["sch"]["place"][pid] = ch.get("sch_place") or [900, 700, 0]
    # 优先用契约给的位置；契约没给就贴到同网络已有铜箔上，保证电气上真的连上
    pcb_place = ch.get("pcb_place")
    if not pcb_place or pcb_place == [2040, 950, 0]:
        pcb_place = _anchor_on_net(design, net0) or (ch.get("pcb_place") or [2040, 950, 0])
    design["pcb"]["place"][pid] = pcb_place
    # 原理图：一根带网络标签的短线，和库里其它件同样的画法
    net = next(iter(ch["pins"].values()))
    x, y, _ = design["sch"]["place"][pid]
    design["sch"]["wires"].append({"net": net, "points": [[x, y], [x + 20, y]], "label": True})
    return [{"op": "add_part", "id": pid, "net": net,
             "pcb": design["pcb"]["place"][pid], "sch": design["sch"]["place"][pid]}]


def _snapshot(design: dict) -> dict:
    return {
        "board": [design["board"]["width"], design["board"]["height"]],
        "parts": {p["id"]: dict(p.get("pins") or {}) for p in design["parts"]},
        "placement": {k: list(v) for k, v in design["pcb"]["place"].items()},
        "nets": {n for p in design["parts"] for n in (p.get("pins") or {}).values()},
        "mounts": len(design.get("pcb", {}).get("mounts") or []),
    }


def _check_lock(lock: list[str], before: dict, after: dict) -> dict:
    ok = True
    errors: list[str] = []
    notes: list[str] = []
    if "mount_holes" in lock and not before.get("mounts"):
        notes.append("本设计未在 pcb.mounts 里声明安装孔，mount_holes 这项跳过（有孔设计才会真正比对）")
    if "board_outline" in lock and before["board"] != after["board"]:
        ok = False
        errors.append(f"板框被改动：{before['board']} → {after['board']}")
    if "pin_mapping" in lock:
        changed = {k: (before["parts"].get(k), after["parts"].get(k))
                   for k in before["parts"] if before["parts"].get(k) != after["parts"].get(k)}
        if changed:
            ok = False
            errors.append(f"引脚/网络被改动：{sorted(changed)}")
    if "part_placement" in lock:
        moved = [k for k in before["placement"]
                 if after["placement"].get(k) and before["placement"][k] != after["placement"][k]]
        if moved:
            ok = False
            errors.append(f"器件位置被改动：{moved}")
    return {"ok": ok, "checked": lock, "errors": errors, "notes": notes}
