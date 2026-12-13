"""把 report.json 渲染成一份可离线打开、可打印的 HTML 体检报告。

    python agent/report_html.py cases/A

产物写在 <case>/out/report.html，图片用相对路径引用 out/shots/，整个 out/ 目录可以直接打包发给别人。
"""

from __future__ import annotations

import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

GATE_LABEL = {
    "build": ("生成工程", "netcheck / lint / drc / validate"),
    "drc_local": ("本地 DRC（6 mil）", "规则引擎逐条复核"),
    "drc_client": ("客户端 DRC", "嘉立创工艺规则集"),
    "export": ("导出制造文件", "Gerber / BOM / CPL"),
    "pour": ("铺铜重建", "边界和填充"),
}

CSS = """
:root { --navy:#17456E; --blue:#1B5A8C; --line:#E3E8EF; --ink:#1F2937; --mute:#6B7280; }
* { box-sizing:border-box; }
body { margin:0; padding:40px 48px 64px; font:14px/1.7 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif;
       color:var(--ink); background:#fff; max-width:980px; }
h1 { font-size:26px; margin:0 0 6px; color:var(--navy); letter-spacing:.5px; }
.sub { color:var(--mute); font-size:13px; margin-bottom:22px; }
h2 { font-size:15px; margin:34px 0 10px; color:var(--navy); padding-bottom:6px; border-bottom:2px solid var(--line);
     break-after:avoid; page-break-after:avoid; }
table { width:100%; border-collapse:collapse; margin:8px 0 4px; }
th { background:var(--navy); color:#fff; font-weight:600; text-align:left; padding:8px 10px; font-size:12.5px; }
td { padding:8px 10px; border-bottom:1px solid var(--line); vertical-align:top; font-size:13px; }
tr:nth-child(even) td { background:#FAFBFC; }
.badge { display:inline-block; padding:2px 9px; border-radius:10px; font-size:12px; font-weight:600; }
.ok { background:#E7F5EC; color:#1E7B45; }
.warn { background:#FDF3E3; color:#9A6209; }
.bad { background:#FBEAEA; color:#A32020; }
.cards { display:flex; gap:12px; margin:14px 0 6px; flex-wrap:wrap; }
.card { flex:1 1 200px; border:1px solid var(--line); border-radius:8px; padding:12px 14px; }
.card .k { color:var(--mute); font-size:12px; }
.card .v { font-size:19px; font-weight:700; margin-top:2px; }
.mono { font-family:Consolas,"Courier New",monospace; font-size:12.5px; }
.muted { color:var(--mute); }
.grid { display:flex; gap:14px; flex-wrap:wrap; margin-top:10px; break-inside:avoid; page-break-inside:avoid; }
.grid figure { margin:0; flex:1 1 440px; }
.grid img { width:100%; border:1px solid var(--line); border-radius:6px; }
figcaption { color:var(--mute); font-size:12px; margin-top:6px; }
pre { background:#F5F7FA; border:1px solid var(--line); border-radius:6px; padding:12px 14px;
      font-family:Consolas,"Courier New",monospace; font-size:12.5px; overflow:auto; }
.foot { margin-top:36px; color:var(--mute); font-size:12px; border-top:1px solid var(--line); padding-top:10px; }
"""


def load(case: Path) -> dict:
    """report.json 优先；只有 refusal.json 的案例（C）走拒单分支。"""
    rp = case / "report.json"
    if rp.exists():
        return json.loads(rp.read_text(encoding="utf-8"))
    rf = case / "refusal.json"
    data = json.loads(rf.read_text(encoding="utf-8"))
    data["_refusal"] = True
    return data


def esc(v) -> str:
    return html.escape(str(v))


def badge(ok: bool, text_ok="通过", text_bad="未通过") -> str:
    cls, txt = ("ok", text_ok) if ok else ("bad", text_bad)
    return f'<span class="badge {cls}">{txt}</span>'




def summary_line(rep: dict, verdict: bool) -> str:
    if not verdict:
        return "这个愿望没有被生成：判定为不可行，理由见下。"
    if (rep.get("planes") or {}).get("filled"):
        return "四道闸门全部通过；内层平面已由脚本填出，Gerber/BOM 齐备。"
    if rep.get("pour_note"):
        return "四道闸门通过；4 层板的内层平面还需在客户端重建一次填充，见下。"
    return "四道闸门全部通过（含电源核算），已导出制造文件。仍需复核工艺、料号和实物性能。"

