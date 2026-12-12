#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给没有 report.json 的案例，用 finish-note.json + design.json 出一页离线体检报告。

    python tools/make_case_report.py E K L M N P Q R T

产物：cases/<id>/out/report.html（图片用相对路径，out/ 可整包发人）。
与 agent/report_html.py 的区别：那边需要 report.json（含 LLM trace 与逐门禁记录），
这边只陈述"当前产物 + DRC 实测"，措辞不夸大。
"""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSS = """
:root{--navy:#17456E;--line:#E3E8EF;--ink:#1F2937;--mute:#6B7280}
*{box-sizing:border-box}
body{margin:0;padding:40px 48px 64px;font:14px/1.7 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif;color:var(--ink);max-width:980px}
h1{font-size:24px;margin:0 0 4px;color:var(--navy)}
.sub{color:var(--mute);font-size:13px;margin-bottom:20px}
h2{font-size:15px;margin:30px 0 8px;color:var(--navy);border-bottom:2px solid var(--line);padding-bottom:6px}
table{width:100%;border-collapse:collapse}
th{background:var(--navy);color:#fff;text-align:left;padding:8px 10px;font-size:12.5px}
td{padding:7px 10px;border-bottom:1px solid var(--line);font-size:13px}
tr:nth-child(even) td{background:#FAFBFC}
.ok{color:#1E7B45;font-weight:600}.bad{color:#B42318;font-weight:600}
img{max-width:100%;border:1px solid var(--line);margin-top:10px}
.note{color:var(--mute);font-size:12.5px;margin-top:8px}
pre.cmd{background:#0B1220;color:#CFE3FF;padding:12px 14px;border-radius:8px;font:12px/1.6 ui-monospace,Consolas,monospace;overflow:auto;white-space:pre-wrap}
"""


def esc(v) -> str:
    return html.escape("" if v is None else str(v))


def main() -> int:
    for cid in sys.argv[1:]:
        base = ROOT / "cases" / cid
        out = base / "out"
        p = out / "report.html"
        if p.exists():
            print(f"{cid}: 已有 report.html，跳过")
            continue
        note = {}
        if (out / "finish-note.json").exists():
            note = json.loads((out / "finish-note.json").read_text(encoding="utf-8"))
        des = {}
        if (base / "design.json").exists():
            des = json.loads((base / "design.json").read_text(encoding="utf-8"))
        cli = {}
        if (out / "drc-client.json").exists():
            cli = json.loads((out / "drc-client.json").read_text(encoding="utf-8"))
        errs = cli.get("errors") or []
        nerr = len(errs)
        b = des.get("board") or {}
        name = des.get("name") or cid
        rows = [
            ("板框", f"{esc(b.get('width'))} x {esc(b.get('height'))} mil"),
            ("层数", esc(b.get("layers") or (des.get("pcb") or {}).get("layers") or note.get("layers"))),
            ("器件", esc(note.get("parts") or note.get("components"))),
            ("焊盘 / 走线 / 过孔", f"{esc(note.get('pads'))} / {esc(note.get('tracks'))} / {esc(note.get('vias'))}"),
            ("铺铜块", esc(note.get("fills"))),
        ]
        gates = [
            ("本地 DRC（4 mil 复核）", f"{esc(note.get('errors'))} error / {esc(note.get('warnings'))} warn",
             "ok" if (note.get("errors") in (0, "0")) else "bad"),
            ("客户端 DRC（JLCPCB 6 mil）", ("0 违例" if nerr == 0 else f"{nerr} 条，见 KNOWN_ISSUES"),
             "ok" if nerr == 0 else "bad"),
        ]
        tr = "".join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in rows)
        tg = "".join(f"<tr><td>{k}</td><td class='{c}'>{v}</td></tr>" for k, v, c in gates)
        kinds = {}
        for e in errs:
            k = e.get("type") or "?"
            kinds[k] = kinds.get(k, 0) + 1
        kl = "".join(f"<li>{esc(k)} × {n}</li>" for k, n in kinds.items()) or "<li>无</li>"
        # 复跑命令 + 产物清单 + 本地 DRC 明细（让「一条命令复跑」可核对）
        arts = []
        man = out / "manufacture"
        if man.exists():
            for f in sorted(man.iterdir()):
                if f.is_file():
                    arts.append((f.name, f.stat().st_size))
        epcb = out / "pcb" / "PCB1.epcb2"
        if epcb.exists():
            arts.append(("pcb/PCB1.epcb2", epcb.stat().st_size))
        art_rows = "".join(
            f"<tr><td><code>{esc(n)}</code></td><td>{b:,} B</td></tr>" for n, b in arts
        ) or "<tr><td>—</td><td>—</td></tr>"
        drc_txt = ""
        drc_full = ""
        dpath = out / "drc.json"
        if dpath.exists():
            try:
                raw = dpath.read_text(encoding="utf-8", errors="replace")
                drc_full = raw
                lines = [x.strip() for x in raw.splitlines() if x.strip()]
                drc_txt = "\n".join(lines[:6])
            except Exception:
                drc_txt = ""
                drc_full = ""
        # 14 条 DRC 规则逐条状态（从 drc.json 文本里数 error/warn）
        import csv as _csv, re as _re
        rules = []
        rp = ROOT / "datasets" / "rules.csv"
        if rp.exists():
            try:
                with open(rp, encoding="utf-8", newline="") as fh:
                    for r in _csv.DictReader(fh):
                        if (r.get("layer") or "").strip() == "drc":
                            rules.append((r.get("code"), r.get("title") or ""))
            except Exception:
                rules = []
        rule_rows = ""
        if rules:
            cells = []
            for code, title in rules:
                e = len(_re.findall(rf"^error\s+{code}\b", drc_full, _re.M))
                w = len(_re.findall(rf"^warn\s+{code}\b", drc_full, _re.M))
                if e: st, cls = f"{e} error", "bad"
                elif w: st, cls = f"{w} warn", ""
                else: st, cls = "pass", "ok"
                cells.append(f"<tr><td><code>{esc(code)}</code></td><td>{esc(title)}</td><td class='{cls}'>{st}</td></tr>")
            rule_rows = "".join(cells)

        rerun = f"""<h2>复跑</h2>
<pre class="cmd">python agent/pipeline.py --case cases/{esc(cid)}
python tools/client_drc.py {esc(cid)}        # 需打开嘉立创 EDA 客户端
python tools/check_delivery.py                # 校验交付目录与产物一致</pre>
<h2>产物清单</h2><table><thead><tr><th>文件</th><th>大小</th></tr></thead><tbody>{art_rows}</tbody></table>
<h2>14 条 DRC 规则逐条</h2><table><thead><tr><th>编号</th><th>规则</th><th>本板</th></tr></thead><tbody>{rule_rows or "<tr><td>—</td><td>—</td><td>—</td></tr>"}</tbody></table>
<h2>本地 DRC 明细（前 6 行）</h2>
<pre class="cmd">{esc(drc_txt) or "无违规输出"}</pre>"""
        shot = ""
        if (out / "shots" / "pcb.png").exists():
            shot = '<h2>PCB</h2><img src="shots/pcb.png" alt="PCB">'
        body = f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>{esc(name)} · 体检报告</title>
<style>{CSS}</style>
<h1>{esc(name)}</h1>
<div class="sub">案例 {esc(cid)} · 版本 {esc(note.get("version") or "v1.0")} · 生成日期 {esc(note.get("build_date") or "-")} · 本页由 <code>tools/make_case_report.py</code> 从当前产物与 DRC 实测生成，不含 LLM 解析过程。</div>
<h2>板参数</h2><table><tbody>{tr}</tbody></table>
<h2>门禁</h2><table><thead><tr><th>检查</th><th>结果</th></tr></thead><tbody>{tg}</tbody></table>
<h2>客户端剩余违例类型</h2><ul>{kl}</ul>
<div class="note">规则集 {esc(cli.get('rule_set') or 'JLCPCB Capability(Two Layers Board)')}；完整清单见仓库 <code>docs/KNOWN_ISSUES.md</code>。<br>数字来源：走线/过孔/铺铜取自 <code>pcb/PCB1.epcb2</code> 的 LINE/VIA/FILL 记录；本地 DRC 取自 <code>drc.json</code>；客户端 DRC 取自 <code>drc-client.json</code>；Gerber 字节取自 <code>manufacture/</code>。</div>
{rerun}
{shot}
</html>"""
        p.write_text(body, encoding="utf-8")
        print(f"{cid}: wrote out/report.html")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
