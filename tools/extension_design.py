"""从已验证的受电前端派生电源采样板与多通道调光原型。"""
from pathlib import Path
from copy import deepcopy
import sys,json,subprocess
from timer_audit import SK,read,write,need

ROOT=Path(__file__).resolve().parents[1]
A=read(ROOT/'cases/A/design.json')
parts={p['id']:p for p in A['parts']}

def common():
    d=deepcopy(A)
    d['parts']=[deepcopy(parts[k]) for k in ('J1','C1','R1','R2')]
    d['pcb']['place']={k:v for k,v in A['pcb']['place'].items() if k in ['J1','C1','R1','R2']}
    d['sch']['place']={k:v for k,v in A['sch']['place'].items() if k in ['J1','C1','R1','R2']}
    d['sch']['wires']=[deepcopy(w) for w in A['sch']['wires'] if all(y>600 and x<640 for x,y in w['points'])]
    d['sch']['flags']=[deepcopy(f) for f in A['sch']['flags'] if f['at'][1]>600 and f['at'][0]<640]
    d['blocks']=[dict(title='01  USB-C 受电',desc='5 V 输入   /   CC1、CC2 独立下拉',parts=['J1','C1','R1','R2'])]
    d['sch']['frames']={'1':[75,610,650,985]}
    d.pop('frequency_hz',None)
    d['powers']={'GND':'down','VBUS':'up'}
    return d

def power_board():
    d=common()
    d['name']='双路电源与压降测量'
    d['powers']['V33']='up'
    d['parts'][1]['value']='1uF'
    sch=d['sch']
    def add(p,x,y,a=0):
        d['parts'].append(p)
        sch['place'][p['id']]=[x,y,a]
    def wire(net,*points,label=False):
        sch['wires'].append(dict(net=net,points=points,label=label))
    def flag(net,*points):
        wire(net,*points)
        sch['flags'].append(dict(net=net,at=points[-1],kind='down' if net=='GND' else 'up'))
    def connect(k,net,x,y):
        p=deepcopy(parts['J2']);p['id']=k;p['pins']['1']=net
        add(p,x,y)
        flag('GND',(x-20,y-5),(x-55,y-5),(x-55,y-60))
    for k,val,x,net in [('C2','4.7uF',170,'VBUS'),('C3','100nF',300,'VBUS'),('C4','22uF',980,'V33'),('C5','100nF',1110,'V33')]:
        add(dict(id=k,value=val,symbol='CAP',footprint='C0603',pins={'1':net,'2':'GND'}),x,365,270)
        flag(net,(x,385),(x,465));flag('GND',(x,345),(x,265))
    add(dict(id='U1',ic='AMS1117-3.3',value='AMS1117-3.3',pins={'1':'GND','2':'V33','3':'VBUS','4':'V33'}),650,380)
    flag('GND',(590,390),(520,390),(520,455),(455,455),(455,430))
    flag('V33',(590,380),(435,380),(435,345),(400,345),(400,400))
    flag('VBUS',(590,370),(555,370),(555,305),(625,305),(625,330))
    flag('V33',(700,380),(805,380),(805,465))
    connect('J3','V33',1490,380)
    flag('V33',(1470,385),(1350,385),(1350,465))
    add(dict(id='R3',symbol='RES',footprint='R0603',value='0.1R',pins={'1':'VBUS','2':'LOAD'}),1110,760)
    connect('J2','LOAD',1490,755)
    for k,x,n in [('TP1',950,'VBUS'),('TP2',1270,'LOAD')]:
        add(dict(id=k,symbol='TEST_POINT',footprint='TP0.5',value=k,pins={'1':n}),x,855)
        wire(n,(x,855),(x,760))
    flag('VBUS',(950,760),(790,760),(790,850))
    wire('VBUS',(950,760),(1090,760))
    wire('LOAD',(1130,760),(1270,760))
    wire('LOAD',(1270,760),(1470,760),label=True)
    d['blocks']+=[dict(title='02  负载支路',desc='TP1 与 TP2 跨接采样电阻   /   100 mA 对应 10 mV',parts=['TP1','TP2','R3','J2']),
        dict(title='03  线性稳压',desc='5 V 转 3.3 V   /   轻载验证',parts=['C2','C3','U1']),
        dict(title='04  输出',desc='3.3 V   /   J3 第一脚为正',parts=['C4','C5','J3'])]
    sch['frames'].update({'2':[690,610,1615,985],'3':[75,205,865,590],'4':[895,205,1615,590]})
    d['pcb']['place'].update(U1=[1020,490,180],C2=[680,371,90],C3=[780,371,90],C4=[1320,462,90],C5=[1420,462,90],
         J2=[1510,915,0],J3=[1590,490,0],TP1=[835,850,0],TP2=[1095,850,0],R3=[965,755,0])
    return d

