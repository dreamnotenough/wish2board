"""按独立通道的电气指标合成无源信号调理板。"""
import math
import re
import json
import hashlib
import shutil
from device_values import apply, records
import os
import subprocess
from pathlib import Path
from nativepatch import ensure, export_native

E24 = (10,11,12,13,15,16,18,20,22,24,27,30,33,36,39,43,47,51,56,62,68,75,82,91)


def select(spec):
    match = re.fullmatch(r'(低通|高通)\s*([\d.]+)\s*(k?hz|千赫兹|赫兹)',spec,re.I)
    resistors = [x*scale for scale in (100,1000) for x in E24]
    if match:
        kind = match[1]
        target = float(match[2])*(1000 if match[3].lower().startswith(('k','千')) else 1)
        ensure(2 <= target <= 100000,'截止频率范围为 2 Hz 至 100 kHz')
        caps = [v*scale for scale in (0.01,0.1,1,10) for v in (10,15,22,33,47,68)] + [1000]
        def score(r,c):
            actual = 1e9/(2*math.pi*r*c)
            return abs(actual/target-1),abs(r-10000),r,c,actual
        error,_,r,c,actual = min(score(r,c) for r in resistors for c in caps)
        parts = [('R',f'{r/1000:g}k'),('C',f'{c:g}nF')]
        if kind=='高通':
            parts.reverse()
        result = f'{actual:.3f} Hz'
    else:
        match = re.fullmatch(r'分压\s*([\d.]+)\s*V?\s*(?:到|转|→|->)\s*([\d.]+)\s*V',spec,re.I)
        ensure(match,'每行填写低通 1 kHz、高通 100 Hz 或分压 5 V 转 3 V')
        vin,vout = map(float,match.groups())
        ensure(0<vout<vin<=5,'分压须满足 0 < 输出 < 输入 ≤ 5 V')
        error,_,r,b,actual = min((abs(vin*b/(r+b)/vout-1),abs(r+b-20000),r,b,vin*b/(r+b)) for b in resistors for r in resistors)
        parts = [('R',f'{v/1000:g}k') for v in (r,b)]
        result = f'{actual:.4f} V'
    ensure(error<=0.05,'标准值无法满足 5% 标称误差')
    return parts,f'{spec} → {result}，偏差 {error:.2%}'


