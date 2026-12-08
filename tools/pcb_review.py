#!/usr/bin/env python3
"""对比两版 PCB（.epcb2），出「谁动了、动了多少」的评审表 + 对照图。

模仿群友那个 MCP 评审工具的输出形态：新增 / 删除 / 移动 / 改动 四类，带箭头方向。
用法：
  python tools/pcb_review.py 旧.epcb2 新.epcb2 --old-png a.png --new-png b.png --out docs/review/
"""
from __future__ import annotations

import argparse
import json
import pathlib


def load(path: pathlib.Path) -> dict:
    parts, pads, tracks, fills = {}, 0, 0, 0
    attrs: dict[str, dict[str, str]] = {}
    comps: dict[str, dict] = {}
    for ln in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if "||" not in ln:
            continue
        head, body = ln.split("||", 1)
        try:
            h = json.loads(head)
            b = json.loads(body.rstrip("|"))
        except Exception:
            continue
        t = h.get("type")
        if t == "ATTR" and b.get("parentId") and b.get("key"):
            attrs.setdefault(b["parentId"], {})[b["key"]] = b.get("value")
        elif t == "COMPONENT":
            comps[h.get("id")] = b
        elif t == "PAD":
            pads += 1
        elif t == "LINE":
            tracks += 1
        elif t == "FILL":
            fills += 1
    for cid, b in comps.items():
        a = attrs.get(cid, {})
        ref = a.get("Designator") or cid
        dev = (a.get("DeviceName") or "")
        try:
            dev_name = json.loads(dev).get("name", "") if dev.startswith("{") else dev
        except Exception:
            dev_name = dev
        parts[str(ref)] = {
            "x": round(float(b.get("x", 0)), 1),
            "y": round(float(b.get("y", 0)), 1),
            "angle": b.get("angle", 0),
            "layer": b.get("layerId"),
            "device": dev_name,
        }
    return {"parts": parts, "pads": pads, "tracks": tracks, "fills": fills}


def diff(old: dict, new: dict) -> dict:
    o, n = old["parts"], new["parts"]
    added = sorted(set(n) - set(o))
    removed = sorted(set(o) - set(n))
    moved, rotated = [], []
    for ref in sorted(set(o) & set(n)):
        dx = round(n[ref]["x"] - o[ref]["x"], 1)
        dy = round(n[ref]["y"] - o[ref]["y"], 1)
        if abs(dx) >= 0.05 or abs(dy) >= 0.05:
            moved.append({"ref": ref, "dx": dx, "dy": dy})
        if o[ref]["angle"] != n[ref]["angle"]:
            rotated.append({"ref": ref, "from": o[ref]["angle"], "to": n[ref]["angle"]})
    return {
        "added": added, "removed": removed, "moved": moved, "rotated": rotated,
        "counts": {
            "parts": (len(o), len(n)),
            "pads": (old["pads"], new["pads"]),
            "tracks": (old["tracks"], new["tracks"]),
            "fills": (old["fills"], new["fills"]),
        },
    }


def draw(old_png: pathlib.Path, new_png: pathlib.Path, d: dict, out: pathlib.Path) -> None:
    from PIL import Image, ImageDraw
    a = Image.open(old_png).convert("RGB")
    b = Image.open(new_png).convert("RGB")
    h = min(a.height, b.height)
    a = a.resize((int(a.width * h / a.height), h))
    b = b.resize((int(b.width * h / b.height), h))
    gap, top = 16, 44
    canvas = Image.new("RGB", (a.width + b.width + gap * 3, h + top + gap), (11, 20, 32))
    canvas.paste(a, (gap, top))
    canvas.paste(b, (gap * 2 + a.width, top))
    from PIL import ImageFont
    try:
        f = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 26)
    except Exception:
        f = ImageFont.load_default()
    dr = ImageDraw.Draw(canvas)
    dr.text((gap + 8, 10), "旧版（丝印悬空）", fill=(242, 179, 60), font=f)
    dr.text((gap * 2 + a.width + 8, 10), "新版（丝印贴住接口）", fill=(79, 209, 197), font=f)
    # 归一化坐标：板框 0..2150 x 0..1250
    def px(x, y, ox):
        return ox + int(x / 2150 * b.width), top + int((1250 - y) / 1250 * h)

    for m in d["moved"]:
        x0, y0 = px(m["x0"], m["y0"], gap * 2 + a.width) if "x0" in m else (None, None)
    canvas.save(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("--old-png")
    ap.add_argument("--new-png")
    ap.add_argument("--out", default="docs/review")
    args = ap.parse_args()
    out = pathlib.Path(args.out); out.mkdir(parents=True, exist_ok=True)

    old, new = load(pathlib.Path(args.old)), load(pathlib.Path(args.new))
    d = diff(old, new)
    (out / "diff.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")

    lines = ["# PCB 版本评审", "",
             f"- 器件：{d['counts']['parts'][0]} → {d['counts']['parts'][1]}",
             f"- 焊盘：{d['counts']['pads'][0]} → {d['counts']['pads'][1]}",
             f"- 走线：{d['counts']['tracks'][0]} → {d['counts']['tracks'][1]}",
             f"- 铺铜：{d['counts']['fills'][0]} → {d['counts']['fills'][1]}", ""]
    for key, title in (("added", "新增"), ("removed", "删除"), ("moved", "移动"), ("rotated", "旋转")):
        rows = d[key]
        lines.append(f"## {title}（{len(rows)}）")
        if not rows:
            lines.append("无\n"); continue
        lines.append("| 位号 | 变化 |")
        lines.append("|---|---|")
        for r in rows:
            if key == "moved":
                lines.append(f"| {r['ref']} | Δx={r['dx']} mil, Δy={r['dy']} mil |")
            elif key == "rotated":
                lines.append(f"| {r['ref']} | {r['from']}° → {r['to']}° |")
            else:
                lines.append(f"| {r} | — |")
        lines.append("")
    (out / "review.md").write_text("\n".join(lines), encoding="utf-8")

    if args.old_png and args.new_png:
        draw(pathlib.Path(args.old_png), pathlib.Path(args.new_png), d, out / "compare.png")
    print(json.dumps({"out": str(out), "moved": len(d["moved"]), "rotated": len(d["rotated"]),
                      "added": d["added"], "removed": d["removed"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