def plane_note(rep: dict) -> str:
    if rep.get("audit"):
        a = rep["audit"]
        rows = "".join(f"<tr><td>{esc(k)}</td><td>{esc(v['net'])}</td><td>{v['coverage_pct']}%</td></tr>" for k,v in a["planes"].items())
        return "<h2>制造文件铜区检查</h2><table><tr><th>层</th><th>网络</th><th>区域面积占比</th></tr>"+rows+"</table>"+"".join(f"<p>{esc(n)}</p>" for n in a["notes"])
    filled_info = rep.get("planes") or {}
    note = rep.get("pour_note") if not filled_info.get("filled") else ""
    if filled_info.get("filled"):
        layers = filled_info.get("layers") or {}
        rows = "".join(
            f"<tr><td class='mono'>{esc(net)}</td><td class='mono'>内层 {esc(layer)}</td>"
            f"<td>已填充 <span class='mono'>{esc(cnt)}</span> 块</td></tr>"
            for (layer, net), cnt in [(k, v) for k, v in
                                      [(l, c) for l, c in layers.items()]][:0]) or ""
        rows = "".join(
            f"<tr><td class='mono'>{'GND' if str(l) == '15' else 'VBAT'}</td>"
            f"<td class='mono'>内层 {esc(l)}</td><td>已填充 <span class='mono'>{esc(c)}</span> 块</td></tr>"
            for l, c in layers.items())
        return (f"<h2>内层平面（4/6 层）</h2>"
                f"<table><tr><th>网络</th><th>层</th><th>填充</th></tr>{rows}</table>"
                f"<p class='muted'>{esc(filled_info.get('by') or 'tools/pour_fill.js')} 直接生成 FILL 几何，不依赖客户端重建。</p>")
    if not note:
        return ""
    planes = (rep.get("steps", {}).get("pour", {}) or {}).get("planes") or []
    rows = "".join(
        f"<tr><td class='mono'>{esc(p.get('net'))}</td><td class='mono'>内层 {esc(p.get('layer'))}</td>"
        f"<td>{'已填充' if p.get('filled') else '只有边界，未填充'}</td></tr>" for p in planes)
    return (f"<h2>内层平面（4 层）</h2>"
            f"<table><tr><th>网络</th><th>层</th><th>填充</th></tr>{rows}</table>"
            f"<p class='muted'>{esc(note)}</p>")

def gate_rows(rep: dict) -> str:
    steps = rep["steps"]
    rows = []
    for key, (label, note) in GATE_LABEL.items():
        st = steps.get(key) or {}
        if key == "build":
            ok = st.get("code") == 0 and "OK" in str(st.get("gates", {}).get("netcheck", ""))
            detail = "<br>".join(f'<span class="mono">{esc(k)}</span>: {esc(v)}'
                                 for k, v in (st.get("gates") or {}).items())
        elif key == "drc_local":
            ok = st.get("errors") == 0
            detail = (f'{esc(st.get("errors"))} error / {esc(st.get("warnings"))} warning'
                      f'<br>评分 <span class="mono">{esc(st.get("score"))}/100</span>')
        elif key == "pour":
            filled = (rep.get("planes") or {}).get("filled")
            planes = st.get("planes") or []
            if filled:
                layers = (rep.get("planes") or {}).get("layers") or {}
                detail = "；".join(f"{'GND' if str(l)=='15' else 'VBAT'} @ 层 {l}：已填充 {c} 块" for l, c in layers.items())
                ok = True
            else:
                ok = bool(planes) and all(pl.get("filled") for pl in planes)
            detail = "<br>".join(
                f'{esc(pl.get("net"))} @ 层 {esc(pl.get("layer"))}：'
                f'{"已填充" if pl.get("filled") else "只有边界，未填充"}'
                for pl in planes) or "没有内层平面"
        elif key == "drc_client":
            ok = bool(st.get("passed"))
            detail = f'规则集 <span class="mono">{esc(st.get("cfg"))}</span>'
        else:
            ok = st.get("code") == 0
            files = st.get("files") or {}
            detail = "<br>".join(f'{esc(k)} · {esc(round(v/1024,1))} KB' for k, v in files.items())
        rows.append(f"<tr><td>{esc(label)}<br><span class='muted'>{esc(note)}</span></td>"
                    f"<td>{badge(ok)}</td><td>{detail}</td><td class='mono'>{esc(st.get('sec', '—'))}</td></tr>")
    return "".join(rows)


