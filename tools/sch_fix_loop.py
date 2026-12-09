# -*- coding: utf-8 -*-
"""错误驱动的原理图修补：跑 build.js，读「wire A touches B at x,y」，把该网络端点挪 20 mil，重试。"""
import json, re, subprocess, sys, pathlib, shutil

SKILL = "D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3"
CLI = "D:/lceda-pro/lceda-pro.exe"
ERR = re.compile(r"wire (\S+) touches (\S+) at (-?\d+),(-?\d+)")


def build(design_path, out_dir, report):
    env = {"LCEDA_PRO_CLI": CLI, "PATH": "/usr/bin:/bin"}
    p = subprocess.run(["node", f"{SKILL}/scripts/build.js", "--design", str(design_path),
                        "--dir", str(out_dir), "--report", str(report)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env={**env, **dict(**__import__('os').environ)})
    txt = (p.stdout or "") + (p.stderr or "")
    return p.returncode == 0, txt


def move_endpoint(design, net, pt, delta):
    """只移动「自由端点」（仅一段经过），且沿该段法向移动，保证仍正交。"""
    wires = design["sch"]["wires"]
    touches = []
    for w in wires:
        if w["net"] != net:
            continue
        for i, q in enumerate(w["points"]):
            if [int(q[0]), int(q[1])] == list(pt):
                touches.append((w, i))
    if len(touches) != 1:
        return None
    if 0 < touches[0][1] < len(touches[0][0]["points"]) - 1:
        return None  # 拐点不动，避免破坏正交
    w, i = touches[0]
    pts = w["points"]
    if len(pts) < 2:
        return None
    if i == 0:
        other = pts[1]
    else:
        other = pts[-2]
    horiz = int(pts[i][1]) == int(other[1])
    # 自由端只能沿线段方向延长/缩短，否则会破坏正交
    if horiz:
        d = (20 if delta[0] >= 0 else -20, 0)
    else:
        d = (0, 20 if delta[1] >= 0 else -20)
    pts[i][0] += d[0]; pts[i][1] += d[1]
    return d

def move_flag(design, net, pt, delta):
    for f in design["sch"]["flags"]:
        if f["net"] == net and [int(f["at"][0]), int(f["at"][1])] == list(pt):
            f["at"][0] += delta[0]; f["at"][1] += delta[1]
            return True
    return False


def main():
    src, work = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    work.mkdir(parents=True, exist_ok=True)
    cur = work / "cur.json"
    if not cur.exists():
        shutil.copy2(src, cur)
    design = json.loads(cur.read_text(encoding="utf-8"))
    deltas = [(0, 20), (0, -20), (20, 0), (-20, 0)]
    for it in range(1, 15):
        ok, txt = build(cur, work / "out", work / "report.json")
        if ok:
            print(json.dumps({"ok": True, "iterations": it - 1}, ensure_ascii=False))
            shutil.copy2(cur, work / "fixed.json")
            return
        m = ERR.search(txt)
        if not m:
            print(json.dumps({"ok": False, "reason": "unparsed", "tail": txt[-300:]}, ensure_ascii=False))
            return
        net, other, x, y = m.group(1), m.group(2), int(m.group(3)), int(m.group(4))
        moved = None
        for target in (net, other):
            for d in deltas:
                got = move_endpoint(design, target, (x, y), d)
                if got:
                    move_flag(design, target, (x, y), got)
                    moved = (target, got)
                    break
            if moved:
                break
        if not moved:
            print(json.dumps({"ok": False, "reason": "no-free-endpoint", "err": m.group(0)}, ensure_ascii=False))
            return
        print(f"iter {it}: {net} vs {other} at {x},{y} -> moved {d}")
        cur.write_text(json.dumps(design, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"ok": False, "reason": "max-iterations"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
