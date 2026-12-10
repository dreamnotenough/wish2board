"""删除原理图里的分组外框（RECT + 标题/说明 TEXT），保留电路与 NET 标签。

用法：python tools/strip_frames.py --case A [--out-dir cases/A/out]
只改 sch/<页>/P1.esch2，不重跑构建、不动 PCB。
"""
import argparse, json, pathlib, re, shutil, sys

REC = re.compile(r'^\{"type":"(TEXT|RECT)","ticket":(\d+),"id":"([0-9a-f]+)"\}\|\|(\{.*\})\|$')
TITLE = re.compile(r'^0\d\s')

def process(esch2: pathlib.Path, dry=False):
    lines = esch2.read_text(encoding="utf-8").split("\n")
    keep, titles, removed = [], [], []
    for ln in lines:
        m = REC.match(ln.strip())
        if m and m.group(1) == "RECT":
            p = json.loads(m.group(4))
            if abs(p.get("dotX2", 0) - p.get("dotX1", 0)) > 400 and abs(p.get("dotY2", 0) - p.get("dotY1", 0)) > 120:
                removed.append(("RECT", m.group(2), None)); continue
        if m and m.group(1) == "TEXT":
            p = json.loads(m.group(4))
            v = (p.get("value") or "")
            if TITLE.match(v):
                titles.append((p.get("x", 0), p.get("y", 0)))
                removed.append(("TITLE", m.group(2), v)); continue
        keep.append(ln)
    # 说明文字：同角标 9pt、距标题 < 80
    out = []
    for ln in keep:
        m = REC.match(ln.strip())
        if m and m.group(1) == "TEXT":
            p = json.loads(m.group(4))
            if (p.get("fontSize") or 0) <= 10:
                for (tx, ty) in titles:
                    if abs(p.get("x", 9999) - tx) < 80 and 0 <= (ty - p.get("y", 0)) < 120:
                        removed.append(("DESC", m.group(2), p.get("value"))); 
                        ln = None; break
        if ln is not None:
            out.append(ln)
    if not dry:
        esch2.write_text("\n".join(out), encoding="utf-8")
    return removed

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", required=True, help="逗号分隔，如 A,B,D")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--root", default="cases")
    a = ap.parse_args()
    for c in [x.strip() for x in a.cases.split(",") if x.strip()]:
        base = pathlib.Path(a.root) / c / "out" / "sch"
        files = sorted(base.glob("*/P1.esch2"))
        if not files:
            print(c, "no esch2"); continue
        if not a.dry:
            for f in files:
                bak = f.with_suffix(".esch2.bak")
                if not bak.exists(): shutil.copy2(f, bak)
        total = []
        for f in files:
            total += process(f, a.dry)
        kinds = {}
        for k, _, _ in total: kinds[k] = kinds.get(k, 0) + 1
        print(c, kinds)

if __name__ == "__main__":
    main()
