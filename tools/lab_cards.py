"""实验台板卡生成器。物理尺寸单位 mil，符号端点单位为专业版原理图坐标。"""
from pathlib import Path
from copy import deepcopy
import json,sys,math,subprocess
from extension_design import build,parts
from timer_audit import read,write,need,SK

class Card:
    def __init__(self,k,title,legend,w=1560,h=850):
        self.k=k
        self.d=dict(name='WB-'+k+' '+title,board=dict(width=w,height=h,layers=2),
                    sheet=dict(schematic='Schematic1',name='P1'),sheetNames=['P1'],frame=dict(titleBlock=True),
                    powers={'GND':'down'},parts=[],blocks=[],sch=dict(place={},wires=[],flags=[],autoFrames=False,frames={}),
                    pcb=dict(mode='placed-only',place={}))
        self.s=self.d['sch']
        self.c=dict(tracks=[],vias=[],pos={},silk=[],notes=[],test=[])
        self.label(70,h-127,legend,46)
        self.label(70,54,'WISHBOARD    /    '+k+'   +   REV 3',30)
        self.label(w-360,54,'LAB    |    2L',30)
    def label(self,x,y,t,size=30):self.c['silk'].append([x,y,size,t])
    def add(self,ref,val,nets,sp,bp,xy,source=None):
        if source:p=deepcopy(parts[source])
        elif ref.startswith('TP'):p=dict(symbol='TEST_POINT',footprint='TP0.5')
        else:p=dict(symbol={'R':'RES','C':'CAP','D':'LED'}[ref[0]],footprint={'R':'R0603','C':'C0603','D':'LED0603'}[ref[0]])
        p.update(id=ref,value=val,pins={str(i+1):n for i,n in enumerate(nets)})
        self.d['parts'].append(p);self.s['place'][ref]=sp;self.d['pcb']['place'][ref]=bp;self.c['pos'][ref]=xy
    def wire(self,n,*pts,label=False):
        self.s['wires'].append(dict(net=n,points=pts,label=label))
    def flag(self,n,*pts):
        self.wire(n,*pts)
        self.s['flags'].append(dict(net=n,at=pts[-1],kind='down' if n=='GND' else 'up'))
    def line(self,n,*pts,w=12,l=1):
        for (x,y),(a,b) in zip(pts,pts[1:]):
            need((x,y)!=(a,b) and (x==a or y==b or abs(x-a)==abs(y-b)),str((n,x,y,a,b)))
        self.c['tracks'].append(dict(net=n,width=w,points=pts,layer=l))
    def via(self,x,y,n='GND'):
        self.c['vias'].append(dict(net=n,at=[x,y],drill=12,diameter=26))
    def block(self,title,desc,refs,box):
        self.d['blocks'].append(dict(title=title,desc=desc,parts=refs.split()))
        self.s['frames'][str(len(self.d['blocks']))]=box
    def save(self,root):
        root.mkdir(exist_ok=True,parents=True)
        write(root/'plan.json',self.c)
        build(root,self.d)

