#!/usr/bin/env python3
"""按每块实际器件坐标自动拟合原理图分区框，写回 design.json 的 sch.frames。

用法:
  python tools/fit_sch_frames.py --dry            # 只打印，不写
  python tools/fit_sch_frames.py --apply [--margin 70]
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def ref_map(design):
    """ref/name/id -> place 键（parts 的 id 与 place 的键一致）。"""
    out = {}
    for p in design["parts"]:
        for key in (p.get("ref"), p.get("name"), p.get("id")):
            if key and key not in out:
                out[key] = p["id"]
    return out


def fit(design, margin):
    place = design.get("sch", {}).get("place", {})
    ids = ref_map(design)
    frames = {}
    for i, block in enumerate(design.get("blocks") or [], 1):
        xs, ys = [], []
        for ref in block.get("parts") or []:
            pid = ids.get(ref, ref)
            xy = place.get(pid)
            if xy:
                xs.append(xy[0])
                ys.append(xy[1])
        if not xs:
            continue
        frames[str(i)] = [
            round(min(xs) - margin * 1.6), round(min(ys) - margin * 1.3),
            round(max(xs) + margin), round(max(ys) + margin * 0.9),
        ]
    return frames


def overlaps(frames):
    keys = sorted(frames, key=int)
    bad = []
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            a, b = frames[keys[i]], frames[keys[j]]
            if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                bad.append((keys[i], keys[j]))
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--margin", type=int, default=70)
    ap.add_argument("--boards", nargs="*", default=None)
    ap.add_argument("--synthesize", action="store_true", help="无 blocks 时合成单块（K/N 这类扁平连接器板）")
    args = ap.parse_args()

    boards = args.boards or [p.name for p in sorted((ROOT / "cases").iterdir()) if (p / "design.json").exists()]
    for b in boards:
        path = ROOT / "cases" / b / "design.json"
        design = json.loads(path.read_text(encoding="utf-8"))
        if not design.get("blocks"):
            if not args.synthesize:
                print(f"{b}: no blocks, skip")
                continue
            refs = [p.get("ref") or p.get("name") or p["id"] for p in design["parts"]]
            design["blocks"] = [{"title": f"{b} 主体", "desc": "接插件与信号链", "parts": refs}]
            print(f"{b}: synthesized single block with {len(refs)} parts")
        for margin in (args.margin, 50, 35, 24, 16):
            frames = fit(design, margin)
            bad = overlaps(frames)
            if not bad:
                break
        print(f"{b}: margin={margin} frames={frames} overlap={bad}")
        if args.apply and not args.dry:
            design.setdefault("sch", {})["frames"] = frames
            path.write_text(json.dumps(design, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
