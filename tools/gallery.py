"""从交付工程生成可离线筛选的看板与 GitHub 导航。"""
from html import escape
import csv,re
from stm40 import root,read,advanced,series,courses

def render():
    cards=[];lines=['# 40 份 STM32 工程','','[演示](demo/README.md) · [新板装配与走线](fab/stm40.csv) · [槽孔复核](fab/stm40-slots.csv) · [未接引脚](fab/stm40-nc.csv) · [按位号查三维模型](fab/assembly40.csv)','',
    '完整解压后用嘉立创 EDA 专业版打开对应 out 目录下的 .eprj3。保留相邻的 sch 与 pcb。尚未实板验证，先核对接线、模块版本和供电。']
    def section(title):
        lines.extend(['','## '+title,'','| 板号 | 应用 | 主控 | 层数 | 器件 | 资料 |','|---|---|---|---:|---:|---|'])
    def add(group,k,arch=False):
        path=group+'/'+k
        d=root/path
        a=read(d/'design.json')
        title=re.sub(r'^(WB-)?'+k+r'\s+','',a['name']).replace(' 集成版','')
        n=len(a['parts']);layers=a['board']['layers']
        chip=next((p.get('value') for p in a['parts'] if 'STM32' in str(p.get('value'))),'—')
        label=k+(' 旧版' if group=='labs' else '')
        entry,=(d/'out').glob('*.eprj3')
        if group in ('advanced','cases'):
            pic=f'docs/3d/{k}.jpg';angle=f'docs/3d/{k}-tilt.jpg'
            sch=path+'/out/sch.png';pcb=path+'/out/pcb.png'
        else:
            pic=path+'/review/front.jpg';angle=path+'/review/tilt.jpg'
            sch=path+'/review/schematic.png';pcb=path+('/pcb.png' if group=='labs' else '/review/pcb.jpg')
        links=[('原理图',sch),('PCB',pcb),('三维',pic),('旋转',angle)]
        if (d/'README.md').exists():links.append(('接线',path+'/README.md'))
        links.append(('工程',entry.relative_to(root).as_posix()))
        if group in ('series','integrated','labs'):links.append(('固件',f'{group}/firmware/{k}.hex'))
        elif (d/'firmware/main.c').exists():links.append(('固件',path+'/firmware/main.c'))
        for _,f in links:
            if not (root/f).is_file():raise FileNotFoundError(f)
        tags=''.join(f'<a href="{escape(f)}">{t}</a>' for t,f in links)
        metadata='hidden data-archive="1"' if arch else ''
        cards.append(f'<article {metadata} data-group="{group}" data-layers="{layers}" data-name="{escape(label+" "+title+" "+chip)}"><a class="pic" href="{pic}"><img loading="lazy" src="{pic}" alt="{label} 三维预览"></a><div class="info"><div><span class="id">{label}</span><small>{layers} 层 · {n} 件 · {chip}</small></div><h3>{escape(title)}</h3><div class="actions">{tags}</div></div></article>')
        md=' · '.join(f'[{t}](../{f})' for t,f in links if t not in ('工程','旋转'))
        lines.append(f'| [{label}](../{path}/) | {title} | {chip} | {layers} | {n} | {md} |')
    for group,title,keys in [('integrated','集成测控 · 12 份',['L12','L2','L6']+[k for k in courses if k not in ('L12','L2','L6')]),('series','测量与通信 · 18 份',series),('advanced','主控基础平台 · 10 份',advanced)]:
        section(title)
        for k in keys:add(group,k)
    section('归档 · 外接显示版本')
    for k in courses:add('labs',k,True)
    section('归档 · 基础电路与比赛生成案例')
    for row in csv.DictReader((root/'docs/fab/boards.csv').read_text('utf-8-sig').splitlines()):
        if row['板号'] not in advanced:add('cases',row['板号'],True)
    template=(root/'tools/gallery.html').read_text('utf-8-sig')
    (root/'index.html').write_bytes(template.replace('{{cards}}','\n'.join(cards)).encode())
    (root/'docs/boards.md').write_bytes(('\n'.join(lines)+'\n').encode())

if __name__=='__main__':render()