FILTERS={
'F':('双级脉宽平滑','PWM    /    SMOOTHER','1k','100nF','10k','10nF','双级低通','20 kHz PWM，负载不低于 1 MΩ','3.3 V 输入，50% 占空比时空载均值约 1.65 V'),
'G':('交流耦合与隔直','AC    /    COUPLER','100nF','100k','1k','100k','隔直与偏置回路','信号源需低内阻，禁止接直流供电负载','1 kHz、1 Vpp 正弦叠加 1 V 偏置，输出直流均值趋近 0 V'),
'H':('语音频带无源滤波','VOICE    /    BAND PASS','100nF','10k','22k','2.2nF','高通后接低通','无源网络存在级间负载，需用高阻探头','比较 20 Hz、1 kHz、20 kHz，1 kHz 幅值应最高'),
'I':('低压 ADC 分压前端','ADC    /    SCALE','10k','15k','1k','100nF','电阻分压与抗混叠','仅限 0 至 5 V 输入，接高阻 ADC','输入 5 V，空载稳态输出约 3 V，不提供钳位保护'),
'J':('双级高通实验','HIGH PASS    /    2P','1uF','1k','100nF','10k','两级交流耦合','信号电平不超过 3.3 Vpp，输出有负半周','对照 10 Hz 与 2 kHz 幅值并观察阶跃衰减'),
}
def unit(x):return 'C' if x.endswith('F') else 'R'
def filter_card(k):
    title,legend,a,b,c,e,name,note,test=FILTERS[k]
    u=Card(k,title,legend)
    u.c['notes']=[note,'输入和输出共地。仅用于低压信号实验，禁止接市电。']
    u.c['test']=[test]
    u.add('J1','XH2.54-2P',['IN','GND'],[240,535,180],[170,411,270],[145,610],'J2')
    u.add('J2','XH2.54-2P',['OUT','GND'],[1460,525,0],[1390,411,270],[1360,610],'J2')
    u.label(78,183,'IN   /   GND');u.label(1200,183,'OUT   /   GND')
    u.label(351,631,'01   INPUT',28);u.label(902,631,'02   OUTPUT',28)
    refs=[];counts={'R':0,'C':0}
    for i,(val,n1,n2,sx,bx,axis) in enumerate([(a,'IN','MID',460,390,0),(b,'MID','GND',650,565,270),(c,'MID','OUT',950,890,0),(e,'OUT','GND',1150,1090,270)]):
        key=unit(val);counts[key]+=1;ref=key+str(counts[key]);refs.append(ref)
        u.add(ref,val,[n1,n2],[sx,430 if axis else 530,axis],[bx,325 if axis else 460,axis],[bx+46,304] if axis else [bx-28,512])
    u.add('TP1','MID',['MID'],[745,630,0],[720,550,0],[667,615])
    u.add('TP2','OUT',['OUT'],[1270,630,0],[1220,550,0],[1170,615])
    u.wire('IN',(260,530),(440,530),label=True)
    u.flag('GND',(260,540),(290,540),(290,640),(170,640),(170,590))
    u.wire('MID',(480,530),(650,530),(745,530),(930,530),label=True)
    u.wire('MID',(745,630),(745,530));u.wire('MID',(650,530),(650,450))
    u.flag('GND',(650,410),(650,335))
    u.wire('OUT',(970,530),(1150,530),(1270,530),(1440,530),label=True)
    u.wire('OUT',(1270,630),(1270,530));u.wire('OUT',(1150,530),(1150,450))
    u.flag('GND',(1150,410),(1150,335));u.flag('GND',(1440,520),(1380,520),(1380,395))
    u.block('01  '+name,'输入   /   TP1 中间节点','J1 '+refs[0]+' '+refs[1]+' TP1',[85,255,830,820])
    u.block('02  输出测量','TP2   /   '+note,refs[2]+' '+refs[3]+' TP2 J2',[855,255,1610,820])
    u.line('IN',(170,460),(360,460))
    u.line('MID',(420,460),(565,460),(720,460),(860,460))
    u.line('MID',(565,460),(565,355));u.line('MID',(720,460),(720,550))
    u.line('OUT',(920,460),(1090,460),(1220,460),(1390,460))
    u.line('OUT',(1090,460),(1090,355));u.line('OUT',(1220,460),(1220,550))
    u.line('GND',(170,362),(237,295),(565,295),(1090,295),(1323,295),(1390,362),w=20)
    for x in (490,760,990):
        u.via(x,295)
    for y in (115,784):
        for x in (65,480,810,1120,1495):u.via(x,y)
    return u

if __name__=='__main__':
    for k in sys.argv[2:]:
        try:filter_card(k).save(Path(sys.argv[1]).resolve()/k)
        except Exception as exc:print(k,str(exc)[-900:],flush=True)
