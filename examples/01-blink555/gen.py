import json, io, os
geo = json.load(io.open("geometry.json", encoding="utf-8"))
G = {p["ref"]: p for p in geo["parts"]}

SP = {
 "J1": (130, 230), "C1": (300, 170), "R1": (300, 230), "R2": (300, 290),
 "U2": (480, 230), "R3": (480, 330), "C2": (480, 130), "J2": (660, 230),
 "U3": (300, 540), "R5": (120, 450), "R6": (120, 520), "C5": (120, 590),
 "C4": (450, 450), "R7": (500, 630), "C6": (620, 630), "Q1": (740, 630),
 "R8": (860, 630), "D3": (980, 630),
}
def abs_pin(ref, key):
    at = SP[ref]
    for q in G[ref]["pins"]:
        if str(q["num"]) == str(key) or str(q.get("name","")) == str(key):
            return (at[0] + q["at"][0], at[1] + q["at"][1])
    raise SystemExit("no pin %s.%s" % (ref, key))
def outward(ref, pt):
    at = SP[ref]; b = G[ref]["bbox"]
    cx = at[0] + (b["x1"]+b["x2"])/2.0; cy = at[1] + (b["y1"]+b["y2"])/2.0
    dx, dy = pt[0]-cx, pt[1]-cy
    if abs(dx) >= abs(dy): return (-1,0) if dx < 0 else (1,0)
    return (0,-1) if dy < 0 else (0,1)

NETS = {
 "CC1":   [("J1","A5"), ("R1",1)],
 "CC2":   [("J1","B5"), ("R2",1)],
 "PROG":  [("U2",2), ("R3",1)],
 "THRS":  [("U3",2), ("U3",6), ("R6",2), ("C5",1)],
 "DISCH": [("U3",7), ("R5",2), ("R6",1)],
 "CTRL":  [("U3",5), ("C4",1)],
 "OUT":   [("U3",3), ("R7",1)],
 "RC":    [("R7",2), ("C6",1), ("Q1",1)],
 "LED_A": [("R8",2), ("D3",1)],
 "LED_K": [("Q1",3), ("D3",2)],
}
TRUNK = {"CC1":400,"CC2":410,"PROG":420,"THRS":700,"DISCH":710,"CTRL":720,"OUT":730,"RC":745,"LED_A":760,"LED_K":775}
POWER = {
 "GND":  [("J1","A1B12"),("J1","B1A12"),("C1",2),("U2",3),("U2",9),("U2",1),("R3",2),
          ("R1",2),("R2",2),("C2",2),("J2",2),("U3",1),("C5",2),("C4",2),("C6",2),("Q1",2)],
 "VBUS": [("J1","A4B9"),("J1","B4A9"),("C1",1),("U2",4),("U2",8)],
 "VBAT": [("U2",5),("C2",1),("J2",1),("U3",4),("U3",8),("R5",1),("R8",1)],
}

wires, flags = [], []
def stub_end(ref, key, n=20):
    p = abs_pin(ref, key); d = outward(ref, p)
    return (int(round(p[0])), int(round(p[1]))), (int(round(p[0]+d[0]*n)), int(round(p[1]+d[1]*n)))

def stub_len(ref, key):
    """Unique stub length per pin so that no two verticals share an x."""
    at = SP[ref]; part = G[ref]
    rows = []
    for q in part["pins"]:
        rows.append((q["at"][1], q["at"][0], str(q["num"])))
    # rank inside its side (left/right = sign of local x)
    target = None
    for q in part["pins"]:
        if str(q["num"]) == str(key) or str(q.get("name","")) == str(key):
            target = q
    side = 1 if target["at"][0] >= 0 else -1
    same = sorted([q for q in part["pins"] if (1 if q["at"][0] >= 0 else -1) == side],
                  key=lambda q: -q["at"][1])
    rank = [str(q["num"]) for q in same].index(str(target["num"]))
    return 20 + 15 * rank

LANE = {"CC1": 20, "CC2": 30, "PROG": 40, "THRS": 50, "DISCH": 60,
        "CTRL": 20, "OUT": 30, "RC": 40, "LED_A": 50, "LED_K": 60}
ADJ = {}
if os.path.exists("nudges.json"):
    ADJ = json.load(io.open("nudges.json", encoding="utf-8"))
    LANE = {k: v + ADJ.get(k, 0) for k, v in LANE.items()}

for net, pins in NETS.items():
    for r, k in pins:
        p = abs_pin(r, k); d = outward(r, p); L = stub_len(r, k)
        p = (int(round(p[0])), int(round(p[1])))
        e = (int(round(p[0] + d[0] * L)), int(round(p[1] + d[1] * L)))
        wires.append({"net": net, "points": [[p[0], p[1]], [e[0], e[1]]], "label": True})

for net, pins in POWER.items():
    for r,k in pins:
        _p = abs_pin(r,k); _d = outward(r,_p); _L = stub_len(r,k) + ADJ.get(net, 0)
        p = (int(round(_p[0])), int(round(_p[1])))
        e = (int(round(_p[0]+_d[0]*_L)), int(round(_p[1]+_d[1]*_L)))
        wires.append({"net":net,"points":[[p[0],p[1]],[e[0],e[1]]]})
        flags.append({"net":net,"at":[e[0],e[1]],"kind":"down" if net=="GND" else "up"})

