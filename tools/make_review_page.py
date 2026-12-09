#!/usr/bin/env python3
"""生成静态「评审台」页：一个 HTML 把 diff、审计、多模型评审、换件计划、放大图串起来。"""
from __future__ import annotations
import html, json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "review" / "index.html"
CASES = ["A", "B", "C", "D", "E", "K", "L", "M", "N"]


def load(p: pathlib.Path):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def case_row(cid: str) -> dict:
    d = load(ROOT / "cases" / cid / "design.json")
    note = load(ROOT / "cases" / cid / "out" / "finish-note.json")
    rep = load(ROOT / "cases" / cid / "report.json")
    build = load(ROOT / "cases" / cid / "out" / "build.json")
    pcb = (build.get("pcb") or {}) if isinstance(build, dict) else {}
    steps = (rep.get("steps") or {}) if isinstance(rep, dict) else {}
    audit = load(ROOT / "cases" / cid / "out" / "audit.json")
    return {
        "id": cid,
        "layers": (d.get("board") or {}).get("layers", 2),
        "parts": len(d.get("parts") or []),
        "tracks": note.get("tracks") or pcb.get("tracks"),
        "vias": note.get("vias") or pcb.get("vias"),
        "fills": ((note.get("fills_outer") or 0) + (note.get("fills_inner") or 0)) or note.get("fills"),
        "drc": ((note.get("drc_local") or note.get("local_drc") or {}).get("errors")
                if note else (steps.get("drc_local") or {}).get("errors")),
        "status": rep.get("status") or note.get("status"),
        "refused": cid == "C",
    }


