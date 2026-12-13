"""电源与偏置核算：确定性公式，不调模型、不开客户端。

为什么要有这一层：网表一致 + DRC 通过，只能说明「连对了、间距够」，
不能说明「这组阻容值工作点合理」。评审最常问的也是「为什么是 220Ω / 2k / 100k」。
把这些计算从聊天里搬到代码里，报告里就能逐条列出算式与裕量，换模型也不会变。

所有系数都来自器件手册的典型值，写在 CHECKS 的 note 里，便于复核。
"""

from __future__ import annotations

import re
from typing import Any

# ---- 器件与工况常数（可核对：docs/design-notes.md 里有出处） ----
VBAT = 3.7          # 单节锂电标称
VF_LED = 2.0        # 红色 0603 LED 正向压降典型值
VDS_ON = 0.05       # 2N7002 在 Vgs≈2.5V / 8mA 下的导通压降
VBAT_MIN = 3.3      # 锂电放电截止附近，用最坏情况核 LED 电流
R_DERATE = 0.5      # 0603 电阻 0.1W，按 50% 降额
P_0603 = 0.1
TP4056_K = 1200.0   # TP4056: Ibat(mA) = 1200 / Rprog(kΩ)
V_PROG = 1.2        # PROG 引脚恒压
I_CHG_MAX = 1000.0  # TP4056 上限
I_CHG_MIN = 100.0
FREQ_TOL = 0.08     # 555 频率容差（E6 电容 + 5% 电阻的粗算）


def parse_value(text: Any) -> float | None:
    """把 '220R' / '5.1k' / '4.7uF' / '100nF' / '2k' 解析成 SI 数值（Ω / F 由调用方解释）。"""
    if text is None:
        return None
    s = str(text).strip().replace(" ", "")
    m = re.fullmatch(r"([0-9]*\.?[0-9]+)\s*([pnuµmkKMGR]?)[A-Za-zΩ约]*", s)
    if not m:
        return None
    num = float(m.group(1))
    unit = m.group(2)
    mult = {"p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6, "m": 1e-3,
            "": 1.0, "R": 1.0, "k": 1e3, "K": 1e3, "M": 1e6, "G": 1e9}.get(unit)
    return None if mult is None else num * mult


def _part(design: dict, pid: str) -> dict | None:
    for p in design.get("parts", []):
        if p.get("id") == pid:
            return p
    return None


def _row(name: str, value: str, limit: str, ok: bool, note: str) -> dict:
    return {"name": name, "value": value, "limit": limit, "ok": ok, "note": note}