PINS = {r:{} for r in SP}
for net, pins in list(NETS.items()) + list(POWER.items()):
    for r,k in pins: PINS[r][str(k)] = net
PINS["U2"]["6"] = "NC"
PINS["U2"]["7"] = "NC"

PP = {
 "J1": (300, 560, 0), "C1": (560, 400, 0), "R1": (560, 510, 0), "R2": (560, 620, 0),
 "U2": (770, 560, 0), "R3": (770, 760, 0), "C2": (770, 370, 0), "J2": (1020, 560, 0),
 "U3": (1300, 560, 0), "R5": (1150, 300, 90), "R6": (1150, 425, 90), "C5": (1060, 720, 0),
 "C4": (1400, 370, 0), "R7": (1470, 690, 90), "C6": (1510, 540, 0), "Q1": (1600, 650, 0),
 "R8": (1700, 520, 90), "D3": (1770, 650, 0),
}

USB_SYMBOL = {"name":"USB_C_PWR","designator":"J","pitch":30,
  "pins":["A4B9:VBUS","B4A9:VBUS","A1B12:GND","B1A12:GND","A5:CC1","B5:CC2"]}
USB_FP = {"name":"USB-C_SMD-TYPE-C-31-M-12_1_PWR","designator":"J",
  "pads":[["A4B9",-94.5,-97.4,23.6,51.2],["A1B12",-126,-97.4,23.6,51.2],["A5",-49.2,-97.4,11.8,51.2],
          ["B5",68.9,-97.4,11.8,51.2],["B4A9",94.5,-97.4,23.6,51.2],["B1A12",126,-97.4,23.6,51.2]],
  "outline":[-194,-123,194,123]}
HDR_SYMBOL = {"name":"BAT_2P","designator":"J","pitch":40,"pins":["1:VBAT","2:GND"]}
HDR_FP = {"name":"BAT_PAD_2P","designator":"J",
  "pads":[["1",-80,0,80,80],["2",80,0,80,80]],"outline":[-140,-60,140,60]}

parts = [
 {"id":"J1","symbol":USB_SYMBOL,"footprint":USB_FP,"name":"USB_C","value":"USB-C 16P","pins":PINS["J1"]},
 {"id":"C1","symbol":"CAP","footprint":"C0603","value":"10uF","pins":PINS["C1"]},
 {"id":"R1","symbol":"RES","footprint":"R0603","value":"5.1k","pins":PINS["R1"]},
 {"id":"R2","symbol":"RES","footprint":"R0603","value":"5.1k","pins":PINS["R2"]},
 {"id":"U2","ic":"TP4056","value":"TP4056","pins":PINS["U2"]},
 {"id":"R3","symbol":"RES","footprint":"R0603","value":"2k","pins":PINS["R3"]},
 {"id":"C2","symbol":"CAP","footprint":"C0603","value":"10uF","pins":PINS["C2"]},
 {"id":"J2","symbol":HDR_SYMBOL,"footprint":HDR_FP,"name":"BAT","value":"BAT 2P","pins":PINS["J2"]},
 {"id":"U3","ic":"NE555","value":"NE555","pins":PINS["U3"]},
 {"id":"R5","symbol":"RES","footprint":"R0603","value":"100k","pins":PINS["R5"]},
 {"id":"R6","symbol":"RES","footprint":"R0603","value":"100k","pins":PINS["R6"]},
 {"id":"C5","symbol":"CAP","footprint":"C0603","value":"4.7uF","pins":PINS["C5"]},
 {"id":"C4","symbol":"CAP","footprint":"C0603","value":"100nF","pins":PINS["C4"]},
 {"id":"R7","symbol":"RES","footprint":"R0603","value":"47k","pins":PINS["R7"]},
 {"id":"C6","symbol":"CAP","footprint":"C0603","value":"10uF","pins":PINS["C6"]},
 {"id":"Q1","ic":"2N7002","value":"2N7002","pins":PINS["Q1"]},
 {"id":"R8","symbol":"RES","footprint":"R0603","value":"220R","pins":PINS["R8"]},
 {"id":"D3","symbol":"LED","footprint":"LED0603","value":"LED-R","polarity":{"1":"+","2":"-"},"pins":PINS["D3"]},
]

design = {
 "name":"blink555",
 "sheet":{"schematic":"Schematic1","name":"P1"},
 "powers":{"VBUS":"up","VBAT":"up","GND":"down"},
 "board":{"width":1900,"height":1150,"layers":2},
 "parts":parts,
 "sch":{"place":{r:[x,y,0] for r,(x,y) in SP.items()},"wires":wires,"flags":flags},
 "pcb":{"mode":"placed-only","place":{r:[x,y,rr] for r,(x,y,rr) in PP.items()},"tracks":[],"vias":[]},
}
io.open("design.json","w",encoding="utf-8").write(json.dumps(design,ensure_ascii=False,indent=2))
print("ok parts",len(parts),"wires",len(wires),"flags",len(flags))
