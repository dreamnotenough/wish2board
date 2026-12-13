"""按装配面核对器件、丝印包络，核对 PH 实际铜面、钢网、方向和料号。"""
import itertools,math,re
from collections import defaultdict
import openpyxl
from shapely import box,Point
from device_values import records
from timer_audit import need

PART='B2B-PH-SM4-TB(LF)(SN)'
SCALE=.0254

def flashes(z,layer):
    ger=z.read('Gerber_'+layer).decode()
    apertures={m[1]:tuple(map(float,m.groups()[1:])) for m in re.finditer(r'%ADD(\d+)R,([.\d]+)X([.\d]+)\*%',ger)}
    points=[];ap=None
    for line in ger.splitlines():
        m=re.fullmatch(r'(?:G54)?D(\d+)\*',line)
        if m:ap=m[1]
        p=re.search(r'X(-?\d+)Y(-?\d+)D03',line)
        if p and ap in apertures:points.append((int(p[1])/1e5,int(p[2])/1e5,*apertures[ap]))
    return points

def check_assembly(out,path,d,pads,vias,z):
    # 合并封装图形、丝印笔宽、焊盘和实体外形。矩形包络偏保守。
    fps=defaultdict(list);comp={};attrs=defaultdict(dict);dev={};titles={}
    for h,b,_ in records(path):
        t=h.get('type')
        if t=='DOCHEAD':doc=b['docType'];uid=b['uuid']
        if doc=='FOOTPRINT':
            if t=='META':titles[uid]=b['title']
            if t=='POLY' and b['layerId'] in (3,48):
                a=b['path'];w=b['width']/2
                pts=[a[:2],a[-2:]] if a[2]=='ARC' else [a[:2]]+list(zip(a[3::2],a[4::2]))
                for x,y in pts:
                    if all(isinstance(v,(int,float)) for v in (x,y)):
                        fps[uid].extend([(x-w,y-w),(x+w,y+w)])
        if doc=='DEVICE' and t=='META':dev[uid]=b['attributes']
        if doc=='PCB':
            if t=='COMPONENT':comp[h['id']]=b
            if t=='ATTR':attrs[b['parentId']][b['key']]=b['value']
    import json
    points=defaultdict(list)
    for p in pads:
        _,w,h,_=p['pad']
        for s in (-1,1):points[p['ref']].append(complex(p['x']+s*w/2,p['y']+s*h/2)*SCALE)
    envelopes={};ph={}
    for key,b in comp.items():
        r=attrs[key]['Designator'];unit=dev[json.loads(b['attrs']['DeviceName'])['uuid']]
        uid=attrs[key].get('Footprint') or unit['Footprint'];n=titles[uid]
        o=complex(b['x'],b['y'])*SCALE;rot=1j**(b['angle']/90)
        points[r].extend(o+complex(x,y)*rot*SCALE for x,y in fps[uid])
        if n.startswith('JST_PH'):
            need(unit['Supplier Part']=='C160352' and unit['Manufacturer Part']==PART,r+' 库料号不匹配')
            ph[r]=(o,rot,b['angle'])
        for prefix,w,h in [('TP0.5',.5,.5),('XTAL-5032',5,3.2),('HDR-2.54-2',5.08,2.54),('HDR-2.54-4',10.16,2.54),('LQFP-48',9,9),('SOIC-8',5,6),('USB-C',8.94,7.35)]:
            if n.startswith(prefix):points[r].extend(o+rot*complex(w,h)*s/2 for s in (-1,1))
        q=points[r];xx=[v.real for v in q];yy=[v.imag for v in q]
        envelopes[r]=box(min(xx),min(yy),max(xx),max(yy))
    need(set(envelopes)=={p['id'] for p in d['parts']},'器件包络不完整')
    gaps=[(a.distance(b),r,s) for (r,a),(s,b) in itertools.combinations(envelopes.items(),2)]
    near=min(gaps)
    need(near[0]>0,'包络重叠 '+str([g for g in gaps if not g[0]][:8]))
    info=dict(count=len(envelopes),pairs=len(gaps),minimum_mm=round(near[0],4),nearest=list(near[1:]),connectors=[])
    wanted={p['id']:p['pins'] for p in d['parts'] if p.get('ic')==PART}
    need(set(ph)==set(wanted),'PH 位号不匹配')
    if not ph:return info
    def sheet(tag):
        f=next((out/'manufacture').glob('*'+tag+'.xlsx'))
        return list(openpyxl.load_workbook(f,read_only=True).active.values)[1:]
    bom={s.strip():row for row in sheet('bom') if row[3] for s in row[3].split(',')}
    cpl={row[0]:row for row in sheet('cpl')}
    layers=[flashes(z,t) for t in ('TopLayer.GTL','TopPasteMaskLayer.GTP')]
    board=box(0,0,d['board']['width']*SCALE,d['board']['height']*SCALE)
    for r,(o,rot,angle) in ph.items():
        need(board.covers(envelopes[r]),r+' 座体越界')
        need(bom[r][6:9]==(PART,'JST','C160352'),r+' 物料不符')
        row=cpl[r]
        need(row[9:13]==(4,'T',angle%360,'Yes'),r+' 坐标表方向或面别不符')
        for i,q in [(3,.625j),(5,0),(7,-1-.5j)]:
            actual=complex(*[float(t.replace('mm','')) for t in row[i:i+2]])
            need(abs(actual-o-rot*q)<.002,r+' 坐标偏差')
        land={p['num']:p for p in pads if p['ref']==r}
        need(set(land)=={'1','2','MP1','MP2'},r+' 焊盘集合异常')
        for num,p in land.items():
            fixed=num.startswith('MP');sign=-1 if num.endswith('1') else 1
            a=o+rot*(complex(sign*3.4,1.75) if fixed else complex(sign,-.5))
            w,h=(1.6,3) if fixed else (1,5.5)
            if angle%180:w,h=h,w
            need(not p['hole'] and p['layer']==1 and p['net']==('' if fixed else wanted[r][num]),r+num+' 接脚异常')
            for layer in layers:
                need(any(max(abs(x-y) for x,y in zip(v,(a.real,a.imag,w,h)))<.002 for v in layer),r+num+' 铜或钢网不符')
            body=box(a.real-w/2,a.imag-h/2,a.real+w/2,a.imag+h/2)
            for v in vias:
                gap=body.distance(Point(v['x']*SCALE,v['y']*SCALE))-v['hole']*SCALE/2
                need(gap>.1,r+num+' 焊盘过孔距离不足 '+str(gap))
        center=o+rot*1.75j
        info['connectors'].append(dict(ref=r,angle=angle,body_mm=[round(center.real,4),round(center.imag,4)],nets=wanted[r]))
    return info
