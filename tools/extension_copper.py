"""为扩展样板添加手工等角走线与原生地平面。"""
from pathlib import Path
import sys,shutil,subprocess
from timer_copper import copper
from timer_audit import need,read,write,SK
from timer_prepare import POS,encode
from device_values import apply,records
from legacy_planes import pour

def route(k):
    t=copper()['tracks']
    tracks=[t[i] for i in [*range(7),*range(10,16),22]]
    vias=[]
    def via(n,x,y):
        vias.append(dict(net=n,at=[x,y],drill=12,diameter=26))
    def line(n,w,*pts,l=1):
        for (x,y),(a,b) in zip(pts,pts[1:]):
            need(x==a or y==b or abs(x-a)==abs(y-b),str((n,x,y,a,b)))
        tracks.append(dict(net=n,width=w,points=pts,layer=l))
    def g(*pts,l=1):line('GND',17,*pts,l=l)
    via('GND',370,570)
    for x in [165,355]:via('VBUS',x,770)
    if k=='R':
        line('VBUS',24,(478,600),(478,495),(630,343),(680,343),(780,343),(816,343),(872,399),(903,399))
        line('VBUS',24,(535,675),(615,755),(935,755))
        line('VBUS',10,(935,755),(840,850),(835,850))
        line('LOAD',24,(995,755),(1301,755),(1461,915))
        line('LOAD',10,(995,755),(1090,850),(1095,850))
        line('V33',26,(903,490),(1137,490),(1193,434),(1320,434),(1420,434),(1485,434),(1541,490))
        g((680,399),(780,399),(780,505),(856,581),(903,581))
        g((1320,490),(1420,490),(1420,565))
        for x,y in [(780,505),(1420,565)]:via('GND',x,y)
        g((370,570),(715,570),(780,505),(1360,505),(1420,565),(1559,565),(1564,565),(1639,490),l=2)
        g((1559,915),(1559,565),l=2)
    else:
        count=3 if k=='L' else 4
        line('VBUS',22,(535,675),(535,965),(585,1015),(1174+1000*(count-1),1015))
        line('VBUS',22,(478,600),(478,220))
        via('VBUS',478,220)
        line('VBUS',22,(478,220),(845+(count-1)*1000,220),l=2)
        g((370,570),(370,380),(435,315),(695,315),l=2)
        for j in range(count):
            dx=j*1000-390
            def n(net):return {'VBAT':'VBUS','GND':'GND'}.get(net,net+str(j+1))
            for i in [28,29,30,33,*range(35,42),*range(43,53)]:
                a=t[i]
                line(n(a['net']),a['width'],*((x+dx,y) for x,y in a['points']),l=a['layer'])
            for x,y,net in [(1085,395,'GND'),(1170,970,'THRS'),(1135,550,'THRS'),(1235,395,'VBAT'),(1358,525,'GND'),(1530,533,'GND'),(1500,330,'GND'),(992,895,'GND')]:
                via(n(net),x+dx,y)
            line('VBUS',20,(1085+dx,740),(1085+dx,672))
            line('VBUS',20,(1235+dx,395),(1235+dx,220),l=2)
            line('VBUS',20,(1859+dx,520),(1859+dx,1015))
            if j==count-1:line('VBUS',20,(1564+dx,1015),(1859+dx,1015))
            line(n('LED_K'),12,(1621+dx,770),(1761+dx,630),(1761+dx,520))
            g((992+dx,895),(1052+dx,895),(1052+dx,795))
            g((992+dx,895),(992+dx,488),(1085+dx,395),(1085+dx,315),l=2)
            if j:g((1085+dx,315),(1085+dx,275),(1530+dx-1000,275),(1500+dx-1000,305),(1500+dx-1000,330),l=2)
    return dict(tracks=tracks,vias=vias)

