#!/usr/bin/env python3
"""把 12 块板的 report.html 打成一份带封面的 PDF（docs/wish2board-reports.pdf）。

用法：python tools/make_reports_pdf.py [--out docs/wish2board-reports.pdf]
依赖：Edge（--headless --print-to-pdf）、pypdf、pymupdf（仅用于自检渲染，可缺省）。
"""
from __future__ import annotations
import argparse, json, os, subprocess
from pathlib import Path

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
CASES = "ABDEKLMNPQRT"
NAMES = {"A": "合规愿望", "B": "带改动愿望", "C": "不可行愿望", "D": "四层愿望", "E": "六层愿望",
         "K": "16P 取电", "L": "三通道", "M": "四通道", "N": "16P 小座", "P": "直插版",
         "Q": "STM32 双控", "R": "双路电源", "T": "呼吸灯 V2"}
ROOT = Path(__file__).resolve().parent.parent
TMP = Path(os.environ.get("TEMP", "/tmp")) / "reppdf"


def render(html: Path, pdf: Path) -> None:
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf}", html.resolve().as_uri()],
                   capture_output=True, timeout=240)


def cover_pdf(dst: Path) -> None:
    rows = []
    for c in CASES:
        n = json.loads((ROOT / "cases" / c / "out" / "finish-note.json").read_text(encoding="utf-8"))
        cli = json.loads((ROOT / "cases" / c / "out" / "drc-client.json").read_text(encoding="utf-8"))
        rows.append(f"<tr><td>{c}</td><td>{NAMES.get(c,'')}</td><td>{n.get('layers','')}</td>"
                    f"<td>{n.get('tracks')}</td><td>{n.get('vias')}</td><td>{cli.get('count')}</td>"
                    f"<td>{'✅' if cli.get('passed') else '❌'}</td></tr>")
    html = f"""<!doctype html><meta charset=utf-8><meta name="viewport" content="width=device-width">
<style>
body{{font-family:'Microsoft YaHei',sans-serif;color:#1b2430;margin:56px 64px}}
h1{{font-size:30px;margin:0 0 6px}} .sub{{color:#5b6b7c;font-size:13px;margin-bottom:22px}}
table{{border-collapse:collapse;width:100%;font-size:12.5px}}
th,td{{border-bottom:1px solid #d9e0e7;padding:7px 8px;text-align:left}} th{{background:#eef2f6}}
.foot{{margin-top:26px;color:#5b6b7c;font-size:12px;line-height:1.7}}
</style>
<h1>DreamEDA · 12 块板体检报告合集</h1>
<div class=sub>嘉立创EDA AI Agent 赛道 · 生成日期 {__import__('datetime').date.today().isoformat()} ·
表格数字由 <code>finish-note.json</code> / <code>drc-client.json</code> 现场生成</div>
<table><thead><tr><th>案例</th><th>板子</th><th>层数</th><th>走线</th><th>过孔</th><th>客户端违例</th><th>客户端 DRC</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table>
<div class=foot>每块板详细报告按 A→T 顺序附后，每份 3 页：板参数 / 门禁 / 14 条规则逐条 / 产物清单 / PCB 图。<br>
判据固定「走线数 / 过孔数 / 焊盘数 / 本地 DRC / 客户端 DRC」五项；铺铜块数随算法版本变化，不作判据。</div>"""
    src = TMP / "cover.html"
    src.write_text(html, encoding="utf-8")
    render(src, dst)


def main() -> int:
    global TMP
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/wish2board-reports.pdf")
    a = ap.parse_args()
    TMP.mkdir(exist_ok=True)
    for c in CASES:
        h = ROOT / "cases" / c / "out" / "report.html"
        if not h.exists():
            print(f"{c}: 缺 report.html（先跑 make_case_report.py）")
            return 1
        render(h, TMP / f"{c}.pdf")
    cover_pdf(TMP / "cover.pdf")
    from pypdf import PdfWriter, PdfReader
    w = PdfWriter()
    w.append(str(TMP / "cover.pdf"))
    for c in CASES:
        w.append(str(TMP / f"{c}.pdf"))
    w.add_metadata({"/Title": "DreamEDA 12 块板体检报告合集", "/Author": "DreamEDA",
                    "/Subject": "嘉立创EDA AI Agent 赛道"})
    out = ROOT / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "wb") as f:
        w.write(f)
    print(f"wrote {out} pages={len(PdfReader(str(out)).pages)} bytes={out.stat().st_size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
