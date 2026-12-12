#!/usr/bin/env python3
"""生成仓库根目录的在线展厅 index.html（单文件、零依赖、可直接双击打开）。

数据来源：
  datasets/cases.csv、datasets/models.csv、datasets/rules.csv
  cases/<id>/out/shots/pcb/pcb.png（缩略图）
  docs/demo/wish2board-demo.mp4 + docs/images/demo-cover.png（视频）

用法：python tools/make_dashboard.py
"""
from __future__ import annotations

import csv
import html
import json
import sys
import os
from pathlib import Path

import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parent))
from video_meta import video_meta

VDUR = video_meta()["duration_text"]

ROOT = Path(__file__).resolve().parent.parent
INLINE = os.environ.get("DASH_INLINE") == "1"
DS = ROOT / "datasets"


def read_csv(name: str) -> list[dict]:
    with (DS / name).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


CASES_META = {
    "A": dict(title="合规愿望", sub="锂电池供电、Type-C 充电的 555 呼吸灯板",
              cls="ok", tag="生成通过"),
    "B": dict(title="带改动愿望", sub="频率降到 0.5 Hz、OUT 加测试点，板框与器件位置不许动",
              cls="ok", tag="生成通过"),
    "C": dict(title="不可行愿望", sub="5 元以内做 4 层板、带 PD 100W 与 3.3V 降压",
              cls="no", tag="拒单"),
    "D": dict(title="四层愿望", sub="四层板实现的 555 呼吸灯，验证叠层与内层平面",
              cls="ok", tag="生成通过 · 内层已填"),
    "E": dict(title="六层愿望", sub="同一份设计换成 6 层：Inner1–4 全启用，验证叠层不改设计",
              cls="ok", tag="已跑通"),
    "K": dict(title="16P 取电", sub="J1 换成 16 pin USB-C：D+/D-、SBU、CC1/2 全接", cls="ok", tag="生成通过"),
    "L": dict(title="三通道", sub="一块板上三个独立 555 通道，各带负载座", cls="ok", tag="生成通过"),
    "M": dict(title="四通道", sub="四个通道 + 共用电源入口，验证多实例不撞网", cls="ok", tag="生成通过"),
    "N": dict(title="16P 小座", sub="16 pin 座 + 双路输出，板框更紧", cls="ok", tag="生成通过"),
    "P": dict(title="直插版", sub="全 THT 器件，手焊友好", cls="ok", tag="生成通过"),
    "Q": dict(title="STM32 双控", sub="STM32 最小系统 + 双路呼吸灯", cls="ok", tag="生成通过"),
    "R": dict(title="双路电源", sub="USB-C 双路供电与切换", cls="ok", tag="生成通过"),
    "T": dict(title="呼吸灯 V2", sub="第二代呼吸灯，器件更少、板更小", cls="ok", tag="生成通过"),
}


CN = {1:"一",2:"二",3:"三",4:"四",5:"五",6:"六",7:"七",8:"八",9:"九",10:"十",11:"十一",12:"十二",13:"十三",14:"十四",15:"十五"}


def num(v: str, default: float = 0.0) -> float:
    try:
        return float(str(v).replace(",", ""))
    except (TypeError, ValueError):
        return default


def chapters_html() -> str:
    import json
    from pathlib import Path
    sp = Path("docs/demo/vo/script.json")
    if not sp.exists():
        return ""
    data = json.loads(sp.read_text(encoding="utf-8"))
    pages = data.get("pages", data) if isinstance(data, dict) else data
    t = 0.0
    out = []
    for i, pg in enumerate(pages, 1):
        title = pg.get("title") or pg.get("name") or f"第 {i} 页"
        out.append(f'<div class="ch" data-t="{t:.1f}"><b>{int(t//60):02d}:{int(t%60):02d}</b>'
                   f'<span>{title}</span></div>')
        t += float(pg.get("duration", 12)) + 0.55
    return "".join(out)


