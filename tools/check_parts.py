"""只读比对定时灯 A、B 的手册摘录、设计文件与原生图板。仅需 Python 标准库。"""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def native(path, wanted):
    """只识别仓库中单页单板的记录结构，保留焊盘重复次数。"""
    chips, footprints, components = {}, {}, {}
    names, nets = defaultdict(dict), defaultdict(list)
    doc = uid = None
    for row in path.read_text(encoding="utf-8-sig").splitlines():
        header, sep, body = row.partition("||")
        if not sep or not body.startswith("{"):
            continue
        head = json.loads(header)
        kind = head["type"]
        if kind not in {"DOCHEAD", "META", "COMPONENT", "ATTR", "PAD_NET"}:
            continue
        data = json.loads(body.removesuffix("|"))
        if kind == "DOCHEAD":
            doc, uid = data["docType"], data["uuid"]
        elif kind == "META" and doc in {"DEVICE", "FOOTPRINT"}:
            table = chips if doc == "DEVICE" else footprints
            require(uid not in table, "设备或封装元数据重复")
            table[uid] = data
        elif doc in {"PCB", "SCH_PAGE"}:
            if kind == "COMPONENT":
                require(head["id"] not in components, "元件内部编号重复")
                components[head["id"]] = data
            elif kind == "ATTR" and data["key"] in {"Designator", "Device", "Footprint", "Name", "Value"}:
                attrs = names[data["parentId"]]
                require(data["key"] not in attrs, "元件属性重复")
                attrs[data["key"]] = data["value"]
            elif kind == "PAD_NET":
                _, parent, number, _ = json.loads(head["id"])
                nets[parent].append((number, data["padNet"]))

    result = {}
    for parent, attr in names.items():
        ref = attr.get("Designator")
        if ref not in wanted:
            continue
        require(ref not in result, f"{ref} 位号重复")
        item = components[parent]
        meta = chips[attr["Device"]]
        props = meta["attributes"]
        chip = props.get("Manufacturer Part")
        value = chip or props["Value"]
        if not chip:
            for label in (attr.get("Value"), attr.get("Name"), props.get("Name")):
                require(label in (None, value), f"{ref} 阻容标注与元件属性不一致")
        elif path.suffix == ".esch2":
            require(item["partId"] == chip + ".1", f"{ref} 原理图符号异常")
        package = footprints[attr.get("Footprint") or props["Footprint"]]["title"]
        result[ref] = dict(value=value, kind=meta["title"], package=package, nets=nets[parent])
    require(set(result) == set(wanted), f"{path.name} 缺少位号 {sorted(set(wanted) - result.keys())}")
    return result


def load_case(name, spec):
    folder = ROOT / "cases" / name
    refs = spec["project"]["pins"]
    design = read(folder / "design.json")
    parts = {p["id"]: p for p in design["parts"]}
    require(len(parts) == len(design["parts"]), "设计文件位号重复")
    return {
        "parts": parts,
        "target": read(folder / "contract.json")["contract"]["frequency_hz"],
        "design_hz": design["frequency_hz"],
        "pcb": native(folder / "out/pcb/PCB1.epcb2", refs),
        "sch": native(folder / "out/sch/Schematic1/P1.esch2", refs),
    }


def timing(ra, rb, c):
    """式 (4) 近似频率与式 (6) 输出波形的高电平占比。"""
    require(min(ra, rb, c) > 0, "阻容值应为正数")
    return 1.44 / ((ra + 2 * rb) * c), (ra + rb) / (ra + 2 * rb)