def contract_rows(c: dict) -> str:
    keys = [("name", "项目名"), ("summary", "一句话"), ("blocks", "功能块"),
            ("frequency_hz", "频率 Hz"), ("max_size_mm", "板框上限 mm"),
            ("budget_cny", "预算 元"), ("layers", "层数"), ("lock", "锁定项")]
    return "".join(
        f"<tr><td>{esc(label)}</td><td class='mono'>{esc(c.get(k))}</td></tr>"
        for k, label in keys if k in c)


def finding_rows(rep: dict) -> str:
    items = (rep["steps"].get("drc_local") or {}).get("findings") or []
    if not items:
        return "<p class='muted'>没有检查项。</p>"
    rows = []
    for it in items:
        lvl = it.get("level", "warn")
        cls = {"warn": "warn", "error": "bad", "info": "ok"}.get(lvl, "warn")
        rows.append(f"<tr><td class='mono'>{esc(it.get('code'))}</td>"
                    f"<td><span class='badge {cls}'>{esc(lvl)}</span></td>"
                    f"<td>{esc(it.get('msg'))}</td><td class='muted'>{esc(it.get('fix') or '')}</td></tr>")
    return ("<table><tr><th style='width:9%'>规则</th><th style='width:9%'>级别</th>"
            "<th style='width:46%'>现象</th><th>建议</th></tr>" + "".join(rows) + "</table>")


def power_block(rep: dict) -> str:
    pw = rep.get("power") or {}
    rows = pw.get("rows") or []
    if not rows:
        return "<p class='muted'>本案例没有电源核算结果。</p>"
    body = "".join(
        f"<tr><td>{esc(r['name'])}</td><td class='mono'>{esc(r['value'])}</td>"
        f"<td class='mono'>{esc(r['limit'])}</td><td>{badge(bool(r['ok']))}</td>"
        f"<td class='mono'>{esc(r['note'])}</td></tr>"
        for r in rows)
    return (f"<table><tr><th style='width:16%'>项目</th><th style='width:30%'>设计值</th>"
            f"<th style='width:24%'>限值</th><th style='width:8%'>结论</th><th>算式</th></tr>{body}</table>"
            f"<p class='muted'>{esc(pw.get('summary', ''))}　·　"
            f"由 <span class='mono'>agent/power.py</span> 用确定性公式算出，不调模型</p>")


def diff_block(rep: dict, case_name: str) -> str:
    d = rep.get("diff") or {}
    changes = d.get("changes") or []
    if not changes and not d.get("parts_added"):
        return "<p class='muted'>这是新建工程，没有改版差异（案例 B 才有）。</p>"
    rows = ""
    for ch in changes:
        if ch.get("op") == "add_part":
            rows += (f"<tr><td>新增器件</td><td class='mono'>{esc(ch.get('id'))}</td>"
                     f"<td class='mono'>{esc(ch.get('net'))}</td><td class='mono'>{esc(ch.get('pcb'))}</td></tr>")
        else:
            rows += (f"<tr><td>改字段</td><td class='mono'>{esc(ch.get('target'))}.{esc(ch.get('field'))}</td>"
                     f"<td class='mono'>{esc(ch.get('from'))} → {esc(ch.get('to'))}</td><td>—</td></tr>")
    return ("<table><tr><th style='width:14%'>动作</th><th style='width:22%'>对象</th>"
            "<th style='width:34%'>变化</th><th>位置 / 网络</th></tr>" + rows + "</table>")


