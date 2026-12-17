"""自检：不联网、不开客户端，跑契约校验 / 拒单规则 / lock 比对三类断言。

    python agent/selftest.py

目的是让「判定逻辑」本身可回归——改了规则先跑它，再跑三个案例。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import compose
import contract
import power
import swap

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[1]
CASES = 0
FAILS: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    global CASES
    CASES += 1
    if cond:
        print(f"  ok   {name}")
    else:
        print(f"  FAIL {name} {detail}")
        FAILS.append(name)


def good_contract(**over) -> dict:
    base = {"name": "t", "blocks": ["usb-c-sink", "li-charger", "timer-555", "led-driver"],
            "frequency_hz": 1.0, "max_size_mm": [60, 40], "budget_cny": 20, "layers": 2}
    base.update(over)
    return contract.normalize(base)


def test_contract() -> None:
    print("[契约校验]")
    check("合格契约无错误", contract.validate(good_contract()) == [])
    check("功能块混入对象时返回错误", bool(contract.validate(good_contract(blocks=[{"id": "timer-555"}]))))
    check("重复块仍被拒绝", bool(contract.validate(good_contract(blocks=["timer-555", "timer-555"]))))

    bad = good_contract()
    bad["surprise"] = 1
    check("多余字段被拒", any("不认识的字段" in e for e in contract.validate(bad)))

    check("缺 blocks 被拒", any("缺少必填字段 blocks" in e for e in contract.validate({"name": "x"})))
    check("空 blocks 被拒", any("不能为空" in e for e in contract.validate(good_contract(blocks=[]))))
    check("层数 3 被拒", any("layers" in e for e in contract.validate(good_contract(layers=3))))
    check("尺寸非两元被拒", any("max_size_mm" in e for e in contract.validate(good_contract(max_size_mm=[1]))))
    check("非法 lock 被拒", any("lock" in e for e in contract.validate(good_contract(lock=["everything"]))))
    check("非法 change op 被拒",
          any("op" in e for e in contract.validate(good_contract(changes=[{"op": "delete"}]))))


def test_feasible() -> None:
    print("[拒单规则]")
    ok = compose.check_feasible(good_contract())
    check("标准愿望可行", ok["ok"] and not ok["reasons"])

    c = compose.check_feasible(good_contract(blocks=["pd-sink"]))
    codes = {r["code"] for r in c["reasons"]}
    check("PD 块被拒", "NOT_IMPLEMENTED" in codes, str(codes))
    check("单条理由也给替代方案", len(c["alternatives"]) >= 1, str(c["alternatives"]))

    # 案例 C 那种「多条件同时不满足」要给够三条可执行的替代
    multi = compose.check_feasible(good_contract(blocks=["pd-sink", "dc-dc"], layers=3, budget_cny=5))
    check("多条件不满足给 3 条替代", len(multi["alternatives"]) == 3, str(multi["alternatives"]))

    check("3 层被拒", "LAYERS" in {r["code"] for r in compose.check_feasible(good_contract(layers=3))["reasons"]})
    check("预算 5 元被拒", "BUDGET" in {r["code"] for r in compose.check_feasible(good_contract(budget_cny=5))["reasons"]})
    check("板框 30x20 被拒", "SIZE" in {r["code"] for r in compose.check_feasible(good_contract(max_size_mm=[30, 20]))["reasons"]})
    check("20Hz 被拒", "FREQUENCY" in {r["code"] for r in compose.check_feasible(good_contract(frequency_hz=20))["reasons"]})


    for key,opts in [
        ("非常规改版",dict(changes=[dict(op="add_part",id="U9")])),
        ("不能混入独立驱动板",dict(blocks=good_contract()["blocks"]+["motor-driver-tb6612"])),
        ("不能把常亮当呼吸",dict(outputs=[dict(id="D3",behavior="steady")])),
        ("板宽不足",dict(max_size_mm=[44.44,28]))]:
        check(key,not compose.check_feasible(good_contract(**opts))["ok"])
    check("拒绝布尔预算",bool(contract.validate(good_contract(budget_cny=True))))
    check("拒绝非有限数",bool(contract.validate(good_contract(frequency_hz=float("inf")))))
    check("刚好放下",compose.check_feasible(good_contract(max_size_mm=[44.45,27.94]))["ok"])


def test_compose() -> None:
    print("[组合与频率换算]")
    base = json.loads(compose.BASE_DESIGN.read_text(encoding="utf-8"))

    r1 = compose.compose(good_contract(frequency_hz=1.0), base)
    c5 = next(p for p in r1["design"]["parts"] if p["id"] == "C5")
    check("1 Hz → 4.7uF", c5["value"] == "4.7uF", c5["value"])

    r2 = compose.compose(good_contract(frequency_hz=0.5), base)
    c5 = next(p for p in r2["design"]["parts"] if p["id"] == "C5")
    check("0.5 Hz → 10uF", c5["value"] == "10uF", c5["value"])
    check("改频率不动板框", r2["diff"]["board_before"] == r2["diff"]["board_after"])

    r3 = compose.compose(good_contract(blocks=good_contract()["blocks"] + ["test-point"],
                                       changes=[{"op": "add_part", "id": "TP1", "symbol": "TEST_POINT",
                                                 "footprint": "TP0.5", "value": "TP", "pins": {"1": "OUT"}}]), base)
    ids = [p["id"] for p in r3["design"]["parts"]]
    check("加测试点成功", "TP1" in ids)
    tp = r3["design"]["pcb"]["place"]["TP1"]
    check("测试点中心与 OUT 走线端点重合",
          any(list(pt)==tp[:2] for t in r3["design"]["pcb"]["tracks"]
              if t["net"]=="OUT" for pt in t["points"]))


def test_lock() -> None:
    print("[lock 比对]")
    base = json.loads(compose.BASE_DESIGN.read_text(encoding="utf-8"))
    moved = json.loads(json.dumps(base))
    moved["pcb"]["place"]["C5"] = [10, 10, 0]
    before = compose._snapshot(base)
    after = compose._snapshot(moved)
    rep = compose._check_lock(["part_placement"], before, after)
    check("器件被挪 → lock 失败", rep["ok"] is False and rep["errors"])

    base_holes = dict(before,mounts=[[10,10,3]])
    moved_holes = dict(before,mounts=[[10,11,3]])
    check("等数量安装孔被移动",not compose._check_lock(["mount_holes"],base_holes,moved_holes)["ok"])
    check("已有器件被删除",not compose._check_lock(["part_placement"],before,dict(before,placement={}))["ok"])
    resized = json.loads(json.dumps(base))
    resized["board"]["width"] += 100
    rep2 = compose._check_lock(["board_outline"], before, compose._snapshot(resized))
    check("板框被改 → lock 失败", rep2["ok"] is False)
    check("mount_holes 无孔时标注跳过",
          any("跳过" in n for n in compose._check_lock(["mount_holes"], before, before)["notes"]))


def report_files_ok() -> None:
    root = Path(__file__).resolve().parents[1] / "cases"
    for case in ("A", "B"):
        rp = root / case / "report.json"
        ok = rp.exists()
        check(f"{case} 的真实 report.json 存在", ok)
        if ok:
            d = json.loads(rp.read_text(encoding="utf-8"))
            check(f"{case} report.status == ok", d.get("status") == "ok")
            check(f"{case} 客户端 DRC 记录在案", "drc_client" in d.get("steps", {}))
    rc = root / "C" / "refusal.json"
    check("C 的 refusal.json 存在", rc.exists())



def test_power() -> None:
    """电源与偏置核算：公式、量纲、超限判定三项都要能回归。"""
    print("电源核算")
    check("220R 解析成 220 欧", power.parse_value("220R") == 220)
    check("5.1k 解析成 5100 欧", power.parse_value("5.1k") == 5100)
    check("4.7uF 解析成 4.7e-6 法", abs((power.parse_value("4.7uF") or 0) - 4.7e-6) < 1e-12)
    check("100nF 解析成 1e-7 法", abs((power.parse_value("100nF") or 0) - 1e-7) < 1e-12)
    check("无法解析的字符串返回 None", power.parse_value("LED-R") is None)

    design = json.loads((ROOT / "examples/01-blink555/design.json").read_text(encoding="utf-8"))
    base = good_contract()
    r = power.check(design, base)
    check("基准设计电源核算全过", r["ok"], r["summary"])
    check("555 频率算出来接近 1 Hz",
          any(row["name"].startswith("555") and "1.0" in row["value"] or "1.02" in row["value"]
              for row in r["rows"]))
    check("记录 LED 电流在 3-15 mA",
          any(row["name"].startswith("LED 工作电流") and row["ok"] for row in r["rows"]))

    hot = json.loads(json.dumps(design))
    for q in hot["parts"]:
        if q["id"] == "R8":
            q["value"] = "22R"
    r2 = power.check(hot, base)
    check("R8 改 22R 会被判超限", not r2["ok"], r2["summary"])

    r3 = power.check(design, good_contract(frequency_hz=4.0))
    check("契约频率与 RC 对不上会拒", not r3["ok"], r3["summary"])


def test_swap() -> None:
    """换件：同封装同引脚可换、焊盘名不一致必须拒、网络变化要报出来。"""
    design = json.loads((ROOT / "cases" / "A" / "design.json").read_text(encoding="utf-8"))
    same = swap.plan(design, "U3", {"name": "ICM7555", "lcsc": "C18548", "package": "SOP-8",
                                    "pins": dict(next(p for p in design["parts"] if p["id"] == "U3")["pins"])})
    check("同封装同引脚判为可换", same["verdict"] == "allowed" and same["summary"]["changed"] == 0, str(same["blockers"]))
    diff = swap.plan(design, "U2", {"name": "X", "lcsc": "", "package": "ESOP-8",
                                    "pins": {"1": "GND", "2": "PROG", "3": "GND", "4": "VBUS",
                                             "5": "BAT", "6": "NC", "7": "NC", "8": "VBUS"}})
    check("焊盘名/引脚数对不上会拒", diff["verdict"] == "refused", str(diff["checks"]))
    remap = swap.plan(design, "U3", {"name": "ICM7555", "lcsc": "C18548", "package": "SOP-8",
                                     "pins": {**dict(next(p for p in design["parts"] if p["id"] == "U3")["pins"]), "3": "OUT2"}})
    check("换件导致网络变化会列出来", remap["verdict"] == "allowed" and remap["summary"]["changed"] == 1, str(remap["remap"]))


def test_layers() -> None:
    """四层板：判定放行、设计里带层数与内层平面；三层仍是拒单。"""
    four = good_contract(layers=4)
    res = compose.check_feasible(four)
    check("4 层契约判为可行", res["ok"], str(res["reasons"]))

    three = good_contract(layers=3)
    res3 = compose.check_feasible(three)
    check("3 层契约被拒", not res3["ok"] and any(r["code"] == "LAYERS" for r in res3["reasons"]), str(res3["reasons"]))

    built = compose.compose(four)
    board = built["design"]["board"]
    check("设计里 board.layers = 4", board.get("layers") == 4, str(board))
    planes = built["design"].get("power_planes") or []
    check("4 层带两块内层平面（GND@15 / VBAT@16）",
          [pl["layer"] for pl in planes] == [15, 16] and [pl["net"] for pl in planes] == ["GND", "VBAT"],
          str(planes))

    two = compose.compose(good_contract(layers=2))
    check("2 层设计里没有内层平面字段", "power_planes" not in two["design"], "power_planes 应该被移除")



def test_panel_merge():
    import panel

    facts = {"drc_local": {"errors": 0, "warnings": 2}, "power": {"rows": [{"item": "LED", "value": "5.7 mA", "limit": "3–15 mA", "ok": True}]}}
    results = [
        {"model": "m1", "ok": True, "review": {"ready_to_order": True, "weakest": "R8", "risks": [
            {"item": "R8 余量偏窄", "severity": "medium", "evidence": "drc_local.warnings", "suggestion": "重算"}]}},
        {"model": "m2", "ok": True, "review": {"ready_to_order": True, "weakest": "R8", "risks": [
            {"item": "R8 余量偏窄", "severity": "medium", "evidence": "drc_local.warnings", "suggestion": "重算"},
            {"item": "电源表为空", "severity": "low", "evidence": "power.rows.0.value", "suggestion": "补"}]}},
        {"model": "m3", "ok": False, "review": {}},
    ]
    merged = panel.merge(results, facts)
    assert merged["models_ok"] == 2, merged
    assert merged["order_verdict"] == "true"
    items = {r["item"]: r for r in merged["risks"]}
    assert "R8 余量偏窄" in items and len(items["R8 余量偏窄"]["sources"]) == 2  # 同一风险合并且记两个来源
    assert items["电源表为空"]["contradicted"] is True           # 说「空」但事实有值 → 判矛盾
    assert merged["contradicted"] == 1 and merged["unsupported"] == 0


def test_ir_diff():
    import ir

    a = ir.build_ir("A")
    b = ir.build_ir("B")
    assert a["case"] == "A" and len(a["components"]) >= 17, len(a["components"])
    d = ir.diff_ir(a, b)
    assert "TP1" in d["added"], d["added"]                     # 案例 B 只多一个测试点
    assert not d["removed"], d["removed"]
    c5 = next(c for c in d["changed"] if c["ref"] == "C5")
    assert c5["value"] == ["4.7uF", "10uF"], c5                # 电容从 4.7 改 10
    assert "TP1.1" in d["nets"]["changed"]["OUT"]["now"]        # OUT 网络多了测试点
    assert d["same_board_size"] is True                         # 板框没动，锁项成立


def main() -> int:
    test_contract()
    test_feasible()
    test_compose()
    test_lock()
    test_power()
    test_layers()
    test_swap()
    test_panel_merge()
    test_ir_diff()
    report_files_ok()
    print(f"\n{CASES - len(FAILS)}/{CASES} 通过")
    return 0 if not FAILS else 1


if __name__ == "__main__":
    sys.exit(main())
