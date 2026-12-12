#!/usr/bin/env python3
"""生成参赛专题页（自包含单文件，图片内嵌 base64）。

用法：
    python tools/make_contest_page.py
产物：
    blog/contest/index.html      + blog/contest/wish2board-demo.mp4
"""
import base64
import csv
import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "blog" / "contest"
TAG = "#嘉立创EDA AI生态热身赛 #嘉立创EDA CLI API AI硬件开发工具生态热身赛"
REPO = "https://github.com/dreamnotenough/wish2board"
import os as _os
import sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from video_meta import video_meta

VDUR = video_meta()["duration_text"]
VIDEO_SRC = "wish2board-demo.mp4"  # 与页面同目录部署，避免 CDN 指向旧版本


def b64(rel: str) -> str:
    p = ROOT / rel
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()


def models() -> list[dict]:
    rows = list(csv.DictReader(open(ROOT / "datasets" / "models.csv", encoding="utf-8")))
    return rows


def case_a_numbers() -> str:
    """A 行数字现算，避免页面写死旧值。"""
    import json

    note = json.loads((ROOT / "cases" / "A" / "out" / "finish-note.json").read_text(encoding="utf-8"))
    gz = list((ROOT / "cases" / "A" / "out" / "manufacture").glob("*gerber.zip"))
    kb = gz[0].stat().st_size / 1024 if gz else 0
    cli = json.loads((ROOT / "cases" / "A" / "out" / "drc-client.json").read_text(encoding="utf-8"))
    nerr = len(cli.get("errors") or [])
    return (f"{note.get('pads')} pads · 本地 DRC {note.get('errors')} error · "
            f"客户端 DRC {'0 违例' if nerr == 0 else str(nerr) + ' 条'} · Gerber {kb:.1f} KB")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = models()
    A_NUM = case_a_numbers()
    import json as _json

    _notes = {}
    for _c in "ABDEKLMNPQRT":
        _f = ROOT / "cases" / _c / "out" / "finish-note.json"
        if _f.exists():
            _notes[_c] = _json.loads(_f.read_text(encoding="utf-8"))
    N_BOARDS = len(_notes)
    _mix = {}
    for _n in _notes.values():
        _mix[_n.get("layers")] = _mix.get(_n.get("layers"), 0) + 1
    LAYER_MIX = "、".join(f"{k} 层 {v} 块" for k, v in sorted(_mix.items()))
    PADS_A = _notes.get("A", {}).get("pads", "—")
    api = [r for r in rows if r["host"].startswith("API")]
    host = [r for r in rows if not r["host"].startswith("API")]

    model_rows = "\n".join(
        f'<tr><td>{r["vendor"]}</td><td class="mono">{r["model"]}</td>'
        f'<td class="num">{r["latency_s"]} s</td><td class="num">{r["tokens"]}</td>'
        f'<td><span class="ok">{r["verdict"]}</span></td></tr>'
        for r in api
    )
    host_rows = "\n".join(
        f'<tr><td>{r["vendor"]}</td><td class="mono">{r["model"]}</td>'
        f'<td>{r["host"]}</td><td class="num">{r["latency_s"]} s</td>'
        f'<td><span class="ok">{r["verdict"]}</span></td></tr>'
        for r in host
    )

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>DreamEDA 许愿台 · 参赛作品</title>
<style>
  :root{{--bg:#070c14;--card:#0d1725;--line:#1b2b40;--ink:#e8f0f8;--dim:#8fa3bd;--amber:#f2b33c;--cyan:#4fd1c5;--green:#5fd08a;--red:#f06a6a}}
  *{{box-sizing:border-box}}
  body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.75 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif}}
  a{{color:var(--cyan);text-decoration:none}}
  .wrap{{max-width:1080px;margin:0 auto;padding:0 24px}}
  header.hero{{position:relative;overflow:hidden;padding:88px 0 64px;border-bottom:1px solid var(--line)}}
  header.hero::before{{content:"";position:absolute;inset:-30% -10% auto;height:520px;
    background:radial-gradient(45% 45% at 25% 30%,rgba(79,209,197,.18),transparent 70%),
               radial-gradient(40% 40% at 75% 20%,rgba(242,179,60,.16),transparent 70%);filter:blur(10px)}}
  .kick{{position:relative;color:var(--cyan);letter-spacing:.18em;font-size:13px}}
  h1{{position:relative;font-size:46px;line-height:1.25;margin:14px 0 18px}}
  h1 em{{font-style:normal;color:var(--amber)}}
  .lead{{position:relative;color:#c7d6e8;font-size:18px;max-width:820px}}
  .btns{{position:relative;margin-top:28px;display:flex;gap:12px;flex-wrap:wrap}}
  .btn{{padding:11px 20px;border-radius:10px;border:1px solid var(--line);background:#0f1c2c;color:var(--ink);font-size:15px}}
  .btn.primary{{background:linear-gradient(180deg,#2b6fb0,#1d4e80);border-color:#2f7fc4}}
  .stats{{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:44px 0 0}}
  .stat{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px 20px}}
  .stat b{{display:block;font-size:34px;color:var(--amber);line-height:1.1}}
  .stat span{{display:block;color:var(--ink);margin-top:6px}}
  .stat em{{display:block;color:var(--dim);font-size:13px;font-style:normal;margin-top:4px}}
  section{{padding:56px 0;border-bottom:1px solid var(--line)}}
  h2{{font-size:26px;margin:0 0 8px}}
  h2 i{{font-style:normal;color:var(--amber);margin-right:10px;font-family:ui-monospace,monospace;font-size:20px}}
  .sub{{color:var(--dim);margin:0 0 26px}}
  .gates{{display:grid;grid-template-columns:repeat(5,1fr);gap:12px}}
  .gate{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px}}
  .gate b{{display:block;margin-bottom:6px}}
  .gate span{{color:var(--dim);font-size:13px}}
  table{{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden}}
  th,td{{padding:10px 14px;border-bottom:1px solid #16233a;text-align:left;font-size:14px}}
  th{{background:#101d2e;color:#b9cbe0;font-weight:600}}
  tr:last-child td{{border-bottom:none}}
  .num{{text-align:right;font-variant-numeric:tabular-nums}}
  .mono{{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:13px}}
  .ok{{color:var(--green);font-family:ui-monospace,monospace;font-size:13px}}
  figure{{margin:0}}
  figure img{{width:100%;border:1px solid var(--line);border-radius:14px;display:block}}
  figcaption{{color:var(--dim);font-size:13px;margin-top:10px}}
  video{{width:100%;border:1px solid var(--line);border-radius:14px;background:#000}}
  ul.lim{{color:#c7d6e8;padding-left:20px}}
  ul.lim li{{margin:6px 0}}
  footer{{padding:40px 0 64px;color:var(--dim);font-size:14px}}
  footer code{{color:#c7d6e8}}
  @media(max-width:860px){{.stats{{grid-template-columns:repeat(2,1fr)}}.gates{{grid-template-columns:1fr 1fr}}h1{{font-size:32px}}}}
</style>
</head>
<body>
<header class="hero"><div class="wrap">
  <div class="kick">AI AGENT 赛道 · 2026 嘉立创EDA AI 生态热身赛</div>
  <h1>把一句话愿望，变成<em>能打样的工程</em></h1>
  <p class="lead">DreamEDA 许愿台：给 Agent 一句「做一块锂电供电、Type-C 充电的 555 呼吸灯板」，
  交回一个能在嘉立创 EDA 里打开并继续手工改的 <code>.eprj3</code>，外加 Gerber、BOM、坐标文件和一份逐条写清检查项的体检报告。
  合格与否由确定性规则判定，不由模型自称。</p>
  <div class="btns">
    <a class="btn primary" href="{REPO}" target="_blank" rel="noreferrer">GitHub 仓库</a>
    <a class="btn" href="#video">看 {VDUR}演示</a>
    <a class="btn" href="#cases">三个案例的真实数字</a>
  </div>
  <div class="stats">
    <div class="stat"><b>{N_BOARDS}</b><span>块可跑板</span><em>13 个愿望（含 1 个拒单）· {LAYER_MIX}</em></div>
    <div class="stat"><b>38</b><span>条判定规则</span><em>5 闸门 + 6 契约字段 + 14 DRC + 9 电源</em></div>
    <div class="stat"><b>11</b><span>个模型实测</span><em>7 家厂商，全部通过</em></div>
    <div class="stat"><b>49</b><span>项确定性自检</span><em>不联网、不开客户端也能跑</em></div>
  </div>
</div></header>

<section><div class="wrap">
  <h2><i>01</i>五道闸门：不通过就不出图</h2>
  <p class="sub">生成 → 本地 DRC → 客户端 DRC → 电源核算 → 导出。任何一环不过，都只出报告不出 Gerber。</p>
  <div class="gates">
    <div class="gate"><b>生成工程</b><span>CLI 调 Source API 写原理图与 PCB，netcheck 必须一致</span></div>
    <div class="gate"><b>本地 DRC</b><span>14 条规则逐条复核，输出评分与逐项建议</span></div>
    <div class="gate"><b>客户端 DRC</b><span>用嘉立创自带规则集 JLCPCB Capability 再跑一遍</span></div>
    <div class="gate"><b>电源核算</b><span>九项确定性公式全算，超出范围就不继续</span></div>
    <div class="gate"><b>导出制造文件</b><span>Gerber / BOM / 坐标 / 报告，任一失败不出图</span></div>
  </div>
</div></section>

<section id="cases"><div class="wrap">
  <h2><i>02</i>三个案例，每条都能一条命令复跑</h2>
  <p class="sub">数字与仓库里 <code>cases/&lt;id&gt;/report.json</code> 一一对应，评审可逐项核对。</p>
  <table>
    <tr><th>案例</th><th>输入</th><th>结果</th><th>关键数字</th></tr>
    <tr><td><b>A 合规愿望</b></td><td>锂电供电、Type-C 充电的 555 呼吸灯板，1 Hz</td><td>生成并导出</td>
        <td class="mono">{A_NUM}</td></tr>
    <tr><td><b>B 带改动愿望</b></td><td>频率降到 0.5 Hz、OUT 加测试点，板框与器件位置不许动</td><td>只改该改的</td>
        <td class="mono">C5 4.7µF→10µF · 新增 TP1 · 53 pins · lock 0 违规 · 整板像素差异 304 px</td></tr>
    <tr><td><b>C 不可行愿望</b></td><td>5 元以内做 4 层板、带 PD 100W 与 3.3V 降压</td><td>拒单，不生成坏板</td>
        <td class="mono">4 条理由 + 3 条替代方案 · 12.4 s 出结论</td></tr>
  </table>
</div></section>

<section><div class="wrap">
  <h2><i>03</i>同一份设计，2 / 4 / 6 层都跑通</h2>
  <p class="sub">换层数不改设计：同一套 placement、同一批库件，内层平面由脚本自动铺。</p>
  <figure>
    <img src="{b64('docs/images/boards-12.png')}" alt="十二块板：2 层 / 4 层 / 6 层 / 16P">
    <figcaption>{N_BOARDS} 块板一览（4 列 × 3 行）：A/B/D/E/K/L/M/N/P/Q/R/T，{LAYER_MIX}；外层 Fill 铺铜 + 缝合过孔，4/6 层的内层平面同样已填。</figcaption>
  </figure>
</div></section>

<section><div class="wrap">
  <h2><i>03b</i>原理图：模块外框 + 每脚标签</h2>
  <p class="sub">每块框图都带标题与一句话说明（生成器原生支持 blocks + frames），电源与信号一律用 NET 标签，连接器处按引脚分组扇出；不靠人工画线，也不靠模型自由发挥。</p>
  <figure>
    <img src="{b64('docs/images/sch-A.png')}" alt="A 板原理图：输入与充电 / 555 定时 / 输出与指示">
    <figcaption>A（2 层）：三块带框模块，{PADS_A} 个焊盘全部有 NET 标签；B/D/E 同款版式。</figcaption>
  </figure>
  <figure style="margin-top:18px">
    <img src="{b64('docs/images/sch-L.png')}" alt="L 板原理图：电源入口 + 三通道">
    <figcaption>L（3 通道 555 调光）：00 电源入口 + 每通道一块，36 器件一屏看完。</figcaption>
  </figure>
</div></section>

<section><div class="wrap">
  <h2><i>04</i>多模型兼容：同一愿望、同一校验</h2>
  <p class="sub">判定不是模型自评，而是它输出的契约能不能过字段与取值校验。换谁来跑，结果都一样。</p>
  <table>
    <tr><th>厂商</th><th>模型（含版本）</th><th class="num">首答</th><th class="num">tokens</th><th>结论</th></tr>
    {model_rows}
  </table>
  <p class="sub" style="margin-top:22px">宿主侧（Agent 平台）另跑两家：</p>
  <table>
    <tr><th>厂商</th><th>模型</th><th>宿主</th><th class="num">首答</th><th>结论</th></tr>
    {host_rows}
  </table>
</div></section>

<section id="video"><div class="wrap">
  <h2><i>05</i>{VDUR}演示</h2>
  <p class="sub">配音 + 字幕，含一次拒单与一次改版；片尾是复现命令。</p>
  <video controls preload="metadata">
    <source src="wish2board-demo.mp4" type="video/mp4">
    <source src="../../docs/demo/wish2board-demo-720p.mp4" type="video/mp4">
  </video>
  <figcaption style="color:var(--dim);font-size:13px;margin-top:10px">
    若视频未加载，可直接看仓库里的 <a href="{REPO}/blob/main/docs/demo/wish2board-demo.mp4">docs/demo/wish2board-demo.mp4</a>。
  </figcaption>
  <figure style="margin-top:28px">
    <img src="{b64('docs/images/case-B-diff.png')}" alt="案例 B 的整板像素差异">
    <figcaption>案例 B 的整板像素差异：只有新增的 TP1 那 304 个像素不同，其余「锁定项」一个没动。</figcaption>
  </figure>
</div></section>

<section><div class="wrap">
  <h2><i>06</i>边界：做不了的写在这里</h2>
  <ul class="lim">
    <li>不做自动布线以外的 AI 布局优化；布线交给客户端引擎，脚本只做重试与验收。</li>
    <li>不做 PD / DCDC / 负载开关：库里只有登记、没有生成能力，遇到就拒单。</li>
    <li>J1 仍是自建 6 pad 充电座（库里 16P 座封装不同，换件要重排），料号覆盖 17/18。</li>
    <li>覆铜用矩形 Fill 拼出来，不是原生 Pour；改板后需要重跑一次铺铜脚本。</li>
  </ul>
</div></section>

<footer><div class="wrap">
  仓库：<a href="{REPO}">{REPO.replace('https://', '')}</a>　·　许可：MIT<br>
  话题：<code>{TAG}</code>
</div></footer>
</body></html>
"""
    (OUT / "index.html").write_text(html, encoding="utf-8")
    src = ROOT / "docs" / "demo" / "wish2board-demo-720p.mp4"
    if src.exists():
        shutil.copy2(src, OUT / "wish2board-demo.mp4")
    print({"index": str(OUT / "index.html"), "bytes": (OUT / "index.html").stat().st_size,
           "video_mb": round((OUT / "wish2board-demo.mp4").stat().st_size / 1048576, 2)
           if (OUT / "wish2board-demo.mp4").exists() else 0})


if __name__ == "__main__":
    main()