def check(name, case, spec):
    rules = spec["project"]
    profile = rules["cases"][name]
    expected = {rules["timer"]: spec["part"], **rules["fixed_values"], "C5": profile["C5"]}
    require(set(expected) == set(rules["pins"]), "阻容或引脚规则不完整")
    lo, hi = spec["operating_conditions"]["supply_v"]
    vmin, vmax = rules["supply_assumption_v"]
    require(lo <= vmin <= vmax <= hi, "假设电压超出推荐工作范围")
    require(profile["target_hz"] == case["target"] == case["design_hz"] > 0, "目标频率不一致")
    for ref, value in expected.items():
        part = case["parts"][ref]
        pins = rules["pins"][ref]
        require(part["pins"] == pins, f"{ref} 设计引脚与规则不符")
        require(part["value"] == value, f"{ref} 设计值应为 {value}")
        kind = spec["part"] if ref == rules["timer"] else {"R": "RES", "C": "CAP"}[ref[0]]
        require(part.get("ic", part.get("symbol")) == kind, f"{ref} 类型或型号不符")
        sch, pcb = case["sch"][ref], case["pcb"][ref]
        require(sch["kind"] == pcb["kind"] == kind, f"{ref} 图板器件类型或型号不符")
        require(sch["value"] == pcb["value"] == value, f"{ref} 图板器件值应为 {value}")
        require(sch["package"] == pcb["package"], f"{ref} 图板封装不一致")
        if ref == rules["timer"]:
            require(pcb["package"].startswith(spec["package"] + "_"), f"{ref} 封装不符")
        require(Counter(pcb["nets"]) == Counter(pins.items()), f"{ref} PCB 焊盘编号、数量或网络异常")

    # 额外负载改变定时电流，不能继续套用无稳态电路近似式。
    for ref, part in case["parts"].items():
        if ref not in expected:
            require(not (set(part["pins"].values()) & {"THRS", "DISCH", "CTRL"}), f"{ref} 额外接入定时节点")
    refs = rules["timing_refs"]
    def quantity(role, suffix, scale):
        value = case["sch"][refs[role]]["value"]
        require(re.fullmatch(r"\d+(?:\.\d+)?" + suffix, value), f"{role} 单位不受支持")
        return float(value.removesuffix(suffix)) * scale

    hz, high = timing(quantity("RA", "k", 1000), quantity("RB", "k", 1000), quantity("C", "uF", 1e-6))
    error = abs(hz / case["target"] - 1) * 100
    require(hz < spec["timing"]["below_hz"], "超出本近似式适用范围")
    require(error <= rules["allowed_error_percent"], f"偏差超限 {error:.2f}%")
    return hz, high, error


def negative_tests(case, spec):
    bad = []
    for key, change in [
        ("原生焊盘重复", lambda d: d["pcb"]["U3"]["nets"].append(("1", "GND"))),
        ("定时网络改变", lambda d: d["parts"]["U3"]["pins"].update({"2": "GND"})),
        ("误换定时芯片", lambda d: d["sch"]["U3"].update(kind="NE555")),
        ("封装不一致", lambda d: d["pcb"]["U3"].update(package="TSSOP-14")),
        ("电容不一致", lambda d: d["pcb"]["C5"].update(value="10uF")),
        ("旁路值改变", lambda d: d["parts"]["C3"].update(value="1nF")),
        ("误接定时节点", lambda d: d["parts"]["R7"]["pins"].update({"1": "THRS"})),
        ("目标不匹配", lambda d: d.update(target=2)),
    ]:
        altered = deepcopy(case)
        change(altered)
        try:
            check("A", altered, spec)
        except ValueError:
            continue
        bad.append(key)
    require(not bad, "漏检 " + "、".join(bad))
    print("8 项内存反例均被拒绝，未改写原工程。")


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--self-test", action="store_true", help="在内存中构造异常并核对拒绝结果")
    options = args.parse_args()
    spec = read(ROOT / "docs/parts/tlc555.json")
    for key in ("A", "B"):
        data = load_case(key, spec)
        hz, high, error = check(key, data, spec)
        print(f"{key} · U3 与 6 个阻容核对通过，标称 {hz:.3f} Hz，高电平 {high:.1%}，偏差 {error:.2f}%")
        if options.self_test and key == "A":
            negative_tests(data, spec)
    for note in spec["project"]["review"]:
        print("待复核 · " + note)


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, TypeError, ValueError, IndexError) as exc:
        sys.exit(f"拒绝通过 · {exc}")
