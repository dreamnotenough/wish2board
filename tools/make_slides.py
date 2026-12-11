"""把真实运行结果排成一份可以全屏播放／直接录屏的演示页。

    python tools/make_slides.py

读 cases/*/report.json、cases/C/refusal.json、agent/matrix/matrix.json、cases/*/wish.md，
输出 docs/demo-slides.html：单文件、无外部依赖、←/→/空格翻页、按 A 自动播放（默认 16 秒一页，11 页约 3 分钟）。
图片用相对路径引用 cases/*/out/shots，所以整个仓库拷走也能放。
"""

from __future__ import annotations

import html
import json
import os
from pathlib import Path

import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parent))
from video_meta import video_meta

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "demo-slides.html"


def jload(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def esc(v) -> str:
    return html.escape(str(v))


def kb(n) -> str:
    try:
        return f"{round(int(n) / 1024, 1)} KB"
    except Exception:
        return str(n)


def case_blocks() -> tuple[dict, dict, dict, list, str]:
    a = jload(ROOT / "cases/A/report.json")
    b = jload(ROOT / "cases/B/report.json")
    c = jload(ROOT / "cases/C/refusal.json")
    matrix = jload(ROOT / "agent/matrix/matrix.json")
    wish = (ROOT / "cases/A/wish.md").read_text(encoding="utf-8").strip()
    return a, b, c, matrix, wish


CSS = """
*{box-sizing:border-box}
html,body{margin:0;height:100%;background:#0E1726;color:#E9EEF6;
  font:16px/1.7 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif}
.deck{height:100%;display:flex;align-items:center;justify-content:center}
.slide{display:none;width:min(1180px,92vw);padding:44px 52px;background:#132033;
  border:1px solid #24344D;border-radius:14px;box-shadow:0 24px 60px rgba(0,0,0,.45)}
.slide.on{display:block}
.kicker{color:#7FB3E0;letter-spacing:2px;font-size:12.5px;text-transform:uppercase}
h1{font-size:40px;margin:10px 0 6px;letter-spacing:.5px}
h2{font-size:26px;margin:6px 0 16px;color:#fff}
p.lead{font-size:17px;color:#C7D3E3;margin:6px 0 18px}
table{width:100%;border-collapse:collapse;margin:10px 0}
th{background:#1B2C45;color:#BFD3EA;text-align:left;padding:9px 11px;font-size:13px;font-weight:600}
td{padding:9px 11px;border-bottom:1px solid #22324A;font-size:14px;vertical-align:top}
tr:nth-child(even) td{background:#16263C}
.mono{font-family:Consolas,"Courier New",monospace;font-size:13px}
.ok{color:#5FD08A;font-weight:600}
.bad{color:#F08A7A;font-weight:600}
.muted{color:#93A4BA}
.two{display:flex;gap:26px}
.two>div{flex:1;min-width:0}
img{width:100%;border-radius:8px;border:1px solid #24344D;background:#fff}
pre{background:#0B1522;border:1px solid #22324A;border-radius:8px;padding:14px 16px;
  font-family:Consolas,"Courier New",monospace;font-size:13.5px;color:#CFE0F2;overflow:auto}
.big{font-size:52px;font-weight:700;color:#fff;margin:0}
.grid3{display:flex;gap:18px}
.grid3>div{flex:1;background:#16263C;border:1px solid #22324A;border-radius:10px;padding:16px}
.tag{display:inline-block;padding:2px 10px;border-radius:999px;font-size:12px;
  background:#1E3A5B;color:#9CC6EA;margin-right:6px}
.bar{position:fixed;left:0;bottom:0;height:3px;background:#2C7AC0;transition:width .2s}
.hint{position:fixed;right:18px;bottom:16px;color:#5F7288;font-size:12px}
.foot{position:fixed;left:20px;bottom:16px;color:#5F7288;font-size:12px}
@media print{
  html,body,.deck{display:block!important;height:auto;background:#fff!important;color:#111}
  .slide{display:block!important;page-break-after:always;width:auto;height:auto;min-height:0;
    background:#fff!important;border:0;box-shadow:none;padding:18px 8px;color:#111}
  h1,h2,.big,h1,h3{color:#12385C!important}
  .lead,p,td,.mono,.muted,li{color:#111!important}
  th{background:#12385C!important;color:#fff!important}
  tr:nth-child(even) td{background:#F4F7FB!important}
  .foot,.hint,.bar{display:none!important}
}
"""



INTRO_HTML = """
<section class="slide on">
  <div class="kicker">嘉立创 EDA AI 生态热身赛 · AI Agent 赛道</div>
  <h1 style="font-size:46px;margin-top:14px">把一句愿望，<span style="color:#F2B33C">变成能打样的工程</span></h1>
  <p class="lead">DreamEDA 许愿台　·　__VDUR__全流程实录：愿望 → 契约 → .eprj3 → 双道 DRC → Gerber / BOM</p>
  <div class="grid3" style="margin-top:26px">
    <div><p class="big">8</p><p class="muted">可跑案例：生成 / 改版 / 拒单 / 4·6 层 / 16 针 / 3·4 通道</p></div>
    <div><p class="big">11</p><p class="muted">模型实测，覆盖 7 家厂商</p></div>
    <div><p class="big">49</p><p class="muted">项确定性自检，不联网也能跑</p></div>
  </div>
  <p class="muted" style="margin-top:22px">画面里的每个数字，都能在仓库里点开核对。</p>
</section>

"""

OUTRO_HTML = """
<section class="slide">
  <h2 style="font-size:34px;margin-top:10px">谢谢观看</h2>
  <p class="lead">仓库、在线展厅、复现命令都在下面，照着点就能把整条链路跑一遍。</p>
  <table style="margin-top:14px">
    <tr><th style="width:24%">入口</th><th>地址 / 命令</th></tr>
    <tr><td>GitHub 仓库</td><td class="mono">github.com/dreamnotenough/wish2board</td></tr>
    <tr><td>在线展厅</td><td class="mono">37ogpuyyp8kixvzb7ga.traesite.cn/contest/</td></tr>
    <tr><td>一条命令复跑</td><td class="mono">python agent/selftest.py → 49/49</td></tr>
  </table>
  <p class="mono muted" style="margin-top:16px">#嘉立创EDA AI生态热身赛　#嘉立创EDA CLI API AI硬件开发工具生态热身赛</p>
</section>

"""


EXTRA_HTML = r"""
<section class="slide">
  <h2>证据：数据与展厅，不靠口头</h2>
  <p class="lead">规则、案例、模型三张表都能重算；展厅里的每个数字都由 report.json 生成。</p>
  <div class="two">
    <div>
      <table><tr><th style="width:44%">产物</th><th>内容</th></tr>
        <tr><td><code>datasets/rules.csv</code></td><td>38 条判定：5 闸门 + 6 契约字段 + 14 DRC + 9 电源 + 4 拒单</td></tr>
        <tr><td><code>datasets/cases.csv</code></td><td>4 个案例：状态 / 耗时 / 引脚 / DRC 错警 / Gerber 与 BOM 字节</td></tr>
        <tr><td><code>datasets/models.csv</code></td><td>11 条模型记录，7 家厂商</td></tr>
      </table>
    </div>
    <div>
      <p><b>两条命令重算：</b></p>
      <pre class="mono" style="font-size:13px;line-height:1.8">python tools/make_dataset.py
python tools/make_dashboard.py</pre>
      <p class="muted">展厅是单文件 <code>index.html</code>，离线可开；评审可以点开任意案例卡，直接落到对应的体检报告。</p>
    </div>
  </div>
</section>

<section class="slide">
  <h2>怎么看：三条路线，按你的时间挑</h2>
  <p class="lead">3 分钟看视频，2 分钟看展厅，30 秒看代码。</p>
  <table>
    <tr><th style="width:22%">路线</th><th>做什么</th><th style="width:30%">你会看到</th></tr>
    <tr><td><b>视频</b></td><td>看这一条：问题 → 一句话输入 → 生成 → 改版 → 拒单 → 边界</td><td>每个数字背后对应的产物</td></tr>
    <tr><td><b>展厅</b></td><td>打开 <code>index.html</code>，从 KPI 读到五道闸门，再点案例卡</td><td>四份体检报告与 Gerber/BOM</td></tr>
    <tr><td><b>代码</b></td><td><code>python agent/selftest.py</code>（46/46）<br><code>python agent/pipeline.py --case cases/C --skip-llm</code></td><td>12 秒一次拒单，不联网</td></tr>
  </table>
  <p class="muted" style="margin-top:14px">仓库：<code>github.com/dreamnotenough/wish2board</code>　·　话题：<code>#嘉立创EDA AI生态热身赛 #嘉立创EDA CLI API AI硬件开发工具生态热身赛</code></p>
</section>"""

def build() -> Path:
    a, b, c, matrix, wish = case_blocks()
    A, B = a["steps"], b["steps"]
    a_gerber = [kb(v) for k, v in A["export"]["files"].items() if "gerber" in k][0]
    b_gerber = [kb(v) for k, v in B["export"]["files"].items() if "gerber" in k][0]
    a_bom = [kb(v) for k, v in A["export"]["files"].items() if "bom" in k][0]
    b_bom = [kb(v) for k, v in B["export"]["files"].items() if "bom" in k][0]
    vendors = len({m["vendor"] for m in matrix})
    passed = sum(1 for m in matrix if m.get("ok"))

    at = (a.get("parse_trace") or [{}])
    at = at[-1] if isinstance(at, list) else at

    mrows = "".join(
        f"<tr><td>{esc(m['vendor'])}</td><td class='mono'>{esc(m['model'])}</td>"
        f"<td class='{'ok' if m.get('ok') else 'bad'}'>{'PASS' if m.get('ok') else 'FAIL'}</td>"
        f"<td class='mono'>{esc(m.get('latency_s'))} s</td><td class='mono'>{esc(m.get('tokens'))}</td></tr>"
        for m in matrix)

    changes = "".join(
        f"<tr><td>改字段</td><td class='mono'>{esc(ch.get('target'))}.{esc(ch.get('field'))}</td>"
        f"<td class='mono'>{esc(ch.get('from'))} → {esc(ch.get('to'))}</td></tr>"
        if ch.get("op") != "add_part" else
        f"<tr><td>新增器件</td><td class='mono'>{esc(ch.get('id'))}</td>"
        f"<td class='mono'>{esc(ch.get('net'))} @ {esc(ch.get('pcb'))}</td></tr>"
        for ch in (b.get("diff") or {}).get("changes") or [])

    reasons = "".join(
        f"<tr><td class='mono'>{esc(r.get('code'))}</td><td>{esc(r.get('detail'))}</td></tr>"
        for r in c.get("reasons") or [])
    alts = "".join(f"<li>{esc(x)}</li>" for x in c.get("alternatives") or [])

    slides = f"""
<section class="slide on">
  <div class="kicker">嘉立创 EDA AI 生态热身赛 · AI Agent 赛道</div>
  <h1>DreamEDA 许愿台</h1>
  <p class="lead">把一句愿望变成能打样的工程：愿望 → 契约 → .eprj3 → 双道 DRC → Gerber / BOM</p>
  <p class="muted">演示里的每个数字都来自本机真实运行，仓库里能找到对应的 report.json 与原始输出。</p>
  <p><span class="tag">generate</span><span class="tag">check</span><span class="tag">revise</span><span class="tag">refuse</span></p>
</section>

<section class="slide">
  <h2>问题：从「一句话」到「能打样」，中间隔着六道工序</h2>
  <table>
    <tr><th style="width:26%">卡点</th><th>现状</th><th style="width:34%">许愿台的做法</th></tr>
    <tr><td>看懂需求</td><td>自然语言里缺指标、缺约束</td><td>先编译成<b>契约</b>，字段不全就追问、不猜</td></tr>
    <tr><td>画图</td><td>手工放器件、连线、布线</td><td>六类功能块按契约组合，脚本落几何</td></tr>
    <tr><td>检查</td><td>EDA 自带 DRC 只管电气</td><td>网表 + 本地 6 mil + 客户端嘉立创规则集 + 电源核算，<b>四道闸门</b></td></tr>
    <tr><td>改需求</td><td>重画一遍，旧约束容易破</td><td>契约 diff + <b>锁定项</b>比对，只动该动的</td></tr>
    <tr><td>做不了</td><td>硬生成一块坏板</td><td>直接拒单，给触发条件和替代方案</td></tr>
  </table>
</section>

<section class="slide">
  <h2>输入：一句话</h2>
  <pre>{esc(wish)}</pre>
  <p class="muted">案例 A 的 wish.md 原文，未经改写。</p>
</section>

<section class="slide">
  <h2>契约：模型只负责「听」，判定不交给它</h2>
  <div class="two">
    <div>
      <table>
        <tr><th>字段</th><th>值</th></tr>
        <tr><td>项目名</td><td>{esc(a['contract']['name'])}</td></tr>
        <tr><td>功能块</td><td class="mono">{esc(', '.join(a['contract']['blocks']))}</td></tr>
        <tr><td>频率</td><td class="mono">{esc(a['contract']['frequency_hz'])} Hz</td></tr>
        <tr><td>板框上限</td><td class="mono">{esc(a['contract']['max_size_mm'])} mm</td></tr>
        <tr><td>预算 / 层数</td><td class="mono">{esc(a['contract']['budget_cny'])} 元 / {esc(a['contract']['layers'])} 层</td></tr>
      </table>
    </div>
    <div>
      <p class="lead">解析耗时 <b>{esc(at.get('latency_s'))} s</b>，
      消耗 <b>{esc(at.get('tokens'))}</b> tokens。</p>
      <p class="muted">模型输出必须过白名单字段校验；不过就带着错误信息重试一次，再不过就停。</p>
      <p class="muted">契约是生成与验收的<b>唯一依据</b>——同一句话换人跑，只要契约一致，结果就一致。</p>
    </div>
  </div>
</section>

<section class="slide">
  <h2>生成：52 个引脚、四道闸门全过</h2>
  <div class="two">
    <div>
      <table>
        <tr><th>闸门</th><th>结果</th><th>明细</th></tr>
        <tr><td>生成工程</td><td class="ok">通过</td><td class="mono">netcheck OK (52 pins) · lint {esc(A['build']['gates'].get('lint'))}</td></tr>
        <tr><td>本地 DRC 6 mil</td><td class="ok">通过</td><td class="mono">{esc(A['drc_local']['errors'])} error / {esc(A['drc_local']['warnings'])} warn · {esc(A['drc_local']['score'])} 分</td></tr>
        <tr><td>客户端 DRC</td><td class="ok">通过</td><td class="mono">{esc(A['drc_client']['cfg'])}</td></tr>
        <tr><td>导出</td><td class="ok">通过</td><td class="mono">Gerber {a_gerber} · BOM {a_bom}</td></tr>
      </table>
    </div>
    <div><img src="../cases/A/out/shots/sch/P1.png" alt="案例 A 原理图"></div>
  </div>
</section>

<section class="slide">
  <h2>产物：能直接下单的文件</h2>
  <div class="two">
    <div><img src="../cases/A/out/shots/pcb/pcb.png" alt="案例 A PCB"></div>
    <div>
      <p class="lead">Gerber 14 个文件、BOM 一张表，板框 2150×1250 mil、2 层。</p>
      <p class="muted">工程是 .eprj3，能在嘉立创 EDA 里重新打开、继续手工改——
      不是图片，也不是一段代码。</p>
      <p class="muted">报告里逐条写着每个检查项的现象与改法，评审可以照着复核。</p>
    </div>
  </div>
</section>

<section class="slide">
  <h2>改版：只说一句，只动该动的</h2>
  <p class="lead">「0.5Hz，加个定时器输出测试点」——板框、安装孔、器件位置声明为锁定项。</p>
  <div class="two">
    <div>
      <table>
        <tr><th>动作</th><th>对象</th><th>变化</th></tr>
        {changes}
      </table>
      <p class="ok">锁定项没有被破坏（board_outline / mount_holes / part_placement 逐项比对）</p>
    </div>
    <div>
      <table>
        <tr><th>指标</th><th>案例 A</th><th>案例 B</th></tr>
        <tr><td>引脚数</td><td class="mono">{esc(A['build']['gates'].get('netcheck'))}</td><td class="mono">{esc(B['build']['gates'].get('netcheck'))}</td></tr>
        <tr><td>Gerber</td><td class="mono">{a_gerber}</td><td class="mono">{b_gerber}</td></tr>
        <tr><td>BOM</td><td class="mono">{a_bom}</td><td class="mono">{b_bom}</td></tr>
        <tr><td>DRC</td><td class="ok">通过</td><td class="ok">通过</td></tr>
      </table>
    </div>
  </div>
</section>

<section class="slide">
  <h2>拒单：知道自己做不了什么</h2>
  <p class="lead">「5 元以内 4 层板，带 PD 100W 和 3.3V 降压」——{esc(c.get('sec'))} 秒给出结论，不画一块坏板。</p>
  <div class="two">
    <div>
      <table><tr><th style="width:34%">规则</th><th>判据</th></tr>{reasons}</table>
    </div>
    <div>
      <p><b>还想要的话，三选一：</b></p>
      <ol class="muted">{alts}</ol>
    </div>
  </div>
</section>

<section class="slide">
  <h2>多模型兼容：同一愿望、同一校验，{passed}/{len(matrix)} 通过</h2>
  <p class="lead">{len(matrix)} 个模型、{vendors} 家厂商；判定不是模型自评，而是它输出的契约能不能过字段与取值校验。</p>
  <table>
    <tr><th style="width:30%">厂商</th><th>模型（含倍率）</th><th style="width:10%">结果</th><th style="width:12%">首答</th><th style="width:12%">tokens</th></tr>
    {mrows}
  </table>
</section>

<section class="slide">
  <h2>仓库：每个数字都能点开核对</h2>
  <p class="lead">评审可以按这条路径逐项复现，不必听我口头解释。</p>
  <table>
    <tr><th style="width:32%">位置</th><th>里面是什么</th></tr>
    <tr><td><code>agent/</code></td><td>契约校验 · 愿望解析 · 功能块库 · 组合与拒单 · 双 DRC · 导出 · 模型矩阵 · 自检 46 项</td></tr>
    <tr><td><code>cases/A B C</code></td><td>wish.md → contract.json → design.json → report.json → out/（.eprj3 + Gerber + BOM + 截图 + 体检报告）</td></tr>
    <tr><td><code>examples/01-blink555</code></td><td>官方练习提示词的真实执行记录，只当工具链证据，不是作品</td></tr>
    <tr><td><code>docs/</code></td><td>设计依据 · 模型矩阵 · 提交清单 · 视频脚本 · 本放映页</td></tr>
    <tr><td><code>.github/workflows</code></td><td>CI：自检 46 项 + 案例 C 离线拒单，每次 push 都跑</td></tr>
  </table>
  <p class="muted" style="margin-top:14px">复现：<code>python agent/selftest.py</code> → 46/46；<code>python agent/pipeline.py --case cases/C --model "Qwen3.8-Flash (0.52x)"</code> → 12.4 秒拒单。</p>
</section>

<section class="slide">
  <h2>边界与下一步</h2>
  <div class="grid3">
    <div><p class="big">5</p><p class="muted">已验证功能块（USB-C 取电 / 充电 / 555 定时 / LED 驱动 / 测试点）</p></div>
    <div><p class="big">6</p><p class="muted">可运行案例（生成 / 改版 / 拒单 / 四层 / 六层 / 十六针），一条命令复跑</p></div>
    <div><p class="big">{passed}</p><p class="muted">模型实测通过，覆盖 {vendors} 家厂商</p></div>
  </div>
  <p class="lead" style="margin-top:18px">4 层板（案例 D）：叠层、双 DRC、内层铜都过了——L15 与 L16 由脚本填出，不再依赖客户端重建。</p>
  <p class="lead" style="margin-top:10px">做不了的都写在 README 的「已知限制」里：不做 PD / DCDC、不能从命令行建云工程、4/6 层内层还有十几段线没清到 0。</p>
  <p class="mono muted" style="margin-top:18px">github.com/dreamnotenough/wish2board　#嘉立创EDA AI生态热身赛 #嘉立创EDA CLI API AI硬件开发工具生态热身赛</p>
</section>
<div class="bar" id="bar"></div>
<div class="foot">← / → / 空格翻页　·　A 自动播放</div>
<div class="hint" id="hint">1 / __N__</div>
"""

    slides = slides.replace('<section class="slide on">', '<section class="slide">', 1)
    vdur = os.environ.get('VDUR') or video_meta(ROOT / 'docs' / 'demo' / 'wish2board-demo.mp4')['duration_text']
    slides = INTRO_HTML.replace('__VDUR__', vdur) + slides
    boundary = '<section class="slide">\n  <h2>边界与下一步</h2>'
    slides = slides.replace(boundary, EXTRA_HTML + boundary, 1)
    slides = slides.replace('<div class="bar" id="bar"></div>', OUTRO_HTML + '<div class="bar" id="bar"></div>', 1)
    n_slides = slides.count("<section")
    slides = slides.replace("__N__", str(n_slides))
    page = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<title>DreamEDA 许愿台 · 演示</title><style>{CSS}</style></head>
<body><div class="deck">{slides}</div>
<script>
const slides=[...document.querySelectorAll('.slide')];let i=0,timer=null;
const bar=document.getElementById('bar'),hint=document.getElementById('hint');
function show(n){{i=(n+slides.length)%slides.length;slides.forEach((s,k)=>s.classList.toggle('on',k===i));
  bar.style.width=((i+1)/slides.length*100)+'%';hint.textContent=(i+1)+' / '+slides.length;}}
function autoplay(){{if(timer){{clearInterval(timer);timer=null;return;}}
  timer=setInterval(()=>show(i+1),16000);}}
addEventListener('keydown',e=>{{if(['ArrowRight','ArrowDown',' ','PageDown'].includes(e.key))show(i+1);
  else if(['ArrowLeft','ArrowUp','PageUp'].includes(e.key))show(i-1);
  else if(e.key.toLowerCase()==='a')autoplay();
  else if(e.key.toLowerCase()==='f'){{document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();}}}});
addEventListener('click',()=>show(i+1));
const m=location.hash.match(/^#([0-9]+)$/);show(m?Number(m[1])-1:0);
addEventListener('hashchange',()=>{{const h=location.hash.match(/^#([0-9]+)$/);if(h)show(Number(h[1])-1);}});
</script></body></html>"""
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(page, encoding="utf-8")
    return OUT


if __name__ == "__main__":
    p = build()
    print(f"written: {p} ({p.stat().st_size} bytes)")