def prepare(root):
    k=root.name
    need('netcheck: OK' in (root/'build.log').read_text('utf8'),'未完成网表验证')
    out=root/'out'
    if out.exists():out.rename(root/('old-'+str(out.stat().st_mtime_ns)))
    shutil.copytree(root/'base',out)
    apply(root)
    path=out/'pcb/PCB1.epcb2'
    plan=read(root/'plan.json') if (root/'plan.json').exists() else None
    write(root/'tracks.json',{key:plan[key] for key in ('tracks','vias')} if plan else route(k))
    subprocess.run([sys.executable,str(Path(__file__).with_name('epcb_add_copper.py')),'--epcb',str(path),'--tracks',str(root/'tracks.json'),'--apply'],check=True)
    for f in out.rglob('*.bak*'):f.rename(root/(str(f.stat().st_mtime_ns)+f.name))
    if plan:pos=plan["pos"]
    else:
        pos={x:POS[x] for x in ['J1','C1','R1','R2']}
        if k=='R':
            pos.update(U1=(990,635),C2=(655,269),C3=(755,269),C4=(1290,358),C5=(1390,358),J2=(1480,764),J3=(1560,340),TP1=(795,911),TP2=(1065,911),R3=(945,680))
        else:
            for j in range(1,4 if k=='L' else 5):
                for ref in ['U3','R5','R6','C5','C4','C3','C7','R7','C6','Q1','R8','D3']:
                    name=ref[0]+str(j*10+int(ref[1:]) if ref[0] in 'RC' else j)
                    x,y=POS[ref]
                    pos[name]=(x+1000*(j-1)-390,y)
                pos['J'+str(j+1)]=(1390+1000*(j-1),665)
    lines=[];active=False;ticket=0
    for h,b,raw in records(path):
        ticket=max(ticket,h.get('ticket',0))
        if h.get('type')=='DOCHEAD':active=b['docType']=='PCB'
        if active and h.get('type')=='ATTR' and b['key']=='Designator':
            x,y=pos[b['value']]
            b.update(x=x,y=y,fontSize=30,strokeWidth=6,angle=0,origin='LEFT_BOTTOM')
            raw=encode(h)+'||'+encode(b)+'|'
        lines.append(raw)
    def mark(x,y,label,size=36):
        nonlocal ticket
        ticket+=1
        lines.append(encode(dict(type='STRING',ticket=ticket,id=f'wb{ticket:014x}'))+'||'+encode(dict(partitionId='',groupId=0,layerId=3,x=x,y=y,text=label,fontFamily='default',fontSize=size,strokeWidth=6,bold=0,italic=0,origin='LEFT_BOTTOM',angle=0,reverse=False,expansion=0,mirror=False,locked=False,zIndex=-1,specialColor=None))+'|')
    if plan:
        for x,y,size,txt in plan["silk"]:mark(x,y,txt,size)
    else:
        mark(85,95,'WishBoard    /    '+k+'    2L',50)
        mark(100,405,'USB-C  5V')
        if k=='R':
            mark(1200,105,'J3   3V3    GND');mark(1310,664,'J2   LOAD    GND')
        else:
            for i in range(3 if k=='L' else 4):
                mark(830+1000*i,96,'CH '+str(i+1)+'    /    TLC555',44)
                mark(1300+1000*i,351,'K    +5V')
    path.write_text('\n'.join(lines)+'\n',encoding='utf8')
    if plan or k in ('L','M','R'):
        from slot_review import widen
        widen(path)
        from ph_upgrade import install
        install(out,read(root/'design.json'),k)
    pour(root)
    for script,params in [('netcheck',['--design',root/'design.json']),('drc',['--clearance','6'])]:
        r=subprocess.run(['node',str(SK/(script+'.js')),'--dir',str(out),*params],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8')
        (root/(script+'-local.txt')).write_text(r.stdout,encoding='utf8')
        print(r.stdout.strip().splitlines()[-1])

if __name__=='__main__':
    for arg in sys.argv[1:]:prepare(Path(arg).resolve())