def compose(text, width_mm=26.67):
    ensure(25.4<=float(width_mm)<=80,'板宽须介于 25.4 和 80 mm')
    width = round(float(width_mm)/0.0254)
    ensure(1000<=width<=3150,'板宽须介于 25.4 和 80 mm')
    right_x = width-200
    mid = (width-1050)//2

    specs = [v.strip() for v in re.split('[，,；;。\n]',text) if v.strip()]
    expanded=[]
    for spec in specs:
        match=re.fullmatch(r'(?:做一块|请做|需要|我想要|做)?\s*(?:([1-4一二三四两])路)?\s*(.*)',spec)
        count='一二三四'.find((match[1] or '').replace('两','二'))+1
        count=count or int(match[1] or 1)
        content=re.sub(r'(滤波器?|截止频率|为|的|信号|电路|输入|输出|将|分压板)','',match[2])
        content=re.sub(r'([\d.]+\s*(?:[kK]?[hH][zZ]|千赫兹|赫兹))\s*(低通|高通)',r'\2 \1',content)
        expanded += [content.strip()]*count
    specs=expanded
    ensure(1<=len(specs)<=4,'支持 1 至 4 路独立信号')
    parts,tracks,wires,summary = [],[],[],[]
    sch,pcb = {},{}
    counts = {'R':0,'C':0}
    def wire(net,*points):
        wires.append(dict(net=net,points=points,label=False))
    def route(net,*points):
        tracks.append(dict(net=net,points=points,layer=1,width=12 if net=='GND' else 10))
    for index,spec in enumerate(specs):
        pair,note = select(spec)
        summary.append(note)
        i = index+1
        left,right = f'J{2*i-1}',f'J{2*i}'
        a,b = f'IN{i}',f'OUT{i}'
        y = 800-index*190
        h = 690*index
        for ref,net,x,sx,angle in [(left,a,200,300,180),(right,b,right_x,800,0)]:
            parts.append(dict(id=ref,ic='XH2.54-2PIN-直针',value='XH2.54-2P',pins={'1':net,'2':'GND'}))
            pcb[ref]=[x,h+470,0]
            sch[ref]=[sx,y,angle]
        for j,(kind,value) in enumerate(pair):
            counts[kind]+=1
            ref=kind+str(counts[kind])
            parts.append(dict(id=ref,symbol='RES' if kind=='R' else 'CAP',footprint=kind+'0603',value=value,pins={'1':b if j else a,'2':'GND' if j else b}))
            sch[ref]=[610,y-40,270] if j else [470,y+40,0]
            pcb[ref]=[610+mid,h+194,270] if j else [470+mid,h+260,0]
        wire(a,[320,y-5],[380,y-5],[380,y+40],[450,y+40])
        wire(b,[490,y+40],[610,y+40])
        wire(b,[610,y+40],[730,y+40],[730,y+5],[780,y+5])
        wire(b,[610,y+40],[610,y-20])
        for x,sy,tx in [(320,y+5,345),(780,y-5,755),(610,y-60,610)]:
            points=[[x,sy]]
            if tx!=x:points.append([tx,sy])
            points.append([tx,y-90])
            wire('GND',*points)
        delta = [29.66 if k=='R' else 27.56 for k,v in pair]
        route(a,[151,h+470],[151,h+300],[191,h+260],[470+mid-delta[0],h+260])
        route(b,[470+mid+delta[0],h+260],[610+mid,h+260],[right_x-89,h+260],[right_x-49,h+300],[right_x-49,h+470])
        route(b,[610+mid,h+260],[610+mid,h+194+delta[1]])
        route('GND',[249,h+470],[249,h+580],[right_x+49,h+580],[right_x+49,h+470],[right_x+49,h+110],[610+mid,h+110],[610+mid,h+194-delta[1]])
        if index:route('GND',[right_x+49,h-110],[right_x+49,h+110])
    design=dict(name='信号调理板',sheet='Schematic1',sheetNames=['P1'],powers={'GND':'down'},frame={'titleBlock':True},
        board=dict(width=width,height=690*len(specs),layers=2),parts=parts,
        sch=dict(place=sch,wires=wires,flags=[dict(net='GND',at=w['points'][-1],kind='down') for w in wires if w['net']=='GND']),
        pcb=dict(place=pcb,mode='routed',tracks=tracks,vias=[]))
    return dict(ok=True,design=design,summary=f'{width*.0254:.2f} × {690*len(specs)*.0254:.2f} mm · 双层共地 · '+' · '.join(summary),items=[[p['id'],p['value'],str(p['pins'])] for p in parts])

def tidy_sheet(out, design):
    # 将连接器标注放在符号外侧，长导线只保留一次网络名。
    sheet=next(out.glob('sch/**/*.esch2'))
    rows=records(sheet)
    refs={b['parentId']:b['value'] for h,b,_ in rows if h.get('type')=='ATTR' and b.get('key')=='Designator'}
    seen=set()
    lines=[]
    active=False
    for header,body,raw in rows:
        if header.get('type')=='DOCHEAD':
            active=body['docType']=='SCH_PAGE'
        if active and header.get('type')=='ATTR':
            key=body['key']
            ref=refs.get(body['parentId']) or ''
            if ref.startswith('J') and key in ('Name','Designator'):
                x,y,angle=design['sch']['place'][ref]
                body.update(x=x-42,y=y+(25 if key=='Designator' else -39),
                            valueVisible=True,fontSize=9,align='LEFT_BOTTOM')
            elif key=='NET':
                net=body['value']
                body['valueVisible']=net!='GND' and net not in seen
                if net.startswith('IN'):
                    body.update(x=415,y=design['sch']['place']['J'+str(2*int(net[2:])-1)][1]+40)
                seen.add(net)
            else:
                lines.append(raw)
                continue
            raw=raw.partition('||')[0]+'||'+json.dumps(body,ensure_ascii=False,separators=(',',':'))+'|'
        lines.append(raw)
    sheet.write_text('\n'.join(lines)+'\n','utf8')
    ensure(len(records(sheet))==len(rows),'整理标注时文档记录数变化')


