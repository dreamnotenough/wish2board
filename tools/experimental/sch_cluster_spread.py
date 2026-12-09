"""按功能团（非电源网络连通分量）放大原理图团间间距，带冲突回退。"""
import json, os, re, subprocess, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
TMP = pathlib.Path(os.environ.get("TEMP", "/tmp")) / "sch-cluster"
POWER = {"VBAT", "VBUS", "GND"}


def clusters(design):
    adj = {p["id"]: set() for p in design["parts"]}
    nets = {}
    for p in design["parts"]:
        for pin in p["symbol"].get("pins", []):
            net = pin.split(":")[1] if ":" in pin else ""
            if not net or net in POWER:
                continue
            nets.setdefault(net, set()).add(p["id"])
    for members in nets.values():
        for a in members:
            adj[a] |= (members - {a})
    seen, comps = set(), []
    for n in adj:
        if n in seen:
            continue
        stack, comp = [n], []
        while stack:
            x = stack.pop()
            if x in seen:
                continue
            seen.add(x); comp.append(x); stack.extend(adj[x] - seen)
        comps.append(comp)
    return [sorted(c) for c in comps]


def spread(design, gap=300):
    place = design["sch"]["place"]
    comps = clusters(design)
    comps.sort(key=lambda c: min(place[i][0] for i in c))
    out, x_cursor = {}, 100
    for comp in comps:
        xs = min(place[i][0] for i in comp)
        xe = max(place[i][0] for i in comp)
        ys = min(place[i][1] for i in comp)
        for i in comp:
            out[i] = [x_cursor + (place[i][0] - xs), 260 + (place[i][1] - ys), place[i][2]]
        x_cursor += (xe - xs) + gap
    design["sch"]["place"] = out
    return comps


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def main(case):
    dp = ROOT / f"cases/{case}/design.json"
    design = json.loads(dp.read_text(encoding="utf-8"))
    backup = json.loads(json.dumps(design))
    comps = spread(design)
    dp.write_text(json.dumps(design, ensure_ascii=False, indent=1), encoding="utf-8")
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    run([sys.executable, str(ROOT / "tools/experimental/sch_v17_apply.py"), case], env=env, cwd=ROOT)
    work = TMP / case
    for attempt in range(1, 13):
        work.mkdir(parents=True, exist_ok=True)
        (work / "design.json").write_text(dp.read_text(encoding="utf-8"), encoding="utf-8")
        r = run(["node", "tools/experimental/../..//skills/noop"], cwd=ROOT) if False else None
        cmd = ["node", os.environ.get("SKILL", "D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3") + "/scripts/build.js",
               "--design", str(work / "design.json"), "--dir", str(work / "out"), "--report", str(work / "build.json"),
               "--force", "--allow-erc"]
        r = run(cmd, env=dict(os.environ, LCEDA_PRO_CLI="D:/lceda-pro/lceda-pro.exe"))
        tail = (r.stderr or r.stdout).strip().splitlines()[-1:] or [""]
        msg = tail[0]
        print(f"[{case}] 第{attempt}次: {msg[:110]}")
        if "netcheck: OK" in (r.stdout or "") and "Error" not in msg:
            print(f"[{case}] 团间放大成功，clusters={comps}")
            return
        m = re.search(r"touches ([A-Z]+\d+)\.", msg) or re.search(r"pin ([A-Z]+\d+)\.", msg)
        if not m:
            break
        bad = m.group(1)
        design = json.loads(dp.read_text(encoding="utf-8"))
        design["sch"]["place"][bad] = backup["sch"]["place"][bad]
        dp.write_text(json.dumps(design, ensure_ascii=False, indent=1), encoding="utf-8")
        run([sys.executable, str(ROOT / "tools/experimental/sch_v17_apply.py"), case], env=env, cwd=ROOT)
    print(f"[{case}] 未收敛，回滚")
    dp.write_text(json.dumps(backup, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "A")