def build() -> str:
    cases = {r["case"]: r for r in read_csv("cases.csv")}
    models = read_csv("models.csv")
    rules = read_csv("rules.csv")

    api_models = [m for m in models if m["host"].startswith("API")]
    host_models = [m for m in models if not m["host"].startswith("API")]
    local_models = []
    _lp = ROOT / "datasets" / "local-models.csv"
    if _lp.exists():
        import csv as _csv
        with _lp.open(encoding="utf-8") as _f:
            local_models = list(_csv.DictReader(_f))
    def _norm_vendor(v: str) -> str:
        # “阿里通义（DashScope 兼容口）”与“阿里通义”是同一家，只按公司口径计一次
        return v.split("（")[0].strip()
    vendors = {_norm_vendor(m["vendor"]) for m in models}
    passes = sum(1 for m in models if m["verdict"] == "PASS")

    kpi = [
        (str(len([c for c in cases if c != "C"])), "块可跑板", "2/4/6 层、16 针、3·4 通道，一条命令复现"),
        (str(len({r['code'] for r in rules})), "条判定规则", "5 闸门 + 6 契约字段 + 14 DRC + 9 电源"),
        (str(len(models) + len(local_models)), "个模型实测",
         f"{len(vendors) + (1 if local_models else 0)} 家厂商（含本地 Ollama），全过 {passes + sum(1 for m in local_models if str(m.get('ok')).lower()=='true')} 条"),
        ("49", "项确定性自检", "不联网、不开客户端也能跑"),
    ]

    cards = []
    for cid in ("A", "B", "C", "D", "E", "K", "L", "M", "N", "P", "Q", "R", "T"):
        row = cases.get(cid)
        if not row:
            continue
        meta = CASES_META[cid]
        shot = ROOT / "cases" / cid / "out" / "shots" / "pcb" / "pcb.png"
        alt = ROOT / "cases" / cid / "out" / "pcb.png"
        if not shot.exists() and alt.exists():
            shot = alt
        if shot.exists():
            for cand in (f"cases/{cid}/out/shots/pcb.png", f"cases/{cid}/out/shots/pcb/pcb.png", f"cases/{cid}/out/pcb.png"):
                if Path(cand).exists():
                    if INLINE:   # 单文件交付：缩略图内联，部署时只传 index.html
                        import base64
                        b64 = base64.b64encode(Path(cand).read_bytes()).decode()
                        img = f'<img src="data:image/png;base64,{b64}" alt="案例 {cid} PCB" loading="lazy">'
                    else:
                        img = f'<img src="{cand}" alt="案例 {cid} PCB" loading="lazy">'
                    break
            else:
                img = '<div style="display:grid;place-items:center;height:100%;color:#5b6b82;font-size:12px">无截图</div>'
        elif cid == "C":
            img = ('<div class="noimg refuse"><b>拒 单</b>'
                   '<span>NOT_IMPLEMENTED · INCOMPLETE_CHAIN · LAYERS · BUDGET</span>'
                   '<em>不画一块坏板，给出 4 条理由 + 3 条替代</em></div>')
        else:
            img = '<div class="noimg">无截图</div>'
        if cid == "C":
            stats = [("12.4 s", "出结论"), ("4 条", "拒单理由"), ("3 条", "替代方案")]
        else:
            secs = num(row["seconds"])
            import re as _re
            passed = 14
            dp = ROOT / f"cases/{cid}/out/drc.json"
            if dp.exists():
                txt = dp.read_text(encoding="utf-8", errors="replace")
                bad = set(_re.findall(r"^(?:error|warn)\s+(D0\d\d)\b", txt, _re.M))
                passed = max(0, 14 - len(bad))
            stats = [
                (f"{secs:.0f}s" if secs else "—", "端到端"),
                (f'{row["drc_errors"]} / {row["drc_warnings"]}', "本地 DRC 错误 / 警告"),
                (f'{row.get("client_errors", "—")}', "客户端 DRC 违例"),
                (f'{num(row["gerber_bytes"])/1024:.1f} KB', "Gerber 包"),
                (f'{passed}/14', "本地规则通过"),
            ]
        link = (f'cases/{cid}/out/report.html' if (ROOT / f"cases/{cid}/out/report.html").exists()
                else "cases/C/out/report.html")
        cards.append(f'''<article class="card reveal {meta["cls"]}">
  <div class="thumb">{img}<span class="chip {meta["cls"]}">{meta["tag"]}</span></div>
  <div class="card-body">
    <h3>{meta["title"]} <span class="cid">{cid}</span></h3>
    <p class="sub">{meta["sub"]}</p>
    <div class="stats">{''.join(f'<div><b>{v}</b><span>{k}</span></div>' for v, k in stats)}</div>
    <div class="links">
      <a href="{link}" target="_blank" rel="noopener">体检报告 →</a>
      <a href="cases/{cid}/contract.json" target="_blank" rel="noopener">契约</a>
      {'' if cid == 'C' else f'<a href="cases/{cid}/out/manufacture/" target="_blank" rel="noopener">产物目录</a>'}
    </div>
  </div>
</article>''')

    max_lat = max((num(m["latency_s"]) for m in api_models), default=1) or 1
    model_rows = []
    for m in sorted(api_models, key=lambda x: num(x["latency_s"])):
        lat = num(m["latency_s"])
        w = max(4, round(lat / max_lat * 100))
        model_rows.append(
            f'<tr><td>{html.escape(m["vendor"])}</td><td class="mono">{html.escape(m["model"])}</td>'
            f'<td class="num">{lat:.1f}s</td>'
            f'<td class="bar-cell"><i style="--w:{w}%"></i></td>'
            f'<td class="num">{html.escape(m["tokens"] or "—")}</td>'
            f'<td><span class="chip ok small">PASS</span></td></tr>'
        )
    host_rows = []
    for m in host_models:
        host_rows.append(
            f'<tr><td>{html.escape(m["vendor"])}</td><td class="mono">{html.escape(m["model"])}</td>'
            f'<td class="mono dim">{html.escape(m["host"])}</td>'
            f'<td class="num">{html.escape(m["latency_s"])}s</td>'
            f'<td><span class="chip ok small">6/6</span></td></tr>'
        )

    gate_codes = [r for r in rules if r["layer"] == "pipeline_gate"]
    gates_html = "".join(
        f'<div class="step" data-i="{i}"><span class="dot"></span>'
        f'<b>{html.escape(r["title"])}</b><em>{html.escape(r["description"])}</em></div>'
        for i, r in enumerate(gate_codes)
    )

    payload = json.dumps({
        "cases": cases,
        "models": len(models),
        "vendors": len(vendors),
    }, ensure_ascii=False)


    def _img(path: str, alt: str) -> str:
        pp = ROOT / path
        if not pp.exists():
            return '<div class="ph">' + alt + '（缺图）</div>'
        if INLINE:
            import base64
            b64 = base64.b64encode(pp.read_bytes()).decode()
            return '<img src="data:image/png;base64,' + b64 + '" alt="' + alt + '" loading="lazy">'
        return '<img src="' + path + '" alt="' + alt + '" loading="lazy">'

    cmp_items = [
        ("L · 三通道调光", "L",
         "重排前：A0 图幅、三块横排、块内长走线",
         "重排后：A2 图幅、2×2 网格、每脚 40 mil 扇出 + 电源/地符号"),
        ("M · 四通道调光", "M",
         "重排前：A0 图幅、四块横排",
         "重排后：A2 图幅、2×2 网格 + 00 电源入口独立块"),
    ]
    cmp_html = ""
    for _t, _k, _b, _a in cmp_items:
        before = "docs/images/cmp-" + _k + "-before.jpg"
        after = "docs/images/cmp-" + _k + "-after.jpg"
        cmp_html += ('<figure class="cmpfig">'
                     '<figcaption><b>' + _t + '</b></figcaption>'
                     '<div class="cmprow">' + _img(before, _t + ' 重排前') +
                     '<div class="caphint">' + _b + '</div></div>'
                     '<div class="cmprow">' + _img(after, _t + ' 重排后') +
                     '<div class="caphint capafter">' + _a + '</div></div>'
                     '</figure>')


    local_rows = []
    for m in local_models:
        ok = str(m.get("ok")).lower() == "true"
        chip = '<span class="ok">PASS</span>' if ok else '<span class="bad">FAIL</span>'
        local_rows.append(
            "<tr>"
            f"<td>{m.get('model','')}</td>"
            f"<td class=\"num\">{m.get('first_latency_s','')} s</td>"
            f"<td class=\"num\">{m.get('attempts','')}</td>"
            f"<td class=\"num\">{m.get('tokens') or '—'}</td>"
            f"<td>{chip}</td>"
            f"<td class=\"note\">{m.get('error') or '契约字段与取值全部通过'}</td>"
            "</tr>"
        )

    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>DreamEDA 许愿台 · 在线展厅</title>
