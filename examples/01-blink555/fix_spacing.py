"""把客户端自动布线的铜落成显式 pcb.tracks/vias，并修掉 6 mil 复核的 7 处间距。

用法：
  python copper_from_epcb2.py <out目录>/pcb/PCB1.epcb2 > copper.json   # 第一步（见同目录脚本）
  python fix_spacing.py design.json copper.json design.json             # 第二步

三处改动（其余 151 段铜原样保留）：
  1. THRS 走线 99/100 下移 6 mil，让开 GND 平行线（原 4.6 mil → 10.6 mil）
  2. VBUS 主干 139 拆成 4 段绕行 8 mil，让开 CC1 走廊（原 4.4 mil → 12.2 mil）
  3. GND 过孔 #3 与它两端走线下移 6 mil，让开 NE555 第 2 脚焊盘（原 2.1 mil → 8.1 mil）
"""
import json, sys

def main(design_path, copper_path, out_path):
    d = json.load(open(design_path, encoding="utf-8"))
    c = json.load(open(copper_path, encoding="utf-8"))
    d["pcb"]["tracks"] = c["tracks"]
    d["pcb"]["vias"] = c["vias"]
    d["pcb"]["mode"] = "routed"
    tr, vs = d["pcb"]["tracks"], d["pcb"]["vias"]

    tr[99]["points"] = [[1364.55, 780.98], [1111.46, 787.0]]
    tr[100]["points"] = [[1111.46, 787.0], [1062.44, 830.0]]

    base = tr[139]
    jog = [(669.45, 539.18), (545.0, 539.18), (545.0, 547.0), (273.0, 547.0), (265.33, 539.18)]
    tr[139:140] = [{"net": base["net"], "layer": base["layer"], "width": base["width"],
                    "points": [list(jog[i]), list(jog[i + 1])]} for i in range(len(jog) - 1)]

    old, new = (1395.45, 462.59), (1395.45, 468.59)
    vs[3]["at"] = [new[0], new[1]]
    for i in (67, 87):
        tr[i]["points"] = [[new[0], new[1]] if (abs(x - old[0]) < 0.6 and abs(y - old[1]) < 0.6)
                           else [x, y] for x, y in tr[i]["points"]]
    json.dump(d, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"tracks={len(tr)} vias={len(vs)} → {out_path}")

if __name__ == "__main__":
    main(*sys.argv[1:4])
