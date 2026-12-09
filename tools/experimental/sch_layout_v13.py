import json, pathlib, subprocess, re, os
A = json.loads(pathlib.Path("F:/嘉立创比赛/wish2board/cases/A/design.json").read_text(encoding="utf-8"))
geo = json.loads(pathlib.Path("s6/geo12.json").read_text(encoding="utf-8")); geo = geo.get("value") or geo
G = {p["ref"]: p["pins"] for p in geo["parts"]}
PLACE = {
 "J1": (400, 1250, 0), "R1": (620, 1120, 0), "R2": (620, 980, 0), "C1": (620, 840, 0),
 "U2": (980, 1150, 0), "R3": (980, 900, 0), "C2": (1230, 950, 0), "J2": (1450, 1080, 0),
 "U3": (1850, 1250, 0), "R5": (1650, 900, 0), "R6": (1650, 780, 0), "C5": (1380, 720, 0),
 "C4": (2080, 900, 0), "R7": (2300, 1050, 0), "C6": (2300, 900, 0),
 "Q1": (2560, 1250, 0), "R8": (2750, 1250, 0), "D3": (2380, 1380, 0),
}
def build(pins, tag):
    W, F = [], []
    for p in A["parts"]:
        ref = p["id"]
        if ref not in PLACE: continue
        x, y, _ = PLACE[ref]
        for pname, net in (p.get("pins") or {}).items():
            if net in ("NC", None): continue
            key = (ref, pname)
            if key not in pins: continue
            px, py, mode = pins[key]
            if mode == "h":
                dx = 60 if px >= x else -60
                ex, ey, kind = px + dx, py, "up"
            elif mode == "v":
                dy = 60 if py >= y else -60
                ex, ey, kind = px, py + dy, "down" if dy > 0 else "up"
            else:
                dx = 60 if px >= x else -60
                ex, ey, kind = px + dx, py, "up"
            W.append({"net": net, "points": [[px, py], [ex, ey]]})
            F.append({"net": net, "at": [ex, ey], "kind": kind})
    d = {"name": A["name"], "board": A["board"], "contract": A.get("contract", {}), "parts": A["parts"],
         "sch": {"place": {r: list(v) for r, v in PLACE.items()}, "wires": W, "flags": F}, "pcb": A.get("pcb")}
    pathlib.Path("v13/design.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    return W, F
# 初始：被动件竖直桩，其余水平桩
pins = {}
for p in A["parts"]:
    ref = p["id"]
    if ref not in PLACE: continue
    x, y, _ = PLACE[ref]
    for pname, net in (p.get("pins") or {}).items():
        if net in ("NC", None): continue
        cand = [(x + q["at"][0], y + q["at"][1], q["at"]) for q in G[ref] if q["name"] == pname]
        if not cand:
            cand = [(x + q["at"][0], y + q["at"][1], q["at"]) for q in G[ref] if q["name"] == net]
        if not cand: continue
        px, py, off = cand[0]
        mode = "v" if abs(off[1]) > abs(off[0]) and ref not in ("J1", "J2", "U2", "U3") else "h"
        pins[(ref, pname)] = (px, py, mode)
ENV = dict(os.environ, LCEDA_PRO_CLI="D:/lceda-pro/lceda-pro.exe")
for attempt in range(8):
    W, F = build(pins, attempt)
    r = subprocess.run(["node", "D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts/build.js",
                        "--design", "v13/design.json", "--dir", "v13/out", "--report", "v13/build.json"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=ENV, timeout=420)
    out = (r.stdout or "") + (r.stderr or "")
    m = re.search(r"wire (\S+) touches (\S+) at (-?\d+),(-?\d+)", out)
    if "build ok" in out.lower() or "netcheck: OK" in out:
        print("OK attempt", attempt, "wires", len(W)); break
    if not m:
        print("STOP", out.strip().splitlines()[-1][:180]); break
    net, other, bx, by = m.group(1), m.group(2), int(m.group(3)), int(m.group(4))
    # 找到撞点所属的那条 wire 的 pin，翻转它的方向
    flipped = False
    for key, (px, py, mode) in list(pins.items()):
        if (px, py) == (bx, by):
            pins[key] = (px, py, "h" if mode == "v" else "v"); flipped = True; break
    print("attempt", attempt, "flip", net, "->", other, (bx, by), "flipped" if flipped else "NO-PIN")
    if not flipped: break
