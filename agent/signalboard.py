"""按独立通道的电气指标合成无源信号调理板。"""
import math
from bisect import bisect_left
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


# 电阻取 E24；电容以整数 pF 枚举 E6，避免 0.1 nF 一类值的浮点比较误判。
RESISTORS = tuple(x*scale for scale in (100,1000) for x in E24)
CAPS_PF = tuple(x*scale for scale in (10,100,1000,10000) for x in (10,15,22,33,47,68))+(1000000,)
NUM = r'(?:\d+(?:\.\d+)?|\.\d+)'
HZ = r'(?:[kK]?[hH][zZ]|千赫兹|赫兹)'
OHM = r'(?:[kK]|M)?(?:Ω|[Oo][Hh][Mm])|[kK]|M|千欧(?:姆)?|兆欧(?:姆)?|欧(?:姆)?'
PF = r'(?:[pnuµμ][fF]|皮法|纳法|微法)'
EXTRA = r'(?:信号源阻抗|源阻抗|源内阻|源电阻|外部负载|负载|静态电流|输入电流|固定(?:电阻|电容|上臂|下臂)|容许偏差|允许偏差|标称偏差)'
OPTION = re.compile(
    rf'({EXTRA})(?:电阻|阻抗|上限)?\s*(不超过|<=|≤|=|为)?\s*({NUM})\s*'
    rf'({OHM}|{PF}|mA|[uµμ]A|微安|毫安|%)'
)


def _options(spec):
    limits = {}
    def capture(m):
        key,op,number,unit = m.groups()
        v=float(number)
        ensure(math.isfinite(v),'请使用有限数值')
        if key.endswith('电流'):
            ensure(unit in ('mA','uA','µA','μA','微安','毫安') and 0<v<=100000,
                   '分压输入静态电流上限请用 mA 或 µA 表示')
            field='limit_ma'
            v=v if unit in ('mA','毫安') else v/1000
        elif key.endswith('偏差'):
            ensure(unit=='%' and 0<v<=5,'允许标称偏差须大于 0 且不超过 5%')
            field='tolerance'
            v/=100
        elif key=='固定电容':
            ensure(re.fullmatch(PF,unit) and unit[0]!='m','固定电容请用 pF、nF 或 µF 表示')
            v*=1 if unit[0] in 'p皮' else 1000 if unit[0] in 'n纳' else 1e6
            ensure(math.isfinite(v) and round(v) in CAPS_PF and abs(v-round(v))<1e-6,
                   '固定电容须为 100 pF 至 1 µF 范围内的 E6 标准值')
            v=round(v)
            field='fixed_pf'
        else:
            ensure(re.fullmatch(OHM,unit),'阻值请用 Ω、kΩ 或 MΩ 表示')
            v*=1000 if unit[0] in 'kK千' else 1e6 if unit[0] in 'M兆' else 1
            if key.startswith('固定'):
                field={'固定电阻':'fixed_r','固定上臂':'fixed_top','固定下臂':'fixed_bottom'}[key]
                ensure(v in RESISTORS,'固定电阻须为 1 kΩ 至 91 kΩ 的 E24 标准值')
            elif '负载' in key:
                field='load_ohm'
                ensure(1<=v<=1e8,'外部负载应为 1 Ω 至 100 MΩ')
            else:
                field='source_ohm'
                ensure(0<=v<=1e5,'源阻抗应为 0 Ω 至 100 kΩ')
        if field not in ('limit_ma','tolerance'):
            ensure(op in (None,'=','为'),'阻容和外接阻抗须填写确定值')
        ensure(field not in limits,f'{key}重复，请每路只填写一次')
        limits[field]=v
        return ' '
    return OPTION.sub(capture,spec).strip(),limits


def _parallel(r1,r2):
    return r1 if r2 is None else r1*r2/(r1+r2)


def _frequency(number,unit):
    hz=float(number)*(1000 if unit.lower().startswith(('k','千')) else 1)
    ensure(2<=hz<=100000,'截止频率范围为 2 Hz 至 100 kHz')
    return hz


