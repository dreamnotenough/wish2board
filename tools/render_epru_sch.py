# -*- coding: utf-8 -*-
"""把嘉立创专业版 .epro2/.epru 里的原理图渲染成 PNG（只读，用于学习真人排版）。

用法: python tools/render_epru_sch.py <xxx.epro2> <输出目录>
"""
import json, sys, zipfile, pathlib
from collections import defaultdict

def load_epru(path):
    z = zipfile.ZipFile(path)
    name = [n for n in z.namelist() if n.endswith(".epru")][0]
    text = z.read(name).decode("utf-8", "replace")
    cur, pages = None, defaultdict(lambda: defaultdict(list))
    for ln in text.split("\n"):
        i = ln.find("}||{")
        if i < 0:
            continue
        try:
            head = json.loads(ln[: i + 1])
            body = json.loads(ln[i + 3 :].rstrip("|"))
        except Exception:
            continue
        t = head.get("type")
        if t == "DOCHEAD":
            cur = body.get("docType") or body.get("name")
            continue
        pages[cur][t].append(body)
    return pages

def render(page, out_png):
    from PIL import Image, ImageDraw, ImageFont
    lines = page.get("LINE", [])
    comps = page.get("COMPONENT", [])
    attrs = page.get("ATTR", [])
    if not lines and not comps:
        return None
    xs, ys = [], []
    for l in lines:
        xs += [l["startX"], l["endX"]]; ys += [l["startY"], l["endY"]]
    for c in comps:
        xs.append(c["x"]); ys.append(c["y"])
    x0, x1, y0, y1 = min(xs) - 200, max(xs) + 200, min(ys) - 200, max(ys) + 200
    S = 1.4
    W, H = int((x1 - x0) * S), int((y1 - y0) * S)
    W, H = min(W, 6000), min(H, 6000)
    img = Image.new("RGB", (W, H), (255, 255, 255)); d = ImageDraw.Draw(img)
    def P(x, y):
        return ((x - x0) * S, (y1 - y) * S)
    for l in lines:
        d.line([P(l["startX"], l["startY"]), P(l["endX"], l["endY"])], fill=(40, 110, 60), width=1)
    try:
        f = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 11)
        fb = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 11)
    except Exception:
        f = fb = ImageFont.load_default()
    for c in comps:
        x, y = P(c["x"], c["y"])
        d.rectangle([x - 26, y - 14, x + 26, y + 14], outline=(60, 60, 200))
        d.text((x - 24, y - 26), c.get("partId", "")[:14], font=f, fill=(60, 60, 200))
    for a in attrs:
        if a.get("key") != "NET" or a.get("x") is None:
            continue
        x, y = P(a["x"], a["y"])
        val = (a.get("value") or "").strip()
        if val:
            d.text((x + 2, y - 12), val[:16], font=f, fill=(160, 60, 20))
    img.save(out_png)
    return W, H, len(lines), len(comps), len([a for a in attrs if a.get("key") == "NET"])

if __name__ == "__main__":
    pages = load_epru(sys.argv[1])
    out = pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    prefix = sys.argv[3] if len(sys.argv) > 3 else "user-sch"
    n = 0
    for k, v in pages.items():
        if k != "SCH_PAGE":
            continue
        n += 1
        r = render(v, out / f"{prefix}-p{n}.png")
        print("page", n, r)