def check(design: dict, contract: dict) -> dict:
    """返回 {ok, rows[], summary, inputs{}}；rows 就是报告里那张表。"""
    rows: list[dict] = []

    r8 = parse_value((_part(design, "R8") or {}).get("value"))
    r5 = parse_value((_part(design, "R5") or {}).get("value"))
    r6 = parse_value((_part(design, "R6") or {}).get("value"))
    c5 = parse_value((_part(design, "C5") or {}).get("value"))
    r3 = parse_value((_part(design, "R3") or {}).get("value"))

    # 1) LED 限流与电阻功耗：低端估算电流，满电估算电阻功耗
    if r8:
        i_led = (VBAT_MIN - VF_LED - VDS_ON) / r8
        p_r8 = (4.2 - VF_LED - VDS_ON) ** 2 / r8
        rows.append(_row(
            "LED 工作电流",
            f"{i_led * 1000:.1f} mA（R8={r8:g}Ω，{VBAT_MIN}V 估算）",
            "3–15 mA", 0.003 <= i_led <= 0.015,
            f"I=(Vbat−Vf−Vds)/R=({VBAT_MIN}−{VF_LED}−{VDS_ON})/{r8:g}"))
        rows.append(_row(
            "R8 功耗",
            f"{p_r8 * 1000:.1f} mW",
            f"≤{P_0603 * R_DERATE * 1000:.0f} mW（0603 0.1W 的 50% 降额）",
            p_r8 <= P_0603 * R_DERATE, "按满电 4.2V、典型 LED 正向压降估算 P=I²R"))
    else:
        rows.append(_row("LED 限流电阻", "未找到 R8", "必须存在", False, "缺件"))

    timer = _part(design,"U3") or {}
    pins = timer.get("pins",{})
    valid = timer.get("ic")=="TLC555CDR" and all(pins.get(i)==n for i,n in {"1":"GND","4":"VBAT","8":"VBAT"}.items())
    for ref,val in [("C3","100nF"),("C7","10uF")]:
        cap = _part(design,ref) or {}
        valid &= cap.get("value")==val and set(cap.get("pins",{}).values())=={"VBAT","GND"}
    rows.append(_row("定时器电源",timer.get("ic","未知"),"单节锂电 3.3–4.2 V",valid,"TLC555C 供电范围 2–15 V，核对复位、供电与 C3、C7 去耦"))
    # 2) 555 定时频率：设计值 vs 契约值
    if r5 and r6 and c5 and c5 > 0:
        f_calc = 1.44 / ((r5 + 2 * r6) * c5)
        f_req = float(contract.get("frequency_hz") or 0) or None
        if f_req:
            err = abs(f_calc - f_req) / f_req
            rows.append(_row(
                "555 振荡频率",
                f"{f_calc:.3f} Hz（R5={r5 / 1e3:g}k, R6={r6 / 1e3:g}k, C5={c5 * 1e6:g}µF）",
                f"契约 {f_req:g} Hz，偏差 ≤{FREQ_TOL * 100:.0f}%", err <= FREQ_TOL,
                "f=1.44/((R5+2R6)·C5)"))
        else:
            rows.append(_row("555 振荡频率", f"{f_calc:.3f} Hz", "契约未写频率，仅记录",
                             True, "f=1.44/((R5+2R6)·C5)"))
    else:
        rows.append(_row("555 定时参数", "R5/R6/C5 不全", "必须存在", False, "缺件"))

    # 3) 充电电流：TP4056 PROG 电阻
    if r3:
        i_chg = TP4056_K / (r3 / 1e3)
        rows.append(_row(
            "充电电流",
            f"{i_chg:.0f} mA（R3={r3 / 1e3:g}kΩ）",
            f"{I_CHG_MIN:.0f}–{I_CHG_MAX:.0f} mA", I_CHG_MIN <= i_chg <= I_CHG_MAX,
            "Ibat(mA)=1200/Rprog(kΩ)"))
        p_r3 = V_PROG ** 2 / r3
        rows.append(_row("R3 功耗", f"{p_r3 * 1000:.2f} mW",
                         f"≤{P_0603 * R_DERATE * 1000:.0f} mW", p_r3 <= P_0603 * R_DERATE,
                         "P=Vprog²/R，Vprog≈1.2V"))
    else:
        rows.append(_row("充电电流", "未找到 R3", "必须存在", False, "缺件"))

    # 4) 去耦：VBUS / VBAT 各要有一颗 ≥1µF，控制脚要有一颗百 nF 级
    caps = [p for p in design.get("parts", []) if p.get("symbol") == "CAP"]
    def cap_on(net: str) -> float:
        best = 0.0
        for p in caps:
            pins = p.get("pins") or {}
            if net in pins.values():
                best = max(best, parse_value(p.get("value")) or 0.0)
        return best
    vbus, vbat, ctrl = cap_on("VBUS"), cap_on("VBAT"), cap_on("CTRL")
    rows.append(_row("VBUS 去耦", f"{vbus * 1e6:.1f} µF", "至少 1 µF", vbus >= 1e-6, "C1"))
    rows.append(_row("VBAT 去耦", f"{vbat * 1e6:.1f} µF", "至少 1 µF", vbat >= 1e-6, "C2"))
    rows.append(_row("CTRL 去耦", f"{ctrl * 1e9:.0f} nF", "至少 100 nF", ctrl >= 100e-9, "C4"))

    # 5) 电流预算（信息项，不判定）
    i_led_typ = (VBAT - VF_LED - VDS_ON) / r8 if r8 else 0.0
    i_total = i_led_typ + 0.003 + 0.001   # + 555 静态 + TP4056 静态
    rows.append(_row("整板电流预算", f"{i_total * 1000:.1f} mA（LED+555+充电芯片静态）",
                     "参考：500 mAh 电池约 "
                     f"{500 / (i_total * 1000) if i_total else 0:.0f} h",
                     True, "信息项，不参与判定"))

    ok = all(r["ok"] for r in rows if "信息项" not in r["note"])
    bad = [r["name"] for r in rows if not r["ok"]]
    return {
        "ok": ok,
        "rows": rows,
        "summary": "全部在规格内" if ok else f"有 {len(bad)} 项超限：{'、'.join(bad)}",
        "inputs": {"VBAT": VBAT, "VF_LED": VF_LED, "VDS_ON": VDS_ON,
                   "R8": r8, "R5": r5, "R6": r6, "C5": c5, "R3": r3},
    }


def main() -> int:
    import argparse
    import json
    p = argparse.ArgumentParser(description="对 design.json 做电源与偏置核算")
    p.add_argument("design")
    p.add_argument("--contract", default=None)
    a = p.parse_args()
    d = json.loads(open(a.design, encoding="utf-8").read())
    c = json.loads(open(a.contract, encoding="utf-8").read()) if a.contract else {}
    if isinstance(c.get("contract"), dict):
        c = c["contract"]
    r = check(d, c)
    for row in r["rows"]:
        flag = "OK  " if row["ok"] else "FAIL"
        print(f"{flag} {row['name']}: {row['value']}  限值 {row['limit']}")
        print(f"     依据 {row['note']}")
    print("结论:", r["summary"])
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
