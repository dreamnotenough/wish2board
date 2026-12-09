"""生成案例 L：多通道 555 独立闪烁/调光板（每通道独立网络，互不串扰）。

用法：python tools/experimental/make_l_case.py --channels 3 --out cases/L/design.json
每通道一组：NE555 振荡 + 2N7002 低边驱动 + 指示 LED + XH2.54 输出座。
"""
import argparse, json, pathlib

U_PINS = {"1": "GND", "2": "TH{i}", "3": "OUT{i}", "4": "VBAT", "5": "CT{i}",
          "6": "TH{i}", "7": "DI{i}", "8": "VBAT"}


def channel(i, base):
    return [
        {"id": f"U{i}", "ic": "NE555", "value": "NE555",
         "pins": {k: v.format(i=i) for k, v in U_PINS.items()}},
        {"id": f"R{i}a", "symbol": "RES", "footprint": "R0603", "value": "100k",
         "pins": {"1": "VBAT", "2": f"DI{i}"}},
        {"id": f"R{i}b", "symbol": "RES", "footprint": "R0603", "value": "100k",
         "pins": {"1": f"DI{i}", "2": f"TH{i}"}},
        {"id": f"C{i}a", "symbol": "CAP", "footprint": "C0603", "value": "4.7uF",
         "pins": {"1": f"TH{i}", "2": "GND"}},
        {"id": f"C{i}b", "symbol": "CAP", "footprint": "C0603", "value": "100nF",
         "pins": {"1": f"CT{i}", "2": "GND"}},
        {"id": f"R{i}c", "symbol": "RES", "footprint": "R0603", "value": "47k",
         "pins": {"1": f"OUT{i}", "2": f"GA{i}"}},
        {"id": f"C{i}c", "symbol": "CAP", "footprint": "C0603", "value": "10uF",
         "pins": {"1": f"GA{i}", "2": "GND"}},
        {"id": f"Q{i}", "ic": "2N7002", "value": "2N7002",
         "pins": {"1": f"GA{i}", "2": "GND", "3": f"LK{i}"}},
        {"id": f"R{i}d", "symbol": "RES", "footprint": "R0603", "value": "220R",
         "pins": {"1": "VBAT", "2": f"LA{i}"}},
        {"id": f"D{i}", "symbol": "LED", "footprint": "LED0603", "value": "LED-R",
         "pins": {"1": f"LA{i}", "2": f"LK{i}"}},
        {"id": f"J{i+1}", "ic": "XH2.54-2PIN-直针", "value": "XH2.54-2P",
         "pins": {"1": "VBAT", "2": f"LK{i}"}},
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--channels", type=int, default=3)
    ap.add_argument("--out", default="cases/L/design.json")
    ap.add_argument("--cols", type=int, default=3)
    a = ap.parse_args()
    # J1 直接复用案例 A 的内联符号/封装定义（自绘 6 焊盘 USB-C 取电座）
    a_design = json.loads(pathlib.Path("cases/A/design.json").read_text(encoding="utf-8"))
    j1 = next(x for x in a_design["parts"] if x["id"] == "J1")
    j1 = json.loads(json.dumps(j1))
    # 本板不做 PD/快充，CC1/CC2 悬空（不生成单脚网络，避免布线器报失败）
    j1["pins"] = {"A4B9": "VBUS", "B4A9": "VBUS", "A1B12": "GND", "B1A12": "GND",
                  "A5": "NC", "B5": "NC"}
    parts = [j1,
             {"id": "C0", "symbol": "CAP", "footprint": "C0603", "value": "10uF",
              "pins": {"1": "VBUS", "2": "GND"}}]
    for i in range(1, a.channels + 1):
        parts += channel(i, i)
    # VBUS 直供 VBAT（本板 5V 单电源，不充电）
    parts.append({"id": "R0", "symbol": "RES", "footprint": "R0603", "value": "0R",
                  "pins": {"1": "VBUS", "2": "VBAT"}})
    # 自动布局：J1/C0 在左上；每个通道一组 4 列 × 3 行，横向排开
    sch_place, pcb_place = {}, {}
    sch_place["J1"] = [130, 230, 0]; pcb_place["J1"] = [420, 1620, 0]
    sch_place["C0"] = [130, 120, 0]; pcb_place["C0"] = [420, 1400, 0]
    sch_place["R0"] = [130, 340, 0]; pcb_place["R0"] = [420, 1800, 0]
    for i in range(1, a.channels + 1):
        base_x = 700 + (i - 1) * 1000
        cols = a.cols
        col_i, row_i = (i - 1) % cols, (i - 1) // cols
        pcb_x = 640 + col_i * 1860
        row_base = 900 + row_i * 1050
        ids = [f"U{i}", f"R{i}a", f"R{i}b", f"C{i}a", f"C{i}b",
               f"R{i}c", f"C{i}c", f"Q{i}", f"R{i}d", f"D{i}", f"J{i+1}"]
        for k, pid in enumerate(ids):
            col, row = k % 4, k // 4
            sch_place[pid] = [base_x + col * 270, 640 + row * 210, 0]
        # PCB：U 居中，RC 计时件在上排，器件按「上排-中排-下排」分区
        cx, cy = pcb_x + 520, row_base
        offs = {
            f"R{i}a": (-380, 540), f"R{i}b": (-100, 540), f"C{i}a": (180, 540),
            f"C{i}b": (460, 540), f"C{i}c": (-380, -260), f"R{i}c": (-100, -260),
            f"Q{i}": (180, -260), f"R{i}d": (460, -260), f"D{i}": (740, -260),
            f"J{i+1}": (700, 420),
        }
        pcb_place[f"U{i}"] = [cx, cy, 0]
        for pid, (ox, oy) in offs.items():
            pcb_place[pid] = [cx + ox, cy + oy, 0]
    # 收框：按器件包围盒 + 300 mil 边距，并把所有件平移到左下角对齐
    xs = [v[0] for v in pcb_place.values()]; ys = [v[1] for v in pcb_place.values()]
    dx, dy = 300 - min(xs), 300 - min(ys)
    for k in pcb_place:
        pcb_place[k][0] += dx; pcb_place[k][1] += dy
    width = max(xs) - min(xs) + 600
    height = max(ys) - min(ys) + 600
    d = {"name": f"L-{a.channels}ch-555", "sheet": {"schematic": "Schematic1", "name": "P1"},
         "powers": {"VBUS": "up", "VBAT": "up", "GND": "down"},
         "board": {"width": width, "height": height, "layers": 2},
         "parts": parts,
         "sch": {"place": sch_place, "wires": [], "flags": []},
         "pcb": {"mode": "placed-only", "place": pcb_place},
         "frequency_hz": 1.0}
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(a.out).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print("parts", len(parts), "->", a.out)


if __name__ == "__main__":
    main()