def ground_planes(folder, design, run):
    pcb = next((folder/'out/pcb').glob('*.epcb2'))
    rows = records(pcb)
    ensure([b.get('docType') for h,b,_ in rows if h.get('type')=='DOCHEAD'][-1]=='PCB','工程末段缺少板文档')
    ticket = max(int(h.get('ticket',0)) for h,_,_ in rows)
    w = design['board']['width'] - 16
    h = design['board']['height'] - 16
    lines = [line for _,_,line in rows]
    def add(tag, body):
        nonlocal ticket
        ticket += 1
        raw = json.dumps(dict(partitionId='',groupId=0,**body),ensure_ascii=False,separators=(',',':'))
        uid = hashlib.sha256((tag+raw).encode()).hexdigest()[:16]
        header = json.dumps(dict(type=tag,ticket=ticket,id=uid),separators=(',',':'))
        lines.append(header+'||'+raw+'|')
    for layer in (1,2):
        add('POUR',dict(netName='GND',layerId=layer,width=0.2,name=f'GND L{layer}',order=1,
            path=[[16,16,'L',w,16,w,h,16,h,16,16]],
            pourType=dict(pourType='SOLID',fineness=8),keepIsland=False,locked=False,zIndex=-1))
    for ref,(x,y,angle) in design['pcb']['place'].items():
        if ref.startswith('J'):
            i=int(ref[1:])
            label=('IN' if i%2 else 'OUT')+str((i+1)//2)
            add('STRING',dict(layerId=3,x=x-89,y=y-162,text=label,fontFamily='default',fontSize=32,
                strokeWidth=6,bold=0,italic=0,origin='LEFT_BOTTOM',angle=0,reverse=False,
                expansion=0,mirror=False,locked=False,zIndex=-1,specialColor=None))
    pcb.write_text('\n'.join(lines)+'\n',encoding='utf8')
    script=Path(__file__).resolve().parents[1]/'tools/signal_planes.js'
    raw=run('eda.js','run','--file',str(script),'--pcb','--save')
    review=json.loads(raw)['value']
    ensure(review['saved'] and review['count']==2 and review['results']==[True,True],'铺铜或 PCB 规则复核失败')
    proof=run('netcheck.js','--design',str(folder/'design.json'))
    ensure('netcheck: OK' in proof,'铺铜后网表不一致')
    (folder/'out/netcheck.txt').write_text(proof,'utf8')


def generate(folder,design):
    skill=Path(os.environ['EASYEDA_SKILL'])
    out=folder/'out'
    source=folder/'design.json'
    source.write_text(json.dumps(design,ensure_ascii=False,indent=2),'utf8')
    def run(script,*args):
        proc=subprocess.run(['node',str(skill/script),'--dir',str(out),*args],capture_output=True,encoding='utf8',timeout=900,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        log=proc.stdout+proc.stderr
        (folder/(script+'.log')).write_text(log,'utf8')
        ensure(proc.returncode==0,log[-800:])
        return log
    log=run('build.js','--design',str(source),'--allow-lint')
    ensure('sch drc (client): 0 fatal / 0 error' in log and 'netcheck: OK' in log,'原理图或网表未通过')
    apply(folder)
    tidy_sheet(out,design)

    ground_planes(folder,design,run)
    check=run('drc.js','--clearance','6')
    ensure('(0 error(s)' in check,'布线检查失败')
    (out/'drc.txt').write_text(check,'utf8')
    values={p['id']:p['value'] for p in design['parts'] if p['id'][0] in 'RC'}
    result=export_native(out,folder/'export.js',values)
    ensure(result['parts']==len(design['parts']),'物料表器件数量异常')
    run('eda.js','screenshot','--out',str(out/'shots'),'--doc','pcb')
    shutil.copy2(out/'shots/pcb.png',out/'pcb.png')
    result['warnings']=[line for line in check.splitlines() if line.startswith('warn ')]
    return result
