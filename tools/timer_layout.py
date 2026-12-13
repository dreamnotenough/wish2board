"""为单节锂电池版本生成四个功能区。端点以嘉立创库符号为准。"""
from pathlib import Path
import json,sys

def layout(d):
    parts={p['id']:p for p in d['parts']}
    parts['U3'].update(ic='TLC555CDR',value='TLC555CDR')
    data=parts['J1'].get('pins',{}).get('A6')=='DP'
    parts['J1'].clear()
    parts['J1'].update(id='J1',ic='TYPE-C-31-M-12',value='TYPE-C-31-M-12',pins={
        'A1B12':'GND','B1A12':'GND','A4B9':'VBUS','B4A9':'VBUS','A5':'CC1','B5':'CC2',
        'A6':'DP' if data else 'NC','B6':'DP' if data else 'NC',
        'A7':'DM' if data else 'NC','B7':'DM' if data else 'NC','A8':'NC','B8':'NC',
        **{str(i):'GND' for i in range(1,5)}})
    for k,v in [('C3','100nF'),('C7','10uF')]:
        if k not in parts:
            parts[k]=dict(id=k,symbol='CAP',footprint='C0603',value=v,pins={'1':'VBAT','2':'GND'})
            d['parts'].append(parts[k])
    tp='TP1' in parts
    pl={}
    wires=[]
    flags=[]
    def put(ref,x,y,r=0): pl[ref]=[x,y,r]
    def wire(net,*pts,label=False):
        wires.append(dict(net=net,points=pts,label=label))
    def power(net,*pts):
        wire(net,*pts)
        flags.append(dict(net=net,at=pts[-1],kind='down' if net=='GND' else 'up'))
    def tag(net,*pts): wire(net,*pts,label=True)
    def cap(ref,net,x,y):
        put(ref,x,y,270)
        power(net,(x,y+20),(x,y+55))
        power('GND',(x,y-20),(x,y-55))
    put('J1',310,775)
    power('GND',(275,830),(250,830),(250,885),(150,885),(150,855))
    power('GND',(275,720),(165,720),(165,680))
    power('VBUS',(275,820),(205,820),(205,855))
    power('VBUS',(275,730),(235,730),(235,655),(270,655))
    for ref,y,n in [('R1',800,'CC1'),('R2',740,'CC2')]:
        put(ref,180,y,180)
        wire(n,(275,y),(200,y))
        wire('GND',(160,y),(105,y))
    wire('GND',(105,800),(105,740))
    power('GND',(105,740),(105,685))
    if data:
        for y,net in [(790,'DM'),(780,'DP'),(770,'DM'),(760,'DP')]:
            tag(net,(275,y),(220,y))
    for y in (720,730,740,750):
        wire('GND',(345,y),(420,y))
        if y>720: wire('GND',(420,y),(420,y-10))
    power('GND',(420,720),(420,675))
    cap('C1','VBUS',565,770)
    cap('C2','VBAT',715,770)
    put('U2',1190,765)
    power('GND',(1140,775),(1080,775),(1080,850),(1030,850),(1030,825))
    put('R3',990,765,180)
    wire('PROG',(1140,765),(1010,765))
    power('GND',(970,765),(925,765),(925,720))
    power('GND',(1140,755),(1080,755),(1080,710))
    power('VBUS',(1140,745),(1120,745),(1120,675),(1170,675))
    power('GND',(1240,785),(1280,785),(1280,850),(1240,850),(1240,825))
    power('VBUS',(1240,775),(1330,775),(1330,855))
    put('J2',1490,740)
    wire('VBAT',(1240,745),(1410,745))
    wire('VBAT',(1410,745),(1470,745))
    power('VBAT',(1410,745),(1410,855))
    power('GND',(1470,735),(1440,735),(1440,690))
    cap('C3','VBAT',700,355)
    cap('C7','VBAT',770,355)
    put('U3',390,365)
    power('GND',(340,380),(300,380),(300,455),(245,455),(245,425))
    tag('THRS',(340,370),(205,370))
    tag('OUT',(340,360),(270,360),(270,325),(200,325))
    power('VBAT',(340,350),(320,350),(320,275),(370,275))
    power('VBAT',(440,380),(490,380),(490,470))
    put('R5',620,455,270);put('R6',620,395,270);put('C5',620,295,270)
    power('VBAT',(620,475),(620,510))
    wire('DISCH',(620,435),(620,425));wire('DISCH',(620,425),(620,415))
    wire('DISCH',(440,370),(540,370),(540,425),(620,425))
    wire('THRS',(620,375),(620,360));wire('THRS',(620,360),(620,315))
    tag('THRS',(440,360),(620,360))
    power('GND',(620,275),(620,235))
    put('C4',490,285,270)
    wire('CTRL',(440,350),(490,350),(490,305))
    power('GND',(490,265),(490,230))
    put('R7',1080,345);put('C6',1190,285,270);put('Q1',1330,345)
    tag('OUT',(1060,345),(980,345))
    if tp:
        put('TP1',980,425);wire('OUT',(980,425),(980,345))
    wire('RC',(1100,345),(1190,345));wire('RC',(1190,345),(1305,345))
    wire('RC',(1190,345),(1190,305))
    power('GND',(1190,265),(1190,230));power('GND',(1330,325),(1330,230))
    put('R8',1480,455,270);put('D3',1480,385,270)
    power('VBAT',(1480,475),(1480,510))
    wire('LED_A',(1480,435),(1480,405))
    wire('LED_K',(1480,365),(1330,365))
    period=f"{4.8/float(parts['C5']['value'].removesuffix('uF')):.2f}"
    blocks=[('01  USB-C 取电与滤波','5 V 输入   /   CC1、CC2 独立下拉','J1 R1 R2 C1 C2'),
            ('02  锂电池充电','仅接带保护的单节电池   /   核对充电电流与极性','U2 R3 J2'),
            ('03  低压定时器','理论频率 '+period+' Hz   /   高电平占空比约 67%','U3 R5 R6 C5 C4 C3 C7'),
            ('04  呼吸灯驱动','低通滤波   /   N 沟道 MOS 管低端开关','R7 C6 Q1 R8 D3'+(' TP1' if tp else ''))]
    d['blocks']=[dict(title=a,desc=b,parts=c.split()) for a,b,c in blocks]
    d['sch']=dict(place=pl,wires=wires,flags=flags,autoFrames=False,frames={'1':[75,610,830,985],'2':[850,610,1615,985],'3':[75,205,830,590],'4':[850,205,1615,590]})
    d['board'].update(width=1750,height=1100)
    pcb={'J1':[260,940,180],'R1':[340,645,0],'R2':[170,645,180],
         'C1':[450,600,180],'U2':[610,560,180],'R3':[570,835,0],
         'C2':[563,315,0],'J2':[840,910,0],'U3':[1160,565,0],
         'C3':[1080,795,180],'C7':[1080,895,180],
         'R5':[1200,815,0],'R6':[1200,920,180],'C5':[1330,700,0],
         'C4':[1330,580,0],'R7':[1230,325,0],'C6':[1410,330,0],
         'Q1':[1510,570,180],'R8':[1590,915,0],'D3':[1590,770,180]}
    if tp: pcb['TP1']=[1110,320,0]
    d['pcb']=dict(place=pcb,mode='placed-only')
    if d['board']['layers']>2:
        d['power_planes']=[dict(layer=k,net='GND' if k%2 else 'VBAT') for k in range(15,13+d['board']['layers'])]
    assert set(pl)==set(parts)
    return d

if __name__=='__main__':
    for b in sys.argv[2:]:
        src=Path('cases')/b/'design.json'
        dst=Path(sys.argv[1])/b
        dst.mkdir(exist_ok=True,parents=True)
        (dst/'design.json').write_text(json.dumps(layout(json.loads(src.read_text(encoding='utf8'))),ensure_ascii=False,indent=1),encoding='utf8')


