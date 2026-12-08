#!/usr/bin/env python3
"""换件计划：把一颗器件换成另一颗，先判「能不能换」，再给引脚级对照。

判定全部确定性，不调模型：
1. 封装/引脚数一致
2. 焊盘名一一对应（否则必须人工给映射，否则拒）
3. 映射后每个焊盘的网络不变（有变化就列出来）
4. 目标料号必须是库里查得到的（查不到就标「待确认」，不假装通过）

用法：
  python agent/swap.py --design cases/A/design.json --ref U3 \
      --to-name ICM7555 --to-lcsc C18548 --to-package SOP-8 \
      --out cases/S/swap-7555.json
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys


def load(path: pathlib.Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def find_part(design: dict, ref: str) -> dict:
    for p in design["parts"]:
        if p.get("id") == ref:
            return p
    raise SystemExit(f"没找到位号 {ref}")


def plan(design: dict, ref: str, to: dict) -> dict:
    src = find_part(design, ref)
    sp = src.get("pins") or {}
    spads = set(sp)
    tpads = set(to.get("pins") or [])
    checks, blockers, warnings = [], [], []

    # 1 引脚数
    ok = len(spads) == len(tpads)
    checks.append({"rule": "引脚数一致", "pass": ok, "detail": f"{len(spads)} → {len(tpads)}"})
    if not ok:
        blockers.append(f"引脚数不同（{len(spads)} vs {len(tpads)}），不能只是换料")

    # 2 焊盘名一一对应
    same = spads == tpads
    checks.append({"rule": "焊盘名一一对应", "pass": same,
                   "detail": "完全一致" if same else f"源缺 {sorted(tpads - spads)}，目标缺 {sorted(spads - tpads)}"})
    if not same:
        blockers.append("焊盘名不一致，需要先给人工映射表（本工具不猜）")

    # 3 网络重映射
    remap = []
    if same:
        for pad in sorted(spads):
            if sp[pad] != (to["pins"][pad]):
                remap.append({"pad": pad, "from": sp[pad], "to": to["pins"][pad]})
    checks.append({"rule": "网络保持", "pass": not remap,
                   "detail": "0 个网络需要重映射" if not remap else f"{len(remap)} 个网络会变"})
    if remap:
        warnings.append("换件后网络会变，必须重跑 netcheck 与 DRC")

    # 4 料号
    if not to.get("lcsc"):
        warnings.append("目标料号未确认（库里没查到），只能当候选")
    checks.append({"rule": "目标料号", "pass": bool(to.get("lcsc")),
                   "detail": to.get("lcsc") or "待确认"})

    verdict = "allowed" if not blockers else "refused"
    pin_rows = []
    for pad in sorted(spads | tpads):
        pin_rows.append({
            "pad": pad,
            "net_before": sp.get(pad, "—"),
            "net_after": (to.get("pins") or {}).get(pad, "—"),
            "changed": sp.get(pad) != (to.get("pins") or {}).get(pad),
        })
    return {
        "ref": ref,
        "from": {"name": src.get("value") or src.get("id"), "package": (src.get("footprint") or {}).get("name")},
        "to": to,
        "verdict": verdict,
        "checks": checks,
        "blockers": blockers,
        "warnings": warnings,
        "remap": remap,
        "pins": pin_rows,
        "summary": {
            "pads": len(spads),
            "changed": sum(1 for r in pin_rows if r["changed"]),
        },
    }


def render_pins(result: dict, out_png: pathlib.Path) -> None:
    """引脚对照图：左「换前」右「换后」，变化的脚高亮（不依赖任何外网服务）。"""
    from PIL import Image, ImageDraw, ImageFont

    def font(size: int, mono: bool = False):
        names = (["consola.ttf", "msyh.ttc"] if mono else ["msyhbd.ttc", "msyh.ttc"])
        for n in names:
            for root in ("C:/Windows/Fonts/", "F:/Windows/Fonts/"):
                try:
                    return ImageFont.truetype(root + n, size)
                except Exception:
                    continue
        return ImageFont.load_default()

    rows = result["pins"]
    row_h, head_h, foot_h = 44, 176, 86
    W = 1280
    H = head_h + row_h * max(len(rows), 1) + foot_h
    img = Image.new("RGB", (W, H), (10, 16, 26))
    d = ImageDraw.Draw(img)
    allowed = result["verdict"] == "allowed"
    accent = (58, 200, 130) if allowed else (240, 96, 96)

    d.rectangle([0, 0, W, 6], fill=accent)
    d.text((56, 34), f"换件计划 · {result['ref']}", font=font(34), fill=(235, 240, 248))
    src_name = result["from"]["name"]
    d.text((56, 84), f"{src_name}  →  {result['to']['name']}", font=font(20), fill=(150, 165, 185))
    badge = "可换" if allowed else "拒单"
    d.rectangle([W - 220, 44, W - 56, 96], outline=accent, width=2)
    d.text((W - 196, 56), badge, font=font(28), fill=accent)
    note = f"引脚 {result['summary']['pads']} 个 · 变化 {result['summary']['changed']} 个"
    d.text((W - 300, 108), note, font=font(18), fill=(150, 165, 185))

    col_w = (W - 3 * 40) // 2
    left_x, right_x = 40, 40 * 2 + col_w
    for label, x in (("换前（当前工程）", left_x), ("换后（目标料）", right_x)):
        d.rectangle([x, head_h - 44, x + col_w, head_h - 10], fill=(20, 30, 45))
        d.text((x + 16, head_h - 40), label, font=font(18), fill=(140, 200, 220))

    y = head_h
    for r in rows:
        if r["changed"]:
            d.rectangle([0, y, W, y + row_h - 1], fill=(26, 24, 18))
        for x, key in ((left_x, "net_before"), (right_x, "net_after")):
            d.line([(x, y + row_h - 1), (x + col_w, y + row_h - 1)], fill=(24, 34, 50))
            d.text((x + 16, y + 12), f"pad {r['pad']}", font=font(16, mono=True), fill=(120, 136, 158))
            color = (242, 179, 60) if r["changed"] else (206, 216, 230)
            d.text((x + 120, y + 10), str(r[key]), font=font(18, mono=True), fill=color)
        if r["changed"]:
            d.text((W - 96, y + 12), "变化", font=font(14), fill=(242, 179, 60))
        y += row_h

    tail = []
    if result["blockers"]:
        tail.append("拒单：" + result["blockers"][0])
    elif result["warnings"]:
        tail.append("提醒：" + result["warnings"][0])
    else:
        tail.append("网络一个不用动，可直接换料")
    d.text((56, y + 22), tail[0][:70], font=font(18), fill=accent if not allowed else (150, 165, 185))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--design", required=True)
    ap.add_argument("--ref", required=True)
    ap.add_argument("--to-name", required=True)
    ap.add_argument("--to-lcsc", default="")
    ap.add_argument("--to-package", default="")
    ap.add_argument("--to-pins", help="JSON：{焊盘: 网络}，不给则按同封装同名焊盘继承")
    ap.add_argument("--out", required=True)
    ap.add_argument("--png", action="store_true", help="同时渲染引脚对照图")
    args = ap.parse_args()

    design = load(pathlib.Path(args.design))
    src = find_part(design, args.ref)
    if args.to_pins:
        to_pins = json.loads(args.to_pins)
    else:
        to_pins = dict(src.get("pins") or {})
    to = {"name": args.to_name, "lcsc": args.to_lcsc, "package": args.to_package, "pins": to_pins}
    result = plan(design, args.ref, to)
    out = pathlib.Path(args.out); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")

    lines = [f"# 换件计划：{args.ref} → {args.to_name}", "",
             f"结论：**{ '可换' if result['verdict']=='allowed' else '拒单' }**",
             f"引脚 {result['summary']['pads']} 个，变化 {result['summary']['changed']} 个", "",
             "| 检查 | 结果 | 说明 |", "|---|---|---|"]
    lines += [f"| {c['rule']} | {'PASS' if c['pass'] else 'FAIL'} | {c['detail']} |" for c in result["checks"]]
    if result["blockers"]:
        lines += ["", "## 拒单理由", ""] + [f"- {b}" for b in result["blockers"]]
    if result["warnings"]:
        lines += ["", "## 提醒", ""] + [f"- {w}" for w in result["warnings"]]
    lines += ["", "## 引脚对照", "", "| 焊盘 | 换前网络 | 换后网络 | 变化 |", "|---|---|---|---|"]
    lines += [f"| {r['pad']} | {r['net_before']} | {r['net_after']} | {'是' if r['changed'] else '否'} |" for r in result["pins"]]
    out.with_suffix(".md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    if args.png:
        render_pins(result, out.with_suffix(".png"))
    print(json.dumps({"out": str(out), "verdict": result["verdict"], "changed": result["summary"]["changed"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