def build(root,d):
    root.mkdir(parents=True,exist_ok=True)
    write(root/'design.json',d)
    r=subprocess.run(['node',str(SK/'build.js'),'--design',str(root/'design.json'),'--dir',str(root/'base'),'--force','--allow-drc','--allow-lint'],capture_output=True,encoding='utf8',timeout=750)
    log=r.stdout+r.stderr
    (root/'build.log').write_text(log,encoding='utf8')
    need(not r.returncode and 'netcheck: OK' in log and 'sch drc (client): 0 fatal / 0 error' in log,log[-1000:])
    print(root,'工程放置完成')

def dimmer(channels):
    d=common()
    d['name']=str(channels)+'通道低压调光'
    d['board']['width']=1660+1000*(channels-1)
    d['parts'][1]['value']='4.7uF'
    sch=d['sch']
    # 一行一路，定时和驱动使用相同的相对坐标。
    ids=['U3','R5','R6','C5','C4','C3','C7','R7','C6','Q1','R8','D3']
    for i in range(channels):
        row=i+1
        idx=str(row)
        dy=i*390
        dx=i*1000-390
        def ref(k):
            if k[0] in 'RC':return k[0]+str(row*10+int(k[1:]))
            return k[0]+idx
        def net(n):
            return 'VBUS' if n=='VBAT' else n if n=='GND' else n+idx
        for k in ids:
            p=deepcopy(parts[k])
            p.update(id=ref(k),pins={pin:net(n) for pin,n in p['pins'].items()})
            if k=='C7':p['value']='470nF'
            if k=='R8':p['value']='330R'
            d['parts'].append(p)
            x,y,a=A['sch']['place'][k]
            sch['place'][ref(k)]=[x,y+dy,a]
            x,y,a=A['pcb']['place'][k]
            d['pcb']['place'][ref(k)]=[x+dx,y,a]
        for w in A['sch']['wires']:
            if all(y<600 for x,y in w['points']):
                sch['wires'].append(dict(net=net(w['net']),points=[[x,y+dy] for x,y in w['points']],label=w['label']))
        for f in A['sch']['flags']:
            x,y=f['at']
            if y<600:sch['flags'].append(dict(net=net(f['net']),at=[x,y+dy],kind=f['kind']))
        j='J'+str(row+1)
        p=deepcopy(parts['J2'])
        p.update(id=j,pins={'1':'VBUS','2':net('LED_K')})
        d['parts'].append(p)
        sch['place'][j]=[1690,370+dy,0]
        sch['wires']+=[dict(net='VBUS',points=[[1670,375+dy],[1620,375+dy],[1620,485+dy]],label=False),
                        dict(net=net('LED_K'),points=[[1670,365+dy],[1480,365+dy]],label=False)]
        sch['flags'].append(dict(net='VBUS',at=[1620,485+dy],kind='up'))
        d['pcb']['place'][j]=[1420+1000*i,520,180]
        for n,title,keys,x1,x2 in [(0,'独立定时',ids[:7],75,830),(1,'灯光驱动与输出',ids[7:],850,1800)]:
            block=str(2+2*i+n)
            d['blocks'].append(dict(title='通道 '+idx+'  /  '+title,desc='标称 1.02 Hz' if not n else '仅接自带限流的轻载指示灯',parts=[ref(k) for k in keys]+([j] if n else [])))
            sch['frames'][block]=[x1,205+dy,x2,575+dy]
    shift=(channels-1)*390
    for k in ('J1','C1','R1','R2'):sch['place'][k][1]+=shift
    for w in sch['wires'][:len(common()['sch']['wires'])]:
        for pt in w['points']:pt[1]+=shift
    for f in sch['flags'][:len(common()['sch']['flags'])]:f['at'][1]+=shift
    sch['frames']['1']=[75,610+shift,650,985+shift]
    return d

if __name__=='__main__':
    for arg in sys.argv[1:]:
        root=Path(arg).resolve()
        build(root,power_board() if root.name=='R' else dimmer({'L':3,'M':4}[root.name]))
