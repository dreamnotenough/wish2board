"""把 blog/*.md 转成一个自包含的深色 HTML（图片内嵌 base64，便于单文件部署）。"""
from __future__ import annotations

import base64
import html
import io
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]

CSS = """
:root{--bg:#070b12;--panel:#0d1624;--line:#1b2a3e;--fg:#e6edf7;--dim:#93a3bb;--amber:#f2b33c;--cyan:#4fd1c5}
*{box-sizing:border-box}
body{margin:0;background:radial-gradient(1200px 600px at 12% -10%,#12233a 0%,transparent 60%),var(--bg);color:var(--fg);
  font:16px/1.85 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif}
.wrap{max-width:820px;margin:0 auto;padding:56px 24px 96px}
.kicker{font:600 12px/1.4 ui-monospace,Consolas,monospace;letter-spacing:.14em;color:var(--cyan);text-transform:uppercase}
h1{font-size:38px;line-height:1.28;margin:14px 0 10px;letter-spacing:-.5px}
.meta{color:var(--dim);font-size:13px;margin-bottom:26px}
h2{font-size:24px;margin:44px 0 12px;padding-bottom:8px;border-bottom:1px solid var(--line)}
h3{font-size:18px;margin:28px 0 8px;color:#cfe0f5}
p{margin:12px 0;color:#d7e2f0}
ul,ol{margin:12px 0 12px 22px;color:#d7e2f0}
li{margin:6px 0}
blockquote{margin:18px 0;padding:12px 16px;border-left:3px solid var(--amber);background:#0f1a29;color:#cddcef;border-radius:0 8px 8px 0}
code{font:13px/1.5 ui-monospace,Consolas,monospace;background:#0b1420;border:1px solid var(--line);border-radius:5px;padding:1px 5px;color:#9fe6d8}
pre{margin:16px 0;padding:14px 16px;background:#080f1a;border:1px solid var(--line);border-radius:10px;overflow:auto}
pre code{border:0;background:none;padding:0;color:#b9d8ef;font-size:13px}
table{width:100%;border-collapse:collapse;margin:18px 0;font-size:14px}
th,td{border:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}
th{background:#101c2c;color:#cfe0f5;font-weight:600}
tr:nth-child(even) td{background:#0b1421}
img{max-width:100%;border:1px solid var(--line);border-radius:10px;margin:10px 0}
figure{margin:22px 0}
figcaption{color:var(--dim);font-size:12px;margin-top:6px}
hr{border:0;border-top:1px solid var(--line);margin:40px 0}
.foot{margin-top:52px;color:var(--dim);font-size:12px}
a{color:var(--cyan)}
"""


def embed(src: Path, max_w: int = 1100, quality: int = 78) -> str:
    im = Image.open(src).convert("RGB")
    if im.width > max_w:
        im = im.resize((max_w, round(im.height * max_w / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=quality, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def inline_md(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', text)
    return text


def convert(md: str) -> str:
    out: list[str] = []
    lines = md.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("```"):
            i += 1
            buf = []
            while i < len(lines) and not lines[i].startswith("```"):
                buf.append(html.escape(lines[i]))
                i += 1
            i += 1
            out.append("<pre><code>" + "\n".join(buf) + "</code></pre>")
            continue
        if line.startswith("|") and i + 1 < len(lines) and set(lines[i + 1].replace("|", "").strip()) <= set("-: "):
            head = [c.strip() for c in line.strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip("|").split("|")])
                i += 1
            t = ["<table><tr>" + "".join(f"<th>{inline_md(c)}</th>" for c in head) + "</tr>"]
            for r in rows:
                t.append("<tr>" + "".join(f"<td>{inline_md(c)}</td>" for c in r) + "</tr>")
            t.append("</table>")
            out.append("".join(t))
            continue
        m = re.match(r"^(#{1,4})\s+(.*)$", line)
        if m:
            lvl = len(m.group(1))
            out.append(f"<h{lvl}>{inline_md(m.group(2))}</h{lvl}>")
            i += 1
            continue
        if line.startswith("> "):
            buf = []
            while i < len(lines) and lines[i].startswith("> "):
                buf.append(lines[i][2:])
                i += 1
            out.append("<blockquote>" + " ".join(inline_md(x) for x in buf) + "</blockquote>")
            continue
        if re.match(r"^[-*]\s+", line):
            buf = []
            while i < len(lines) and re.match(r"^[-*]\s+", lines[i]):
                buf.append("<li>" + inline_md(re.sub(r"^[-*]\s+", "", lines[i])) + "</li>")
                i += 1
            out.append("<ul>" + "".join(buf) + "</ul>")
            continue
        if re.match(r"^\d+\.\s+", line):
            buf = []
            while i < len(lines) and re.match(r"^\d+\.\s+", lines[i]):
                buf.append("<li>" + inline_md(re.sub(r"^\d+\.\s+", "", lines[i])) + "</li>")
                i += 1
            out.append("<ol>" + "".join(buf) + "</ol>")
            continue
        if line.strip() == "---":
            out.append("<hr>")
            i += 1
            continue
        out.append("<p>" + inline_md(line) + "</p>")
        i += 1
    return "\n".join(out)


def main() -> int:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "blog/wish2board-retro.md"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else src.with_suffix(".html")
    md = src.read_text(encoding="utf-8")
    body_md = re.sub(r"^---\n.*?\n---\n", "", md, flags=re.S)
    title = "把一句话愿望变成能打样的工程：DreamEDA 许愿台复盘"
    m = re.search(r"^title:\s*(.+)$", md, flags=re.M)
    if m:
        title = m.group(1).strip()

    figs = []
    for name, cap in (
        ("layers-2-4-6.png", "同一份设计，2 / 4 / 6 层三块板：丝印、铺铜、内层平面都在"),
        ("case-B-diff.png", "案例 B 整板像素对比：只有新增测试点那 304 个像素不同"),
    ):
        p = ROOT / "docs/images" / name
        if p.exists():
            figs.append((embed(p), cap))

    body = convert(body_md)
    if figs:
        inject = "".join(f'<figure><img alt="" src="{src64}"><figcaption>{cap}</figcaption></figure>'
                         for src64, cap in figs)
        body = body.replace("</p>\n<h2", "</p>\n" + inject + "\n<h2", 1) if "</p>\n<h2" in body else body + inject

    page = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><style>{CSS}</style></head><body><div class="wrap">
<div class="kicker">DreamEDA 许愿台 · 复盘</div>
<h1>{html.escape(title)}</h1>
<div class="meta">2026-12-08 · 嘉立创 EDA AI 生态热身赛 · AI Agent 赛道</div>
{body}
<div class="foot">作者：沈成泽（阿泽）｜仓库 github.com/dreamnotenough/wish2board｜话题 #嘉立创EDA AI生态热身赛 #嘉立创EDA CLI API AI硬件开发工具生态热身赛</div>
</div></body></html>"""
    dst.write_text(page, encoding="utf-8")
    print(f"{dst} {dst.stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