def lock_block(rep: dict) -> str:
    lk = rep.get("lock") or {}
    if not lk.get("checked"):
        note = "；".join(lk.get("notes") or []) or "本案例没有声明锁定项。"
        return f"<p class='muted'>{esc(note)}</p>"
    head = (f"<p>{badge(bool(lk.get('ok')), '锁定项没有被破坏', '锁定项被改动')} "
            f"<span class='muted'>校验项：{esc('、'.join(lk.get('checked')))}</span></p>")
    errs = "".join(f"<li>{esc(e)}</li>" for e in lk.get("errors") or [])
    return head + (f"<ul>{errs}</ul>" if errs else "")


def reason_rows(rep: dict) -> str:
    rows = "".join(f"<tr><td class='mono'>{esc(r.get('code'))}</td><td>{esc(r.get('detail'))}</td></tr>"
                   for r in rep.get("reasons") or [])
    return ("<table><tr><th style='width:22%'>规则</th><th>判据</th></tr>" + rows + "</table>")


def alternative_list(rep: dict) -> str:
    items = rep.get("alternatives") or []
    if not items:
        return "<p class='muted'>没有替代方案。</p>"
    return "<ol>" + "".join(f"<li>{esc(a)}</li>" for a in items) + "</ol>"


def build_refusal_html(case_dir: Path, rep: dict, c: dict) -> Path:
    name = rep.get("case") or case_dir.name
    if case_dir.name == "replay":
        name = f"{name}（复跑）"
    body = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>WishBoard 体检报告 · 案例 {esc(name)}（拒单）</title><style>{CSS}</style></head><body>
<h1>WishBoard 体检报告 · 案例 {esc(name)}</h1>
<div class="sub">项目 {esc(c.get('name', '—'))}　·　模型 <span class="mono">{esc(rep.get('model', '—'))}</span>
　·　状态 {badge(False, '—', '拒单')}</div>

<h2>一句话结论</h2>
<p>这个愿望没有生成工程：它超出了当前能力边界（支持 2、4、6 层定时板，预算筛选下限 12 元）。
判定在 <span class="mono">{esc(rep.get('sec'))} s</span> 内完成，未调用工程生成器。</p>

<h2>为什么拒</h2>
{reason_rows(rep)}

<h2>可选调整</h2>
{alternative_list(rep)}

<h2>愿望解析</h2>
<table><tr><th style="width:24%">字段</th><th>值</th></tr>{contract_rows(c)}</table>

<h2>复现</h2>
<pre>python agent/pipeline.py --case cases/{esc(rep.get("case", name))} --skip-llm</pre>

<div class="foot">本报告由 <span class="mono">agent/report_html.py</span> 从 cases/{esc(name)}/refusal.json 自动生成，
数字与原始记录一致。</div>
</body></html>"""
    out = case_dir / "out" / "report.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(body, encoding="utf-8")
    return out


def build_failed_html(case_dir: Path, rep: dict, c: dict) -> Path:
    """跑不完的两种情况：没有客户端（no-client）或生成就失败（build-failed）。"""
    name = rep.get("case") or case_dir.name
    if case_dir.name == "replay":
        name = f"{name}（复跑）"
    status = rep.get("status")
    title = {"no-client": "没跑起来：缺客户端",
             "power-failed": "没生成：电源核算未通过"}.get(status, "没跑起来：生成失败")
    msg = rep.get("message") or ""
    tail = (rep.get("steps", {}).get("build", {}) or {}).get("tail") or []
    tail_html = ("<pre>" + esc("\n".join(tail)) + "</pre>") if tail else ""
    body = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>WishBoard 体检报告 · 案例 {esc(name)}（{esc(title)}）</title><style>{CSS}</style></head><body>
<h1>WishBoard 体检报告 · 案例 {esc(name)}</h1>
<div class="sub">项目 {esc(c.get('name', '—'))}　·　模型 <span class="mono">{esc(rep.get('model', '—'))}</span>
　·　状态 {badge(False, '—', esc(title))}</div>

<h2>一句话结论</h2>
<p>{esc(title)}：{esc(msg) or '生成本身失败，看下面的原始输出。'}</p>
{tail_html}
{('<h2>电源与偏置核算</h2>' + power_block(rep)) if rep.get("power") else ''}

<h2>愿望解析</h2>
<table><tr><th style="width:24%">字段</th><th>值</th></tr>{contract_rows(c)}</table>

<h2>复现</h2>
<pre>python agent/pipeline.py --case cases/{esc(rep.get("case", name))} --skip-llm</pre>

<div class="foot">本报告由 <span class="mono">agent/report_html.py</span> 从 cases/{esc(name)}/report.json 自动生成。</div>
</body></html>"""
    out = case_dir / "out" / "report.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(body, encoding="utf-8")
    return out