def _choose(spec):
    text,limits=_options(spec)
    source=limits.get('source_ohm',0)
    load=limits.get('load_ohm')
    tolerance=limits.get('tolerance',.05)
    caps=(limits['fixed_pf'],) if 'fixed_pf' in limits else CAPS_PF
    divider=re.fullmatch(
        rf'(分压滤波|分压低通|分压)\s*({NUM})\s*[vV伏]?\s*(?:到|转|→|->|降到)\s*'
        rf'({NUM})\s*[vV伏](?:\s*(?:低通|滤波)?\s*({NUM})\s*({HZ}))?',text)
    rc=re.fullmatch(rf'(低通|高通)\s*({NUM})\s*({HZ})',text)
    delay=re.fullmatch(rf'(?:[rR][cC]\s*)?(?:时间常数|延时|延迟|τ)\s*({NUM})\s*(ms|[µμu]s|毫秒|微秒|s|秒)',text)
    ensure(divider or rc or delay,'每路可填低通 1 kHz、高通 100 Hz、RC 延时 10 ms、分压 5 V 转 3 V 或分压滤波 5 V 转 3 V 100 Hz')
    extra=[]
    if source:extra.append(f'源阻抗 {source:g} Ω')
    if load:extra.append(f'外部负载 {load:g} Ω')
    calc=dict(spec=spec,source_ohm=source,load_ohm=load,tolerance=tolerance)
    def check(error,label):
        ensure(error<=tolerance+1e-12,f'{label}的最优标称偏差 {error:.3%}，超过要求 {tolerance:.3%}，请调整指标或固定元件')
    def resistor(v):return ('R',f'{v/1000:g}k')
    def capacitor(pf):return ('C',f'{pf/1000:g}nF')
    if divider:
        kind,vin,vout,n,u=divider.groups()
        ensure(kind=='分压' or n,'分压滤波还需要截止频率')
        ensure(n or 'fixed_pf' not in limits,'分压不含电容，请改为分压滤波并给出截止频率')
        ensure('fixed_r' not in limits,'分压请分别用固定上臂或固定下臂指定阻值')
        target=_frequency(n,u) if n else None
        vin,vout=float(vin),float(vout)
        ensure(0<vout<vin<=5,'分压须满足 0 < 输出 < 输入 ≤ 5 V')
        upper=(limits['fixed_top'],) if 'fixed_top' in limits else RESISTORS
        lower=(limits['fixed_bottom'],) if 'fixed_bottom' in limits else RESISTORS
        best=None
        # 电流约束作用于信号源的总直流电流。外接负载与下臂并联，不写入物料表。
        for top in upper:
            for bottom in lower:
                down=_parallel(bottom,load)
                current=vin*1000/(source+top+down)
                if current>limits.get('limit_ma',math.inf):continue
                nominal=current*down/1000
                voltage_error=abs(nominal/vout-1)
                req=_parallel(source+top,down)
                # 只比较使截止频率夹住目标值的相邻两颗标准电容。
                if target:
                    ideal=1e12/(math.tau*req*target)
                    j=bisect_left(caps,ideal)
                    choices=caps[max(0,j-1):j+1]
                else:
                    choices=(None,)
                for cap in choices:
                    cutoff=1e12/(math.tau*req*cap) if cap else None
                    freq_error=abs(cutoff/target-1) if cap else 0
                    error=max(voltage_error,freq_error)
                    rank=(round(error,13),round(voltage_error,13),abs(top+bottom-20000),top,bottom)
                    if best is None or rank<best[0]:
                        best=(rank,top,bottom,cap,nominal,current,req,cutoff,error)
        ensure(best,'在现有阻值与负载下无法满足输入静态电流上限')
        _,top,bottom,cap,nominal,current,req,cutoff,error=best
        check(error,'分压与截止频率' if cap else '分压')
        parts=[resistor(top),resistor(bottom)]
        kind='分压滤波' if cap else '分压'
        result=f'{nominal:.4f} V'
        calc.update(input_v=vin,target_v=vout,output_v=nominal,dc_current_ma=current,
                    limit_ma=limits.get('limit_ma'),upper_ohm=top,lower_ohm=bottom,
                    voltage_error=abs(nominal/vout-1))
        if cap:
            parts.append(capacitor(cap))
            result+=f'、{cutoff:.3f} Hz'
            calc.update(cap_nf=cap/1000,target_hz=target,cutoff_hz=cutoff,
                        frequency_error=abs(cutoff/target-1))
        extra.append(f'输入静态电流 {current*1000:.2f} µA')
    else:
        ensure(not {'limit_ma','fixed_top','fixed_bottom'}.intersection(limits),'静态电流和上下臂阻值仅适用于分压类电路')
        if delay:
            kind='RC 时间常数'
            target=float(delay[1])*({'ms':1,'毫秒':1,'秒':1000,'s':1000}.get(delay[2],.001))
            ensure(.0001<=target<=200,'时间常数范围为 0.1 µs 至 200 ms，实际可达范围取决于源阻抗和负载')
        else:
            kind=rc[1]
            target=_frequency(rc[2],rc[3])
        resistors=(limits['fixed_r'],) if 'fixed_r' in limits else RESISTORS
        def score(r,pf):
            # 高通时电容两端分别透过源内阻和下拉电阻回到交流地。
            req=(source+_parallel(r,load)) if kind=='高通' else _parallel(source+r,load)
            actual=req*pf/1e9 if delay else 1e12/(math.tau*req*pf)
            return abs(actual/target-1),abs(r-10000),r,pf,actual,req
        error,_,r,cap,actual,req=min(score(r,pf) for r in resistors for pf in caps)
        check(error,kind)
        parts=[resistor(r),capacitor(cap)]
        if kind=='高通':
            parts.reverse()
            gain=_parallel(r,load)/req
        else:
            gain=req/(source+r)
        calc.update(resistance_ohm=r,cap_nf=cap/1000,passband_gain=gain)
        if delay:
            calc.update(target_ms=target,tau_ms=actual)
            result=f'达到稳态变化量 63.2% 约需 {actual:.6g} ms'
        else:
            calc.update(target_hz=target,cutoff_hz=actual,frequency_error=error)
            result=f'{actual:.3f} Hz'
        if source or load:extra.append(f'通带增益 {gain:.4f}')
    calc.update(kind=kind,equivalent_ohm=req,error=error)
    note='，'.join([f'{text} → {result}',f'偏差 {error:.2%}',*extra])
    return parts,note,calc


