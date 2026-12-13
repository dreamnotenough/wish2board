"""从实际制造文件与验收摘要导出网页、物料对照表和案例索引。"""
from pathlib import Path
import csv,html,json
import openpyxl
ROOT=Path(__file__).resolve().parents[1]
KEYS=list("ABDEKNLMPRQFGHIJOSUVWXYZT") + ["AA","AB","AC","AD","AE"]
def read(p):return json.loads(p.read_text('utf-8-sig'))
def save(p,s):p.write_text(s,encoding='utf8')
def table(p,rows):
    with p.open('w',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
def bom():
    data=[]
    for k in ('A','B'):
        out=ROOT/'cases'/k/'out'
        src=next((out/'manufacture').glob('*_bom.xlsx'))
        book=openpyxl.load_workbook(src,read_only=True)
        for row in list(book.active.values)[1:]:
            if not row[3]:continue
            data.append(dict(case=k,ref=row[3],quantity=row[1],value=row[5] or row[2],footprint=row[4],lcsc=row[8] or '待选型'))
        book.close()
    table(ROOT/'datasets/parts.csv',data)
    text='# 主案例物料核对\n\n直接读取 A、B 客户端导出的物料表。库编号用于追溯，不保证在售、可贴片或可直接采购。无匹配项保留待选型，不用旧版料号填补。\n\n'
    text+='| 案例 | 位号 | 数量 | 规格 | 封装 | 库编号 |\n|---|---|---:|---|---|---|\n'
    for r in data:text+='| '+' | '.join(map(str,r.values()))+' |\n'
    text+='\n上电前核对 USB-C 槽孔、电池座正负方向、LED 极性及电容偏压。详见[验证边界](KNOWN_ISSUES.md)。\n'
    save(ROOT/'docs/bom-parts.md',text)
def page():
    rows=[];cards=''
    for number,k in enumerate(KEYS,1):
        folder=ROOT/'cases'/k
        d=read(folder/'out/finish-note.json')
        loc=d['drc_local'];c=d['drc_client'];six=d.get('drc_6mil',loc)
        name=d['board_name'];scope='主案例' if k in set('ABDE') else '布线变体' if k in set('KN') else '扩展原型'
        rows.append(dict(case=k,scope=scope,board=name,layers=d['layers'],components=d['components'],tracks=d['tracks'],vias=d['vias'],
                         rules_mil=loc['clearance_mil'],drc_errors=loc['errors'],drc_warnings=loc['warnings'],errors_at_6mil=six['errors'],
                         client_rule=c['rule_set'],client_passed=c['passed'],gerber_bytes=d['gerber_bytes'],bom_bytes=d['bom_bytes'],cpl_bytes=d['cpl_bytes']))
        note=' '.join(d['notes'])
        fab=read(ROOT/'docs/fab'/(k+'.json'))
        if fab.get('mounts'):note+=f" 已核对 {len(fab['mounts'])} 个连接器孔。短槽 {fab['short_slots']} 个。" 
        if k=='Q':note+=' 29 个空脚已与设计及原理图标记数核对。'
    
        p='cases/'+k+'/out/'
        board=read(folder/'design.json')['board']
        dims=' × '.join(f"{board[m]*.0254:.2f}" for m in ('width','height'))
        links=[('原理图','sch.png'),('电路板','pcb.png'),('检查数据','finish-note.json')]
        if (folder/'out/report.html').exists():links.append(('验收页','report.html'))
        if (folder/'out/manufacture'/f'wishboard-{k}_bom.xlsx').exists():links.extend([('物料表',f'manufacture/wishboard-{k}_bom.xlsx'),('制造包',f'manufacture/wishboard-{k}_gerber.zip')])
        cards+=f'''<section id="{k}"><div class="desc"><b>许愿台　{number:02} / {len(KEYS)}　 ·　{k}　/　{scope}　 ·　{d['layers']} 层</b>
        <h2>{html.escape(name)}</h2><p>{dims} mm　·　{d['components']} 个元件　·　{d['tracks']} 段走线　·　{d['vias']} 个过孔</p>
        <strong>6 mil　{six['errors']} 错误　{six['warnings']} 条原始警告</strong>
        <p>{html.escape(d['netcheck'])}</p><aside>{html.escape(note)}</aside>
        <div class="links">{''.join(f'<a href="{p}{url}">{label} ↗</a>' for label,url in links)}</div></div>
        <figure><a href="{p}pcb.png"><img alt="{k} 电路板" src="{p}pcb.png"></a>
        <a href="{p}sch.png"><img alt="{k} 原理图" src="{p}sch.png"></a></figure></section>'''
    table(ROOT/'datasets/cases.csv',rows)
    head='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>DreamEDA 许愿台 · 工程复查</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;max-width:1620px;color:#f7f4ec;background:#091722;font:17px/1.7 "Microsoft YaHei",sans-serif;padding:0 5%}nav,.links{display:flex;align-items:center;gap:7px;flex-wrap:wrap}nav{font-size:15px;position:sticky;top:0;background:#091722f5;padding:14px 0;border-bottom:1px solid #365060}a{color:#62f2ca;text-decoration:none}nav a,.links a{padding:4px 12px;border:1px solid #365060;border-radius:5px}nav a:hover,.links a:hover{background:#62f2ca;color:#091722}header,section{display:grid;grid-template-columns:45% 52%;align-items:center;gap:3%;padding:52px 0;border-bottom:1px solid #365060;scroll-margin-top:85px}h1{font-size:clamp(34px,4vw,68px);margin:4px 0 17px;line-height:1.32}h2{font-size:32px;margin:6px 0}p{color:#bdd0da}b{color:#62f2ca}video,img{display:block;width:100%;max-height:420px;object-fit:contain}figure{margin:0;display:grid;gap:7px}aside{margin:12px 0 25px;padding:8px 0 8px 18px;border-left:3px solid #f4bc63;color:#f6deb8}.links{font-size:15px}
@media(max-width:800px){header,section{display:block;padding:24px 0;scroll-margin-top:15px}figure,video{margin:18px 0}nav{position:static}}
@page{size:A4 landscape;margin:10mm}
@media print{body{background:white;padding:0;color:#152e3b;font-size:15px}nav,.links,header{display:none}section{grid-template-columns:39% 58%;padding:0;height:182mm;break-after:page;border:0}section:last-child{break-after:auto}img{height:87mm}strong{color:#8a4409}aside{background:#fff7e9;padding:14px}p,aside,b{color:#163a53}h2{font-size:24px}}
</style><header><div><b>●●●　DreamEDA　/　许愿台</b><h1>从一句愿望<br>到一块电路板</h1>
<p>先看 A 的原理图和 PCB，再看 B 怎样改变频率和增加测试点。共 30 份工程，含同一电路的布局和层数变体。所有截图来自工程导出。各板仍需实物验证。</p>
<div class="links"><a href="docs/fab/connectors.csv">孔位表</a><a href="docs/fab/README.md">工艺复核</a><a href="README.md">复现说明</a><a href="cases/C/out/report.html">拒单示例 C</a><a href="docs/KNOWN_ISSUES.md">已知风险</a></div></div>
<video controls preload="metadata" src="docs/demo/wish2board-demo.mp4"></video></header>'''
    nav='<nav>选择案例 '+''.join(f'<a href="#{k}">{k}</a>' for k in KEYS)+'</nav>'
    save(ROOT/'index.html',head+nav+'<main>'+cards+'</main></html>')
if __name__=='__main__':bom();page()