def main() -> int:
    rows = [case_row(c) for c in CASES]
    panel = load(ROOT / "cases" / "A" / "panel.json")
    merged = panel.get("merged") or {}
    sw = []
    for p in sorted((ROOT / "cases" / "S").glob("swap-*.json")):
        j = load(p)
        sw.append({"name": p.stem.replace("swap-", ""), "verdict": j.get("verdict"),
                   "from": (j.get("from") or {}).get("name"), "to": (j.get("to") or {}).get("name"),
                   "changed": (j.get("summary") or {}).get("changed"), "png": p.with_suffix(".png").name})

    def esc(x):
        return html.escape(str(x)) if x is not None else "—"

    body = []
    body.append("""<header><div class="brand">DREAMEDA · WISHBOARD</div>
    <nav><a href="#cases">工程</a><a href="#panel">多模型评审</a><a href="#swap">换件判定</a><a href="#ir">语义差分</a><a href="#art">图与审计</a></nav></header>""")
    body.append("<h1>评审台：八块板、两份评审、三份换件判定</h1>")
    body.append("<p class='sub'>本页只读（A/B/D/E/K/L/M/N 八块板 + C 拒单）：数字全部来自 <code>cases/&lt;id&gt;/</code> 下的 JSON 与 PNG，可逐条点开核对。"
                "判定权在 DRC 与规则层，模型只负责提意见，且意见必须带可解析的证据路径。</p>")

    body.append("<h2 id='cases'>一、工程与检查</h2><table class='t'><tr><th>案例</th><th>层数</th><th>器件</th>"
                "<th>布线</th><th>过孔</th><th>铺铜块</th><th>本地 DRC 错误</th><th>审计</th><th>产物</th></tr>")
    for r in rows:
        art = f"<a href='../../cases/{r['id']}/out/manufacture/'>制造文件</a>" if not r["refused"] else "<span class='mut'>拒单，不出图</span>"
        if r["refused"]:
            body.append(f"<tr><td><b>{r['id']}</b> 不可行愿望</td><td colspan='6' class='mut'>5 元 4 层 + PD 100W 与 3.3V 降压：拒单，给 4 条理由 + 3 条替代</td>"
                        f"<td class='ok'>—</td><td>{art}</td></tr>")
            continue
        body.append(f"<tr><td><b>{r['id']}</b></td><td>{r['layers']}</td><td>{r['parts']}</td><td>{esc(r['tracks'])}</td>"
                    f"<td>{esc(r['vias'])}</td><td>{esc(r['fills'])}</td><td class='{'ok' if not r['drc'] else 'bad'}'>{esc(r['drc'])}</td>"
                    f"<td><a href='audit-{r['id']}.md'>audit-{r['id']}.md</a></td><td>{art}</td></tr>")
    body.append("</table>")

    body.append(left := f"""<h2 id='panel'>二、多模型评审（案例 A）</h2>
<p class='sub'>参与 {esc(merged.get('models_ok'))} 个模型；能否下单多数判 <b>{esc(merged.get('order_verdict'))}</b>
（能 {esc((merged.get('order_votes') or {}).get('true'))} / 不能 {esc((merged.get('order_votes') or {}).get('false'))} /
不确定 {esc((merged.get('order_votes') or {}).get('null'))}）；最弱环节
{esc('、'.join(f"{k}×{n}" for k, n in (merged.get('weakest') or [])) or '—')}。
有据 {esc(merged.get('supported'))} 条，无据 {esc(merged.get('unsupported'))} 条，与事实矛盾 {esc(merged.get('contradicted'))} 条。
完整表：<a href='../../cases/A/panel.md'>cases/A/panel.md</a>（本页只列前三条）。</p>
<table class='t'><tr><th>风险</th><th>级别</th><th>证据</th><th>核对</th><th>建议</th></tr>""")
    for x in (merged.get("risks") or [])[:3]:
        mark = "有据" if x.get("supported") else ("与事实矛盾" if x.get("contradicted") else "无据")
        cls = "ok" if x.get("supported") else "bad"
        body.append(f"<tr><td>{esc(x.get('item'))}</td><td>{esc(x.get('severity'))}</td><td><code>{esc(x.get('evidence'))}</code></td>"
                    f"<td class='{cls}'>{mark}</td><td>{esc(x.get('suggestion'))}</td></tr>")
    body.append("</table>")

    import sys as _sys
    _sys.path.insert(0, str(ROOT / "agent"))
    import ir as _ir

    d = _ir.diff_ir(_ir.build_ir("A"), _ir.build_ir("B"))
    body.append("<h2 id='ir'>二·五、语义差分（A→B 到底改了什么）</h2>")
    body.append("<p class='mut'>不看像素、不看 raw diff：按位号与网络名对齐后，只有这些变化。</p>")
    body.append("<table class='t'><tr><th>类型</th><th>对象</th><th>变化</th></tr>")
    for ref in d["added"]:
        body.append(f"<tr><td>新增</td><td class='mono'>{esc(ref)}</td><td>—</td></tr>")
    for ref in d["removed"]:
        body.append(f"<tr><td>删除</td><td class='mono'>{esc(ref)}</td><td>—</td></tr>")
    for c in d["changed"]:
        bits = []
        if "value" in c:
            bits.append(f"值 {esc(c['value'][0])} → {esc(c['value'][1])}")
        if "moved_mil" in c:
            bits.append(f"挪动 {esc(c['moved_mil'])}")
        if "pins" in c:
            bits.append("引脚网络变了")
        body.append(f"<tr><td>修改</td><td class='mono'>{esc(c['ref'])}</td><td>{'；'.join(bits)}</td></tr>")
    for net, ch in d["nets"]["changed"].items():
        body.append(f"<tr><td>网络</td><td class='mono'>{esc(net)}</td>"
                    f"<td class='mono'>{esc(ch['was'])} → {esc(ch['now'])}</td></tr>")
    body.append("</table>")
    body.append(f"<p>板框未变：<b>{'是' if d['same_board_size'] else '否'}</b>"
                f"（锁项 board_outline / part_placement 的判定依据）。复现：<code>python agent/ir.py --diff A B</code></p>")

    body.append("<h2 id='swap'>三、换件判定（引脚级）</h2><div class='grid'>")
    for s in sw:
        cls = "ok" if s["verdict"] == "allowed" else "bad"
        body.append(f"<figure><img src='../../cases/S/{s['png']}' alt='{esc(s['name'])}'>"
                    f"<figcaption><b>{esc(s['from'])} → {esc(s['to'])}</b>"
                    f"<span class='{cls}'>{'可换' if s['verdict'] == 'allowed' else '拒单'}</span>"
                    f"<span class='mut'> 焊盘变化 {esc(s['changed'])}</span></figcaption></figure>")
    body.append("</div>")

    body.append("""<h2 id='art'>四、对照图与审计</h2>
<div class='grid'>
  <figure><img src='A-vs-6bdd0ad/compare.png' alt='compare'><figcaption>案例 A：丝印悬空 → 丝印贴住接口</figcaption></figure>
  <figure><img src='A-zooms.png' alt='zooms'><figcaption>四个关键区放大：J1 / J2 / U2 / U3+Q1</figcaption></figure>
</div>
<h3>复现</h3><pre>python tools/pcb_audit.py cases/A/out/pcb/PCB1.epcb2 --layers 2 --design cases/A/design.json
python tools/pcb_review.py OLD.epcb2 cases/A/out/pcb/PCB1.epcb2 --old-png old.png --new-png cases/A/out/pcb.png --out docs/review/A-vs-6bdd0ad
python agent/panel.py --case cases/A --models "" --external "cases/A/panel-trae.json=DeepSeek-V4.1-Flash（Trae CN）" --external "cases/A/panel-trae-glm.json=GLM-5.3-Flash（Trae CN）"</pre>
<p class='mut'>说明：本轮 DashScope 兼容口额度用尽（HTTP 401 该令牌额度已用尽），这两份评审由本机 Trae CN 的 DeepSeek-V4.1-Flash 与 GLM-5.3-Flash 各自独立完成，再走同一套证据合并；额度恢复后可用同一命令跑 API 模型。</p>""")

    css = """body{margin:0;background:#0a1018;color:#c9d4e3;font:15px/1.7 -apple-system,'Segoe UI','Microsoft YaHei',sans-serif}
header{display:flex;justify-content:space-between;align-items:center;padding:18px 40px;border-bottom:1px solid #172130;
position:sticky;top:0;background:#0a1018ee;backdrop-filter:blur(6px)}
.brand{letter-spacing:.28em;font-size:12px;color:#8fa3bd}nav a{color:#7fa6c9;margin-left:18px;text-decoration:none;font-size:13px}
main{max-width:1180px;margin:0 auto;padding:32px 40px 80px}h1{font-size:34px;margin:18px 0 8px;color:#eef4ff}
h2{font-size:20px;margin:38px 0 10px;color:#eef4ff;border-left:3px solid #f2b33c;padding-left:10px}
.sub{color:#8fa3bd}table.t{width:100%;border-collapse:collapse;margin:12px 0;font-size:14px}
table.t th{white-space:nowrap;text-align:left;padding:10px;background:#111a26;color:#9fb2c9;font-weight:600;border-bottom:1px solid #1d2a3c}
table.t td{padding:9px 10px;border-bottom:1px solid #16202e}code{color:#9fe3c0;font-size:13px}
.ok{color:#3ec98a}.bad{color:#ef6b6b}.mut{color:#6b7d95}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}
figure{margin:0;background:#0e1622;border:1px solid #172130;border-radius:10px;overflow:hidden}
figure img{width:100%;display:block}figcaption{padding:10px 12px;font-size:13px;color:#9fb2c9}
a{color:#7fc6ea}pre{background:#0e1622;border:1px solid #172130;border-radius:8px;padding:14px;font-size:12.5px;color:#9fe3c0;overflow:auto}
footer{margin-top:48px;color:#5f728a;font-size:12px}"""
    html_doc = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<title>DreamEDA 评审台</title><style>{css}</style></head><body>
{body[0]}
<main>{''.join(body[1:])}
<footer>github.com/dreamnotenough/wish2board · #嘉立创EDA AI生态热身赛 · 本页由 tools/make_review_page.py 生成</footer></main></body></html>"""
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html_doc, encoding="utf-8")
    print(json.dumps({"out": str(OUT), "bytes": OUT.stat().st_size, "swaps": len(sw)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