def select(spec):
    parts,note,_=_choose(spec)
    return parts,note


def _channels(text):
    # 逗号可引出同一路的附加条件。分号或换行总是另起一路。
    chunks=[]
    for row in re.split('[；;。\n]',text):
        group=[]
        for term in re.split('[，,]',row):
            term=term.strip()
            if not term:continue
            if group and re.match(EXTRA+'|截止频率',term):
                group[-1]+=' '+term
            else:
                group.append(term)
        chunks.extend(group)
    expanded=[]
    for spec in chunks:
        match=re.fullmatch(r'(?:做一块|请做|需要|我想要|做)?\s*(?:([1-4一二三四两])路)?\s*(.*)',spec)
        count='一二三四'.find((match[1] or '').replace('两','二'))+1
        count=count or int(match[1] or 1)
        content=match[2].replace('分压板','分压').replace('分压滤波器','分压滤波')
        content=re.sub(r'((?:低通|高通))滤波器?',r'\1',content)
        content=re.sub(r'截止频率|为|的|信号(?!源)|电路|输入(?!电流)|输出|将','',content)
        content=re.sub(rf'({NUM}\s*{HZ})\s*(低通|高通)',r'\2 \1',content)
        expanded+=[content.strip()]*count
    ensure(1<=len(expanded)<=4,'支持 1 至 4 路独立信号')
    return expanded


