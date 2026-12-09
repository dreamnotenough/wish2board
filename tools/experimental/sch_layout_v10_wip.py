# -*- coding: utf-8 -*-
import json, sys, pathlib
PLACE = {
    "J1": (600, 2000, 0), "R1": (800, 1810, 0), "R2": (800, 1900, 0),
    "C1": (800, 2080, 0), "U2": (1250, 1950, 0), "R3": (1400, 1790, 0),
    "C2": (1500, 1730, 0), "J2": (1750, 1730, 0),
    "U3": (1500, 1150, 0), "R5": (1200, 1330, 0), "R6": (1200, 1230, 0),
    "C5": (900, 950, 0), "C4": (1800, 1080, 0),
    "R7": (1000, 900, 0), "C6": (1000, 800, 0), "Q1": (750, 700, 0),
    "R8": (1150, 640, 0), "D3": (900, 640, 0),
}
def pins_of(geo, ref, place):
    x, y, _r = place
    p = next(q for q in geo["parts"] if q["ref"] == ref)
    return {q["name"]: (x + q["at"][0], y + q["at"][1]) for q in p["pins"]}
def main():
    design = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    geo = json.loads(pathlib.Path(sys.argv[2]).read_text(encoding="utf-8")); geo = geo.get("value") or geo
    P = {r: pins_of(geo, r, xy) for r, xy in PLACE.items()}
    W = []
    def w(net, *pts):
        pts = [[int(round(a)), int(round(b))] for a, b in pts]
        out = [pts[0]]
        for q in pts[1:]:
            p0 = out[-1]
            if q[0] != p0[0] and q[1] != p0[1]:
                out.append([q[0], p0[1]])
            if q != out[-1]:
                out.append(q)
        if len(out) >= 2: W.append({"net": net, "points": out})
    w("VBUS", P["J1"]["VBUS"], (760, 1990), (760, 2150), (1400, 2150), (1400, 1960), P["U2"]["CE"])
    w("VBUS", (1100, 2150), (1100, 1930), P["U2"]["VCC"])
    w("VBUS", (800, 2150), (800, 2080), P["C1"]["1"])
    w("CC1", P["J1"]["CC1"], (520, 2010), (520, 1810), P["R1"]["1"])
    w("CC2", P["J1"]["CC2"], (700, 2010), (700, 1900), P["R2"]["1"])
    w("PROG", P["U2"]["PROG"], (1250, 1950), (1250, 1790), P["R3"]["1"])
    w("VBAT", P["U2"]["BAT"], (1480, 1930), P["C2"]["1"])
    w("VBAT", P["C2"]["1"], (1480, 1660), (1600, 1660), (1600, 1735), P["J2"]["1"])
    w("VBAT", P["U3"]["VCC"], (1600, 1170), (1600, 1400), (1180, 1400), P["R5"]["1"])
    w("VBAT", (1600, 1250), (1450, 1250), (1450, 1140), P["U3"]["RESET"])
    w("DISCH", P["U3"]["DISCH"], (1450, 1160), (1450, 1230), P["R6"]["1"])
    w("DISCH", P["R5"]["2"], P["R6"]["2"])
    w("THRS", P["U3"]["THRES"], (1650, 1150), (1650, 1100), (830, 1100), (830, 950), P["C5"]["1"])
    w("THRS", (1480, 1100), (1480, 1160), P["U3"]["TRIG"])
    w("CTRL", P["U3"]["CONT"], (1700, 1140), (1700, 1080), P["C4"]["1"])
    w("OUT", P["U3"]["OUT"], (1300, 1150), (1300, 900), P["R7"]["1"])
    w("RC", P["R7"]["2"], (940, 900), (940, 800), P["C6"]["1"])
    w("RC", (940, 850), (900, 850), (900, 700), P["Q1"]["G"])
    w("VBAT", P["R8"]["1"], (1050, 640), (1000, 640))
    w("LED_A", P["R8"]["2"], P["D3"]["A"])
    w("LED_K", P["D3"]["K"], (1000, 640), (1000, 720), P["Q1"]["D"])
    gnd = {("J1","GND"):(560,2000),("U2","GND"):(1150,1940),("U2","TEMP"):(1150,1960),
           ("U2","EP"):(1350,1990),("C1","2"):(840,2080),("C2","2"):(1520,1690),
           ("R1","2"):(840,1810),("R2","2"):(840,1900),("R3","2"):(1440,1750),
           ("U3","GND"):(1440,1170),("C5","2"):(920,900),("C4","2"):(1840,1080),
           ("C6","2"):(1020,740),("Q1","S"):(750,680)}
    for (ref, pin), tgt in gnd.items():
        px, py = P[ref][pin]; tx, ty = tgt
        if abs(py - ty) < 1: w("GND", (px, py), (tx, ty))
        else:
            mx = (px + tx) / 2
            w("GND", (px, py), (mx, py), (mx, ty), (tx, ty))
    flags = [{"net":"GND","at":list(t),"kind":"down"} for t in gnd.values()]
    design["sch"] = {"place": {r: list(v) for r, v in PLACE.items()}, "wires": W, "flags": flags}
    pathlib.Path(sys.argv[3]).write_text(json.dumps(design, ensure_ascii=False, indent=1), encoding="utf-8")
    print({"parts": len(PLACE), "wires": len(W), "flags": len(flags)})
main()