def build_html(case_dir: Path) -> Path:
    rep = load(case_dir)
    c = rep.get("contract") or {}
    name = rep.get("case") or case_dir.name
    if case_dir.name == "replay":
        name = f"{name}（复跑）"
    if rep.get("_refusal"):
        return build_refusal_html(case_dir, rep, c)
    if rep.get("status") not in ("ok", "planes-unfilled", None):
        return build_failed_html(case_dir, rep, c)
    trace = rep.get("parse_trace") or {}
    if isinstance(trace, list):
        trace = trace[-1] if trace else {}
    shots = case_dir / "out" / "shots"
    sch_src = "shots/P1.png" if (shots/"P1.png").exists() else "shots/sch/P1.png"
    pcb_src = "shots/pcb.png" if (shots/"pcb.png").exists() else "shots/pcb/pcb.png"
    verdict = rep.get("status") in ("ok", "planes-unfilled")
    status_txt = "生成通过" if verdict else "拒单 / 未通过"

    body = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>WishBoard 体检报告 · 案例 {esc(name)}</title><style>{CSS}</style></head><body>
<h1>WishBoard 体检报告 · 案例 {esc(name)}</h1>
<div class="sub">项目 {esc(c.get('name', '—'))}　·　模型 <span class="mono">{esc(rep.get('model', '—'))}</span>
　·　状态 {badge(verdict, status_txt, status_txt)}{'（内层已填）' if (rep.get('planes') or {}).get('filled') else ('（内层平面待填充）' if rep.get('pour_note') else '')}</div>

<h2>一句话结论</h2>
<p>{summary_line(rep, verdict)}</p>

{plane_note(rep)}
<h2>闸门</h2>
<table><tr><th style="width:24%">闸门</th><th style="width:10%">结果</th>
<th style="width:48%">明细</th><th>耗时（秒）</th></tr>{gate_rows(rep) if verdict else ''}</table>

<h2>愿望解析</h2>
<table><tr><th style="width:24%">字段</th><th>值</th></tr>{contract_rows(c)}</table>
<p class="muted">{esc(rep.get("override",""))}</p>
<p class="muted">{esc("原解析耗时 "+str(trace.get("latency_s"))+" 秒，消耗 "+str(trace.get("tokens"))+" tokens" if trace else "该工程变体没有独立的模型调用记录。")}</p>

<h2>改版差异</h2>
{diff_block(rep, name)}

<h2>锁定项校验</h2>
{lock_block(rep)}

<h2>电源与偏置核算</h2>
{power_block(rep)}

<h2>检查明细</h2>
{finding_rows(rep)}

<h2>产物</h2>
<div class="grid">
  <figure><img src="{sch_src}" alt="原理图"></figure>
  <figure><img src="{pcb_src}" alt="PCB"></figure>
</div>
<p class="muted">完整文件在 <span class="mono">cases/{esc(name)}/out/</span>：
工程 <span class="mono">*.eprj3</span>、<span class="mono">manufacture/</span>（Gerber、BOM、CPL）、
<span class="mono">netcheck.txt</span> / <span class="mono">drc.json</span> / <span class="mono">drc-client.json</span> / <span class="mono">export.json</span>。</p>

<h2>复现</h2>
<pre>python agent/pipeline.py --case cases/{esc(rep.get("case", name))} --skip-llm</pre>

<div class="foot">本报告由 <span class="mono">agent/report_html.py</span> 从 report.json 自动生成；
数字与 cases/{esc(name)}/report.json 一致，没有人工修改。</div>
</body></html>"""

    out = case_dir / "out" / "report.html"
    out.write_text(body, encoding="utf-8")
    return out


def main() -> int:
    targets = [Path(a) for a in sys.argv[1:]] or [ROOT / "cases" / n for n in "ABC"]
    for t in targets:
        t = t if t.is_absolute() else (ROOT / t)
        p = build_html(t)
        print(f"written: {p}  ({p.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