def compose(text, width_mm=26.67, height_mm=None, input_side='left'):
    ensure(25.4<=float(width_mm)<=80,'板宽须介于 25.4 和 80 mm')
    width = round(float(width_mm)/0.0254)
    ensure(1000<=width<=3150,'板宽须介于 25.4 和 80 mm')
    right_x = width-200
    specs=_channels(text)
    ensure(input_side in ('left','right'),'输入接口只能位于左侧或右侧')
    minimum=690*len(specs)
    height=minimum
    if height_mm not in (None,''):
        dimension=float(height_mm)
        ensure(math.isfinite(dimension) and 0<dimension<=160,'板高应在 0 至 160 mm 之间')
        height=round(dimension/.0254)
        ensure(height>=minimum, f'{len(specs)} 路板高至少需要 {minimum*.0254:.3f} mm，请增加高度或留空自动计算')
    # 每路占 690 mil，余量均分至通道两端。接口和阻容的焊盘间距保持不变。
    offsets=[690*i+round((height-minimum)*(i+.5)/len(specs)) for i in range(len(specs))]
    calculations=[]
    parts,tracks,wires,summary = [],[],[],[]
    sch,pcb = {},{}
    counts = {'R':0,'C':0}
    def wire(net,*points):
        wires.append(dict(net=net,points=points,label=False))
    def route(net,*points):
        tracks.append(dict(net=net,points=points,layer=1,width=12 if net=='GND' else 10))
    for index,spec in enumerate(specs):
        pair,note,calc = _choose(spec)
        calculations.append(calc)
        summary.append(note)
        i = index+1
        left,right = f'J{2*i-1}',f'J{2*i}'
        a,b = f'IN{i}',f'OUT{i}'
        y = 800-index*190
        h = offsets[index]
        for ref,net,x,sx,angle in [(left,a,200,300,180),(right,b,right_x,800,0)]:
            parts.append(dict(id=ref,ic='XH2.54-2PIN-直针',value='XH2.54-2P',pins={'1':net,'2':'GND'}))
            pcb[ref]=[x,h+470,0]
            sch[ref]=[sx,y,angle]
        # 支路从左向右排布，分压滤波的电容靠近输出端。以板宽与支路数求解元件行。
        taps=[610] if len(pair)==2 else [550,660]
        x0=width//2-(55 if len(pair)==2 else 130)
        px=[x0]+[x0+140+130*j for j in range(len(taps))]
        refs=[]
        for j,(kind,value) in enumerate(pair):
            counts[kind]+=1
            ref=kind+str(counts[kind])
            refs.append(ref)
            parts.append(dict(id=ref,symbol='RES' if kind=='R' else 'CAP',footprint=kind+'0603',value=value,pins={'1':b if j else a,'2':'GND' if j else b}))
            sch[ref]=[taps[j-1],y-40,270] if j else [470,y+40,0]
            pcb[ref]=[px[j],h+194,270] if j else [x0,h+260,0]
        calc.update(channel=i,refs=refs)
        wire(a,[320,y-5],[380,y-5],[380,y+40],[450,y+40])
        prev=490
        for x in taps:
            wire(b,[prev,y+40],[x,y+40])
            wire(b,[x,y+40],[x,y-20])
            wire('GND',[x,y-60],[x,y-90])
            prev=x
        wire(b,[prev,y+40],[730,y+40],[730,y+5],[780,y+5])
        for x,sy,tx in [(320,y+5,345),(780,y-5,755)]:
            wire('GND',[x,sy],[tx,sy],[tx,y-90])
        delta = [29.66 if k=='R' else 27.56 for k,v in pair]
        route(a,[151,h+470],[151,h+300],[191,h+260],[x0-delta[0],h+260])
        route(b,[x0+delta[0],h+260],*[[x,h+260] for x in px[1:]],
              [right_x-89,h+260],[right_x-49,h+300],[right_x-49,h+470])
        route('GND',[249,h+470],[249,h+580],[right_x+49,h+580],[right_x+49,h+470],[right_x+49,h+110],
              *[[x,h+110] for x in reversed(px[1:])])
        for j,x in enumerate(px[1:],1):
            route(b,[x,h+260],[x,h+194+delta[j]])
            route('GND',[x,h+110],[x,h+194-delta[j]])
        if index:route('GND',[right_x+49,offsets[index-1]+580],[right_x+49,h+110])
    if input_side=='right':
        # 水平翻转布局。只旋转水平放置的双脚器件，保持上下两脚的极性及丝印可读性。
        for ref,(x,y,angle) in pcb.items():
            pcb[ref]=[width-x,y,180 if angle==0 else angle]
        for line in tracks:
            line['points']=[[round(width-x,5),y] for x,y in line['points']]

    design=dict(name='信号调理板',sheet='Schematic1',sheetNames=['P1'],powers={'GND':'down'},frame={'titleBlock':True},
        board=dict(width=width,height=height,layers=2),parts=parts,
        sch=dict(place=sch,wires=wires,flags=[dict(net='GND',at=w['points'][-1],kind='down') for w in wires if w['net']=='GND']),
        pcb=dict(place=pcb,mode='routed',tracks=tracks,vias=[]))
    side='右侧输入' if input_side=='right' else '左侧输入'
    return dict(ok=True,design=design,calculations=calculations,
                summary=f'{width*.0254:.2f} × {height*.0254:.2f} mm · 双层共地 · {side} · '+' · '.join(summary),
                items=[[p['id'],p['value'],'　'.join(n+' 脚 '+net for n,net in p['pins'].items())] for p in parts])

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