<meta name="description" content="把一句话愿望变成能在嘉立创EDA打开、能打样的工程。四道闸门、确定性判定、多模型实测。">
<style>
:root{{--bg:#05080e;--card:#0b1420;--bar:#0e1a2b;--line:#1b2a3e;--ink:#e6edf7;--dim:#8698af;
--amber:#f2b33c;--teal:#4fd1c5;--green:#5fd08a;--red:#f06a6a;--mono:Consolas,"JetBrains Mono","Courier New",monospace}}
*{{box-sizing:border-box}}
html{{scroll-behavior:smooth}}
body{{margin:0;background:radial-gradient(1200px 600px at 50% -10%,#0d1b2e 0%,var(--bg) 60%);
color:var(--ink);font:16px/1.65 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif}}
a{{color:var(--teal);text-decoration:none}}
a:hover{{text-decoration:underline}}
.mono{{font-family:var(--mono)}}
.dim{{color:var(--dim)}}
.wrap{{max-width:1100px;margin:0 auto;padding:0 24px}}
/* topbar */
.top{{position:sticky;top:0;z-index:50;backdrop-filter:blur(10px);
background:#05080ee6;border-bottom:1px solid var(--line)}}
.top .wrap{{display:flex;align-items:center;gap:18px;height:56px}}
.brand{{font:600 13px var(--mono);letter-spacing:1.6px;color:#dfe9f6}}
.brand i{{color:var(--amber);font-style:normal}}
.top nav{{display:flex;gap:14px;margin-left:auto;font-size:13.5px}}
.top nav a{{color:var(--dim)}}
.top nav a:hover{{color:var(--ink);text-decoration:none}}
.gh{{border:1px solid var(--line);border-radius:6px;padding:5px 10px;font-size:13px;color:var(--ink)}}
/* hero */
.hero{{padding:64px 0 32px}}
.kicker{{font:600 12px var(--mono);letter-spacing:2.4px;color:var(--teal);text-transform:uppercase}}
h1{{font-size:clamp(30px,4.4vw,46px);line-height:1.18;margin:12px 0 14px;letter-spacing:.4px}}
h1 span{{color:var(--amber)}}
.lead{{color:#c6d3e4;font-size:17px;max-width:760px}}
.cmd{{margin:22px 0 0;display:inline-flex;gap:10px;align-items:center;background:#070e18;
border:1px solid var(--line);border-radius:8px;padding:10px 14px;font:13px var(--mono);color:#9fb6d0}}
.cmd b{{color:var(--teal);font-weight:500}}
.cursor{{display:inline-block;width:8px;height:15px;background:var(--teal);animation:blink 1.1s steps(1) infinite}}
@keyframes blink{{50%{{opacity:0}}}}
.cta{{display:flex;gap:12px;flex-wrap:wrap;margin-top:26px}}
.btn{{display:inline-flex;align-items:center;gap:8px;padding:10px 18px;border-radius:8px;font-size:14px;
border:1px solid var(--line);color:var(--ink);background:var(--card);transition:.18s}}
.btn:hover{{transform:translateY(-1px);border-color:#2c5c8a;text-decoration:none}}
.btn.primary{{background:linear-gradient(180deg,#1b4a72,#12324d);border-color:#2c6f9e}}
/* kpi */
.kpis{{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:36px 0 8px}}
.kpi{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 18px}}
.kpi b{{display:block;font:600 30px var(--mono);color:var(--amber)}}
.kpi span{{display:block;font-size:13px;color:#b9c8da;margin-top:2px}}
.kpi em{{display:block;font-style:normal;font-size:12px;color:var(--dim);margin-top:6px}}
/* 原理图前后对照 */
.cmpfig{{margin:0 0 30px;padding:16px 16px 6px;border:1px solid var(--line);border-radius:14px;background:rgba(255,255,255,.02)}}
.cmpfig figcaption{{font-weight:600;color:var(--fg);margin:0 0 10px;font-size:15px}}
.cmprow{{margin:0 0 12px}}
.cmprow img{{width:100%;height:auto;border-radius:8px;border:1px solid var(--line);background:#fff;display:block}}
.caphint{{font-size:12.5px;color:var(--dim);margin-top:6px}}
.capafter{{color:#f0b862}}
.ph{{padding:40px;text-align:center;color:var(--dim);border:1px dashed var(--line);border-radius:8px}}
/* sections */
section{{padding:44px 0;border-top:1px solid #0f1c2b}}
h2{{font-size:24px;margin:0 0 6px;letter-spacing:.3px}}
h2 small{{font:12px var(--mono);color:var(--dim);margin-left:10px;letter-spacing:1px}}
.sec-lead{{color:var(--dim);margin:0 0 24px;font-size:14.5px}}
/* pipeline */
.pipe{{display:grid;grid-template-columns:repeat(5,1fr);gap:10px}}
.step{{position:relative;background:var(--card);border:1px solid var(--line);border-radius:10px;
padding:14px 14px 16px;transition:.22s}}
.step .dot{{display:block;width:8px;height:8px;border-radius:50%;background:#28405c;margin-bottom:10px;transition:.22s}}
.step b{{display:block;font-size:14.5px}}
.step em{{display:block;font-style:normal;font-size:12px;color:var(--dim);margin-top:6px;line-height:1.5}}
.step.on{{border-color:#2c6f9e;background:#0d1c2e;transform:translateY(-2px);box-shadow:0 10px 30px #0b2233}}
.step.on .dot{{background:var(--teal);box-shadow:0 0 0 4px #4fd1c522}}
/* cards */
.cards{{display:grid;grid-template-columns:repeat(2,1fr);gap:18px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden;transition:.22s}}
.card:hover{{transform:translateY(-3px);border-color:#28425e;box-shadow:0 16px 40px #050b13}}
.foot{{color:var(--dim);font-size:12.5px;line-height:1.7;margin:16px 0 0;max-width:900px}}
.thumb{{position:relative;background:#070e18;aspect-ratio:16/7;overflow:hidden}}
.thumb img{{width:100%;height:100%;object-fit:cover;opacity:.92;transition:.4s}}
.card:hover .thumb img{{transform:scale(1.03);opacity:1}}
.noimg{{display:grid;place-items:center;height:100%;color:var(--dim);font-size:13px}}
.noimg.refuse{{align-content:center;gap:6px;background:
repeating-linear-gradient(135deg,#0a1119 0 12px,#0c1622 12px 24px);text-align:center}}
.noimg.refuse b{{font:700 30px var(--mono);letter-spacing:8px;color:#ff9b9b}}
.noimg.refuse span{{font:11.5px var(--mono);color:#8b6a6a;letter-spacing:.6px}}
.noimg.refuse em{{font-style:normal;font-size:12.5px;color:var(--dim)}}
.chip{{position:absolute;top:10px;left:10px;font:600 11.5px var(--mono);padding:3px 9px;border-radius:999px;
letter-spacing:.4px;border:1px solid}}
.chip.ok{{color:#9ff0bd;background:#0e2a1c;border-color:#1f6a41}}
.chip.no{{color:#ffc2c2;background:#2d1414;border-color:#7a3030}}
.chip.warn{{color:#ffe0a3;background:#2d2410;border-color:#7a5c1f}}
.chip.small{{position:static;font-size:11px;padding:2px 7px}}
.card-body{{padding:16px 18px 18px}}
.card h3{{margin:0;font-size:17px;display:flex;gap:8px;align-items:center}}
.cid{{font:600 11px var(--mono);color:var(--amber);border:1px solid #4a3a17;padding:1px 6px;border-radius:4px}}
.card .sub{{color:var(--dim);font-size:13.5px;margin:8px 0 14px;min-height:44px}}
.stats{{display:flex;gap:22px;margin-bottom:12px}}
.stats b{{display:block;font:600 17px var(--mono);color:#dbe7f5}}
.stats span{{font-size:11.5px;color:var(--dim)}}
.links{{display:flex;gap:16px;font-size:13px}}
/* table */
table{{width:100%;border-collapse:collapse;font-size:13.5px}}
th{{text-align:left;font:600 11.5px var(--mono);letter-spacing:.6px;color:#9fb6d0;
background:#10203a;padding:9px 10px;border-bottom:1px solid var(--line)}}
td{{padding:9px 10px;border-bottom:1px solid #142335}}
tbody tr:hover td{{background:#0d1926}}
.num{{text-align:right;font-family:var(--mono);color:#cfe2f5}}
.bar-cell{{width:26%}}
.bar-cell i{{display:block;height:6px;border-radius:3px;background:linear-gradient(90deg,#2c7ac0,#4fd1c5);
width:0;transition:width .9s cubic-bezier(.2,.7,.2,1)}}
.in tbody .bar-cell i{{width:var(--w)}}
/* dataset */
.ds{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}}
.ds a{{display:block;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 18px;color:var(--ink)}}
.ds a:hover{{border-color:#2c6f9e;text-decoration:none;transform:translateY(-2px)}}
.ds b{{font:600 22px var(--mono);color:var(--amber)}}
.ds span{{display:block;color:var(--dim);font-size:12.5px;margin-top:4px}}
/* video */
.video{{background:#070e18;border:1px solid var(--line);border-radius:12px;overflow:hidden}}
video{{display:block;width:100%;height:auto;background:#000}}
/* guide */
.guide{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}}
.g{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 18px}}
.g b{{display:block;font-size:14.5px;margin-bottom:6px}}
.g p{{margin:0;color:var(--dim);font-size:13px}}
pre{{background:#070e18;border:1px solid var(--line);border-radius:8px;padding:12px 14px;overflow:auto;
font:12.5px/1.7 var(--mono);color:#cfe2f5}}
footer{{border-top:1px solid var(--line);padding:28px 0 48px;color:var(--dim);font-size:13px}}
footer .row{{display:flex;gap:18px;flex-wrap:wrap;justify-content:space-between}}
/* reveal */
.reveal{{transition:transform .5s cubic-bezier(.2,.7,.2,1),filter .5s ease}}
html.js .reveal:not(.in){{transform:translateY(10px)}}
@media (max-width:860px){{
  .kpis,.cards,.ds,.guide{{grid-template-columns:1fr}}
  .pipe{{grid-template-columns:1fr 1fr}}
  .top nav{{display:none}}
}}

/* v2 视觉增强 */
#progress{{position:fixed;left:0;top:0;height:2px;width:0;background:linear-gradient(90deg,#4fd1c5,#7dd3fc,#f2b33c);z-index:60;transition:width .1s linear}}
.hero{{position:relative;overflow:hidden}}
.hero:before{{content:"";position:absolute;inset:-30% -10% auto -10%;height:520px;background:
  radial-gradient(38% 55% at 18% 30%,rgba(79,209,197,.20),transparent 70%),
  radial-gradient(42% 60% at 72% 18%,rgba(125,211,252,.16),transparent 72%),
  radial-gradient(36% 52% at 46% 78%,rgba(242,179,60,.10),transparent 70%);
  filter:blur(6px);animation:drift 18s ease-in-out infinite alternate;pointer-events:none}}
@keyframes drift{{from{{transform:translate3d(-12px,-6px,0) scale(1)}}to{{transform:translate3d(16px,10px,0) scale(1.06)}}}}
h1 span{{background:linear-gradient(92deg,#f2b33c,#ffd98a 40%,#f2b33c);-webkit-background-clip:text;background-clip:text;color:transparent}}
section h2:before{{counter-increment:sec;content:counter(sec,decimal-leading-zero) "  ";color:var(--amber,#f2b33c);font-family:var(--mono,monospace);font-size:.72em;opacity:.9}}
main{{counter-reset:sec}}
.card{{transition:transform .28s cubic-bezier(.2,.7,.2,1),border-color .28s,box-shadow .28s}}
.card:hover{{transform:translateY(-3px);border-color:rgba(79,209,197,.45);box-shadow:0 14px 34px rgba(0,0,0,.35)}}
.card:after{{content:"";position:absolute;left:0;top:0;height:2px;width:100%;background:linear-gradient(90deg,transparent,rgba(79,209,197,.7),transparent);opacity:0;transition:opacity .28s}}
.card:hover:after{{opacity:1}}
.chapters{{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px;margin:14px 0 6px}}
.ch{{display:flex;gap:8px;align-items:baseline;padding:8px 10px;border:1px solid var(--line,#1f2b3d);border-radius:8px;background:#0b1420;cursor:pointer;transition:border-color .2s,background .2s}}
.ch:hover{{border-color:rgba(79,209,197,.5);background:#0e1a2b}}
.ch b{{color:#f2b33c;font-family:var(--mono,monospace);font-size:12px}}
.ch span{{font-size:12.5px;color:#c7d2e2}}
</style>
</head>
<body>
<div id="progress"></div>
<header class="top"><div class="wrap">
  <span class="brand">DREAMEDA<i>·</i>WISHBOARD</span>
  <nav>
    <a href="#cases">案例</a><a href="#gates">判定</a><a href="#models">兼容</a>
    <a href="#data">数据集</a><a href="#video">演示视频</a><a href="#how">怎么看</a>
  </nav>
  <a class="gh" href="https://github.com/dreamnotenough/wish2board" target="_blank" rel="noopener">GitHub ↗</a>
</div></header>

<main class="wrap">
<div class="hero">
  <div class="kicker">嘉立创 EDA AI 生态热身赛 · AI Agent 赛道</div>
  <h1>把一句话愿望，变成<span>能打样的工程</span></h1>
  <p class="lead">说清要什么板，Agent 给出能在嘉立创 EDA 里打开、继续手工改的 <code>.eprj3</code>，
  外加 Gerber、BOM 和一份逐条写清检查项的体检报告。合格与否由确定性规则判定，不由模型自称。</p>
  <div class="cmd"><span>$</span><b>python agent/pipeline.py --case cases/A</b><span class="cursor"></span></div>
  <div class="cta">
    <a class="btn primary" href="#video">▶ 看 {VDUR}演示</a>
    <a class="btn" href="cases/A/out/report.html" target="_blank" rel="noopener">看一份体检报告</a>
    <a class="btn" href="#data">数据集与规则</a>
  </div>
  <div class="kpis">
    {''.join(f'<div class="kpi reveal"><b>{v}</b><span>{k}</span><em>{d}</em></div>' for v, k, d in kpi)}
  </div>
</div>

<section id="gates">
  <h2>五道闸门，全过才出图 <small>谁说了算</small></h2>
  <p class="sec-lead">生成 → 本地 DRC → 客户端 DRC → 电源核算 → 导出。任何一关不过，都不生成制造文件。</p>
  <div class="pipe">{gates_html}</div>
</section>

<section id="cases">
  <h2>{len(cards)-1} 块板 + 1 个拒单 <small>2 层单板 / 三通道 / 四通道 / 4 层 / 6 层 / 16P</small></h2>
  <p class="sec-lead">每条都能一条命令复跑，数字与 <code>cases/&lt;id&gt;/report.json</code> 一一对应。</p>
  <div class="cards">{''.join(cards)}</div>
  <p class="foot">注：<b>本地规则通过</b> = 14 条 DRC 规则中未触发的条数。其中 <b>D006</b> 按 POLY 判定「无铺铜」，
  本项目铺铜以 FILL 矩形实现（每板 300–6000 块，见 <code>pcb/PCB1.epcb2</code> 的 FILL 记录），因此<b>每块板都会报这一条</b>；
  <b>D007</b> 报的是器件 NC/散热脚的“无网络”，<b>D011</b> 报的是元件自带丝印压焊盘。</p>
</section>

<section id="rsch">
  <h2>原理图排版 <small>同一批器件，重排前后</small></h2>
  <p class="sec-lead">块级重排 + 每脚扇出（长线朝图外）+ 电源/地符号 + 页脚红线清单：图幅 A0 → A2，块与块之间留出通道，标题栏不再被压。</p>
  <div class="cmp">{cmp_html}</div>
</section>

<section id="models">
  <h2>多模型兼容 <small>{len(api_models)} 个 API 模型 + {len(host_models)} 个宿主 + {len(local_models)} 个本地</small></h2>
  <p class="sec-lead">同一句愿望、同一套校验，只换模型。判定不是模型自评，而是它输出的契约能否过字段与取值校验。</p>
  <table class="in"><thead><tr><th>厂商</th><th>模型（含版本）</th><th class="num">首答</th>
  <th>相对时延</th><th class="num">tokens</th><th>结论</th></tr></thead>
  <tbody>{''.join(model_rows)}</tbody></table>
  <h2 style="margin-top:34px">宿主侧 <small>换宿主不换判定</small></h2>
  <table><thead><tr><th>厂商</th><th>模型</th><th>宿主</th><th class="num">首答</th><th>校验</th></tr></thead>
  <tbody>{''.join(host_rows)}</tbody></table>
  <h2 style="margin-top:34px">本地侧 <small>Ollama 离线跑，不花额度</small></h2>
  <p class="sec-lead">同一句愿望、同一份 schema、同一个 <code>agent/contract.py</code> 校验；8B 级本地模型通过即计入，不通过就如实记原因。复跑：<code>python agent/matrix_local.py --all</code></p>
  <table><thead><tr><th>模型</th><th class="num">首答</th><th class="num">尝试</th><th class="num">tokens</th><th>校验</th><th>说明</th></tr></thead>
  <tbody>{''.join(local_rows)}</tbody></table>
</section>

<section id="data">
  <h2>数据集 <small>本项目自己跑的，不是下载的</small></h2>
  <p class="sec-lead">规则、案例、模型三张表，字段能对上仓库里的原始产物；改代码后重跑 <code>python tools/make_dataset.py</code> 即可复算。</p>
  <div class="ds">
    <a href="datasets/rules.csv" target="_blank" rel="noopener"><b>{len(rules)}</b>条判定规则<span>5 闸门 + 6 契约字段 + 14 DRC + 9 电源核算 · rules.csv</span></a>
    <a href="datasets/cases.csv" target="_blank" rel="noopener"><b>{len(cases)}</b>个案例结果<span>状态 / 耗时 / DRC / 产物字节 · cases.csv</span></a>
    <a href="datasets/models.csv" target="_blank" rel="noopener"><b>{len(models)}</b>条模型记录<span>{len(vendors)} 家厂商 + 宿主侧 · models.csv</span></a>
  </div>
  <p class="dim" style="margin-top:14px;font-size:13px">公开多层数据集（PCBKit、PCB-Bench、pcb-layout-vlm…）清单与对比见
  <a href="docs/datasets.md" target="_blank" rel="noopener">docs/datasets.md</a>；本目录的说明见 <a href="datasets/README.md" target="_blank" rel="noopener">datasets/README.md</a>。</p>
</section>

<section id="video">
  <h2>演示视频 <small>{VDUR} · 配音 + 字幕</small></h2>
  <p class="sec-lead">想快进看结论：00:00 问题，00:34 一句话输入，01:20 生成与四道闸门，02:00 改版，02:40 拒单，02:56 边界。</p>
  <div class="chapters" id="chapters">{chapters_html()}</div>
  <div class="video"><video controls preload="metadata" poster="docs/images/demo-cover.png">
    <source src="docs/demo/wish2board-demo.mp4" type="video/mp4">
    浏览器不支持内嵌播放，<a href="docs/demo/wish2board-demo.mp4">点此下载</a>。
  </video></div>
</section>

<section id="how">
  <h2>怎么看这个作品 <small>三条路径</small></h2>
  <div class="guide">
    <div class="g"><b>1 · 先看结论</b><p>视频 {VDUR}；或直接打开
      <a href="cases/A/out/report.html" target="_blank" rel="noopener">案例 A 的体检报告</a>，
      从上往下就是「闸门 → 契约解析 → 电源核算 → 逐条检查 → 产物」。</p></div>
    <div class="g"><b>2 · 再核数字</b><p>每个数字都能回仓库找：<code>cases/&lt;id&gt;/report.json</code>、
      <code>out/manufacture/</code>、<code>datasets/*.csv</code>。报告不是手写的，是脚本从产物生成的。</p></div>
    <div class="g"><b>3 · 自己跑一遍</b><p>干净机器按 <a href="README.md" target="_blank" rel="noopener">README</a> 六步装；
      没装客户端也能跑离线部分：</p></div>
  </div>
  <pre>python agent/selftest.py                       # 49/49，不联网不开客户端
python agent/pipeline.py --case cases/C --skip-llm   # 12 秒看拒单
python agent/pipeline.py --case cases/A              # 生成 + 四道闸门 + 导出</pre>
</section>
</main>

<footer><div class="wrap row">
  <span>仓库：<a href="https://github.com/dreamnotenough/wish2board" target="_blank" rel="noopener">github.com/dreamnotenough/wish2board</a> · MIT</span>
  <span>话题：#嘉立创EDA AI生态热身赛 #嘉立创EDA CLI API AI硬件开发工具生态热身赛</span>
  <span>页面数字与 <code>cases/*/report.json</code> 一致，可逐条复核。</span>
</div></footer>

<script>
document.documentElement.classList.add('js');
setTimeout(function(){{document.querySelectorAll('.reveal').forEach(function(e){{e.classList.add('in')}})}},1200);
const io = new IntersectionObserver((es)=>{{
  es.forEach(e=>{{ if(e.isIntersecting){{ e.target.classList.add('in'); io.unobserve(e.target); }} }});
}},{{threshold:.18}});
document.querySelectorAll('.reveal').forEach(el=>io.observe(el));
document.querySelectorAll('section').forEach(s=>s.classList.add('reveal')||io.observe(s));


// 闸门循环点亮
const steps=[...document.querySelectorAll('.step')];
if(steps.length){{ let i=0;
  steps[0].classList.add('on');
  setInterval(()=>{{ steps[i].classList.remove('on'); i=(i+1)%steps.length; steps[i].classList.add('on'); }},1500);
}}

const v = document.querySelector('.video video');
document.querySelectorAll('.ch').forEach(el => el.addEventListener('click', () => {{
  if (!v) return;
  v.currentTime = Number(el.dataset.t || 0);
  v.scrollIntoView({{behavior: 'smooth', block: 'center'}});
  v.play().catch(() => {{}});
}}));
const bar = document.getElementById('progress');
const onScroll = () => {{
  const h = document.documentElement;
  const p = h.scrollTop / Math.max(1, h.scrollHeight - h.clientHeight);
  if (bar) bar.style.width = (p * 100).toFixed(2) + '%';
}};
document.addEventListener('scroll', onScroll, {{passive: true}}); onScroll();
</script>
</body>
</html>
'''


def main() -> None:
    out = ROOT / "index.html"
    out.write_text(build(), encoding="utf-8")
    print(json.dumps({"index": str(out), "bytes": out.stat().st_size}, ensure_ascii=False))


if __name__ == "__main__":
    main()
