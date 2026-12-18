"""对新建的呼吸灯板添加位号、极性提示、接地过孔及可重建的原生铺铜边界。"""
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from device_values import records,apply
from timer_copper import copper

POS={'J1':(218,694),'J2':(810,767),'R1':(313,692),'R2':(145,692),
     'C1':(399,506),'C2':(536,240),'C3':(1015,680),'C7':(1045,953),
     'R3':(542,884),'U2':(553,744),'U3':(949,543),'Q1':(1470,464),
     'R5':(1155,852),'R6':(1210,969),'C5':(1300,753),'C4':(1290,500),
     'C6':(1375,385),'R7':(1135,372),'D3':(1555,688),'R8':(1555,970),
     'TP1':(1030,246)}

def encode(a):return json.dumps(a,ensure_ascii=False,separators=(',',':'))

def decorate(p,case,layers):
    src=records(p)
    ticket=max(int(h.get('ticket',0)) for h,_,_ in src)
    out=[];active=False
    for h,b,raw in src:
        if h.get('type')=='DOCHEAD':active=b['docType']=='PCB'
        if active and h.get('type')=='ATTR' and b['key']=='Designator':
            x,y=POS[b['value']]
            b.update(x=x,y=y,fontSize=34,strokeWidth=6,angle=0,origin='LEFT_BOTTOM')
            raw=encode(h)+'||'+encode(b)+'|'
        out.append(raw)
    if not active:raise RuntimeError('末尾文档不是 PCB')
    def add(typ,body):
        nonlocal ticket
        ticket+=1
        uid=hashlib.sha256((typ+encode(body)).encode()).hexdigest()[:16]
        h=dict(type=typ,ticket=ticket,id=uid)
        out.append(encode(h)+'||'+encode(dict(partitionId='',groupId=0,**body))+'|')
    def text(x,y,size,label):
        add('STRING',dict(layerId=3,x=x,y=y,text=label,fontFamily='default',fontSize=size,strokeWidth=6,bold=0,italic=0,origin='LEFT_BOTTOM',angle=0,reverse=False,expansion=0,mirror=False,locked=False,zIndex=-1,specialColor=None))
    text(85,112,56,'WishBoard   /   '+case+'   '+str(layers)+'L')
    text(85,54,34,'USB-C   5V     |     Li-ion   1S     |     TLC555')
    text(100,398,37,'5V IN')
    text(720,895,42,'+')
    text(928,895,42,'-')
    text(1660,750,33,'K')
    text(1425,70,38,'REV  2.0')
    for layer in [1,2]+list(range(15,15+layers-2)):
        net='VBAT' if layer in (16,18) else 'GND'
        add('POUR',dict(netName=net,layerId=layer,width=0.2,name=f'{net} L{layer}',order=1,
            path=[[15,15,'L',1735,15,1735,1085,15,1085,15,15]],
            pourType=dict(pourType='SOLID',fineness=8),keepIsland=False,locked=False,zIndex=-1))
    p.write_text('\n'.join(out)+'\n',encoding='utf8')


def prepare(root):
    d=json.loads((root/'design.json').read_text(encoding='utf8'))
    if 'netcheck: OK' not in (root/'build.log').read_text(encoding='utf8'):raise RuntimeError('原始工程未通过引脚校验')
    dest=root/'out'
    if dest.exists():raise FileExistsError('请使用新的输出目录，防止覆盖已验证的工程')
    shutil.copytree(root/'base',dest)
    apply(root)
    parts={p['id']:p for p in d['parts']}
    result=copper(parts['J1']['pins']['A6']=='DP','TP1' in parts)
    # 孔距取决于回流和板边几何，不以孔数作为优化目标。
    pts=[(x,y) for x in range(50,1701,150) for y in (35,190)]
    pts+=[(x,y) for x in (42,1708) for y in (320,470,620,770,920)]
    pts+=[(x,1050) for x in (520,650,1030,1280,1470,1680)]
    pts+=[(270,510),(270,345),(810,590),(950,325),(970,680),(1430,880),(1420,710)]
    result['vias'] += [dict(net='GND',at=a,drill=12,diameter=24) for a in pts]
    trackfile=root/'tracks.json'
    trackfile.write_text(json.dumps(result,indent=1),encoding='utf8')
    pcb=dest/'pcb/PCB1.epcb2'
    subprocess.run([sys.executable,str(Path(__file__).with_name('epcb_add_copper.py')),'--epcb',str(pcb),'--tracks',str(trackfile),'--apply'],check=True)
    pcb.with_suffix('.epcb2.bak-copper').rename(root/('before-'+str(pcb.stat().st_mtime_ns)+'.epcb2'))
    decorate(pcb,root.name,d['board']['layers'])
    from slot_review import widen
    widen(pcb)
    from ph_upgrade import install
    install(dest,d,'A')
    from attach_models import attach
    for source in (pcb,next(dest.rglob('*.esch2'))):
        attach(source)
    if d['board']['layers'] in (4,6):
        from multilayer_rules import apply_rules
        template=Path(__file__).resolve().parents[1]/'cases/D/out/export.json'
        apply_rules(pcb,json.loads(template.read_text('utf8'))['value']['review']['expected'])

if __name__=='__main__':
    for arg in sys.argv[1:]:prepare(Path(arg))


