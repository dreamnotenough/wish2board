"""多通道测试卡。接口第一脚为信号，第二脚为公共地。"""
from pathlib import Path
import sys
from lab_cards import Card,unit
from extension_design import parts

DEFS={
'T':('热敏电阻与参考电压比较','NTC    /    BRIDGE',['VREF','VREF'],'bridge','J1 接 3.3 V，J2 为同网电源监测端，禁止重复供电。J3 接外部 10 kΩ NTC 至地，J4 为固定参考。使用高阻差分表读取 J3 与 J4 的电压差。','用 10 kΩ 代替 NTC 时两路均约 1.65 V。换成 5 kΩ 时 J3 约 1.10 V，J4 仍约 1.65 V。'),
'O':('双路音频无源混合','AUDIO    /    SUM',['LEFT','RIGHT'],'mix','混合两路低电平音频，两端均隔直。只接高阻输入，不直接驱动扬声器。','单路输入 1 kHz 正弦、另一路接低阻静音源，输出约为输入的 0.48 倍。'),
'S':('四位加权电阻数模转换','4 BIT    /    DAC',['D3','D2','D1','D0'],'dac','各输入必须固定在 0 或 3.3 V，四个输入共地。用 0.1% 电阻，输出接高阻表。','仅 D3 为高电平时理想开路输出 1.76 V。全高时接近 3.3 V。'),
'U':('三色逻辑电平指示','LOGIC    /    RGB',['RED','GREEN','BLUE'],'led','使用三个独立 0603 LED。建议输入 5 V，先核对被测端驱动电流和 LED 正向压降。','逐路施加 5 V，确认对应颜色点亮，其他通道熄灭。'),
'V':('双通道差分采样滤波','PAIR    /    FILTER',['POS','NEG'],'filter','两路独立且共地，使用 0.1% 匹配电阻和配对电容。仅用于低压差分前端评估。','两端同步输入，测量两路输出幅值和相位。标称极点约 1.59 kHz。'),
'W':('双路串口交叉适配','UART    /    CROSS',['TXA','TXB'],'uart','同电平 3.3 V TTL 接口，两个发送端分别送至对端接收端。板上没有 RS232 电平转换。','发送 9600 波特率的 0x55，逐路测量端口波形。'),
'X':('电阻编码按键采样','KEYS    /    ADC',['K1','K2','K3'],'keys','各输入连接常开触点至地，公共端接启用外部 10 kΩ 上拉的 3.3 V ADC。只支持单键。','依次按下 K1、K2、K3，理想稳态电压约 0.30、1.06、2.20 V。'),
'Y':('双通道开漏接口','DUAL    /    OPEN DRAIN',['IN1','IN2'],'mos','外部 5 V 逻辑驱动栅极。漏极由接收设备以 10 kΩ 上拉至 3.3 V。禁止接感性负载。','输入为低或高时，输出分别应接近 3.3 V 或 0 V。'),
'Z':('电流环采样转电压','LOOP    /    SENSE',['LOOP1','LOOP2'],'loop','仅用于共地低端 4 至 20 mA 信号源，两路不隔离。禁止把电压源直接接到采样输入。','分别输入 4 mA、12 mA 和 20 mA，测量约 0.4、1.2 和 2 V。'),
}
def make(k):
    title,tag,keys,mode,note,test=DEFS[k]
    count=len(keys);w=1610;h=240+count*500
    card=Card(k,title,tag,w,h);q=card
    q.c['notes']=[note,'端子 1 为信号，端子 2 为公共地。每个通道均为非隔离电路。']
    q.c['test']=[test]
    ix={'R':0,'C':0,'D':0,'TP':0}
    bus=mode in ('dac','mix','keys')
    def new(t):
        ix[t]+=1;return t+str(ix[t])
    for j,key in enumerate(keys):
        y=h-350-j*500;sy=485+(count-j-1)*365
        idx=j+1
        out='SUM' if bus else {'uart':'RXB' if j==0 else 'RXA','led':'LED'+str(idx)}.get(mode,'OUT'+str(idx))
        mid='N'+str(idx)
        tab=[]
        def add(ref,val,nets,sx,dy,px,py,ang=0,src=None,offset=None):
            tab.append(ref)
            q.add(ref,val,nets,[sx,sy+dy,ang],[px,y+py,ang],offset or [px-32,y+py+55],src)
        def ser(v,net1,net2,sx,x):
            add(new(unit(v)),v,[net1,net2],sx,0,x,0)
        def shunt(v,net,sx,x):
            add(new(unit(v)),v,[net,'GND'],sx,-78,x,-127,270,offset=[x+48,y-146])
            q.wire(net,(sx,sy),(sx,sy-58));q.flag('GND',(sx,sy-98),(sx,sy-144))
            q.line(net,(x,y),(x,y-97))
        def tap(net,sx,x):
            add(new('TP'),'TP',[net],sx,76,x,73,0,offset=[x+43,y+62])
            q.wire(net,(sx,sy+76),(sx,sy));q.line(net,(x,y),(x,y+73))
        jl='J'+str(idx)
        q.add(jl,'XH2.54-2P',[key,'GND'],[255,sy+5,180],[175,y-49,270],[132,y+132],'J2');tab.append(jl)
        q.flag('GND',(275,sy+10),(300,sy+10),(300,sy+72),(180,sy+72),(180,sy+36))
        q.label(105,y-280,key+'   /  G',29)
        if not bus or j==0:
            jr='J'+str(count+idx)
            q.add(jr,'XH2.54-2P',[out,'GND'],[1460,sy-5,0],[1435,y-49,270],[1399,y+132],'J2');tab.append(jr)
            q.flag('GND',(1440,sy-10),(1390,sy-10),(1390,sy-120))
            q.label(1325,y-280,out+'  /  G',29)
            if bus:tap(out,1150,1160)
        q.label(395,y+120,'0'+str(idx)+'   '+key,29)
        g=[(175,y-98),(235,y-158)]
        if mode=='mix':
            ser('1uF',key,mid,495,455);ser('10k',mid,out,950,950)
            q.wire(key,(275,sy),(475,sy),label=True);q.wire(mid,(515,sy),(685,sy),(930,sy))
            shunt('100k',mid,685,665);g.append((665,y-158))
            q.line(key,(175,y),(425,y));q.line(mid,(485,y),(665,y),(920,y))
            start=(970,sy);pstart=(980,y)
            if j==0:
                shunt('100k',out,1085,1070);g.append((1070,y-158))
        elif mode in ('dac','keys'):
            values=['10k','20k','40k','80k'] if mode=='dac' else ['1k','4.7k','20k']
            ser(values[j],key,out,790,785);tap(key,540,510)
            q.wire(key,(275,sy),(540,sy),(770,sy),label=True)
            q.line(key,(175,y),(510,y),(755,y))
            start=(810,sy);pstart=(815,y)
            if mode=='keys' and j==0:shunt('100nF',out,1020,1035);g.append((1035,y-158))
        elif mode in ('uart','filter','loop','bridge'):
            val={'bridge':'10k','uart':'220R','loop':'1k','filter':'1k'}[mode]
            ser(val,key,out,715,700);tap(out,1120,1130)
            q.wire(key,(275,sy),(525,sy),(695,sy),label=True)
            q.wire(out,(735,sy),(920,sy),(1120,sy),(1440,sy),label=True)
            q.line(key,(175,y),(495,y),(670,y));q.line(out,(730,y),(915,y),(1130,y),(1435,y))
            if mode=='loop':
                shunt('100R',key,525,495);g.append((495,y-158))
            else:tap(key,525,495)
            if mode=='bridge':
                if j:
                    shunt('10k',out,920,915);g.append((915,y-158))
                    q.line(key,(495,y),(495,y+500),l=2)
                q.via(495,y,key)
                q.label(730,y-251,'NTC' if not j else 'REF',28)
            elif mode!='uart':
                shunt('100nF',out,920,915);g.append((915,y-158))
        elif mode=='led':
            ser('1k',key,out,510,520)
            q.wire(key,(275,sy),(490,sy),label=True)
            q.wire(out,(530,sy),(800,sy),(1100,sy),(1440,sy),label=True)
            q.line(key,(175,y),(490,y));q.line(out,(550,y),(800,y),(1100,y),(1435,y))
            tap(out,1100,1100)
            add(new('D'),['LED-R','LED-G','LED-B'][j],[out,'GND'],800,-78,800,-127,270,offset=[865,y-146])
            q.d['pcb']['place'][tab[-1]][2]=90
            q.d['parts'][-1]['polarity']={'1':'+','2':'-'}
            q.wire(out,(800,sy),(800,sy-58));q.flag('GND',(800,sy-98),(800,sy-144))
            q.line(out,(800,y),(800,y-96));g.append((800,y-158))
            q.label(763,y-251,'K',28)
        elif mode=='mos':
            ser('1k',key,mid,450,420);shunt('100k',mid,655,645)
            g.append((645,y-158))
            add('Q'+str(idx),'2N7002',[mid,'GND',out],935,-20,905,-37,0,'Q1',[861,y+81])
            q.d['pcb']['place'][tab[-1]][2]=180
            q.wire(key,(275,sy),(430,sy),label=True)
            q.wire(mid,(470,sy),(655,sy),(785,sy),(785,sy-20),(910,sy-20))
            q.flag('GND',(935,sy-40),(935,sy-130))
            q.wire(out,(935,sy),(1150,sy),(1440,sy),label=True)
            q.line(key,(175,y),(390,y));q.line(mid,(450,y),(645,y),(866,y))
            q.line('GND',(866,y-74),(866,y-158));g.append((866,y-158))
            q.line(out,(944,y-37),(1080,y-37),(1117,y),(1160,y),(1435,y));tap(out,1150,1160)
        if bus:
            q.wire(out,start,(1150,sy),(1440,sy) if j==0 else (1230,sy),label=True)
            q.line(out,pstart,(1160,y),(1270,y))
            if j==0:q.line(out,(1270,y),(1435,y))
            if j:q.line(out,(1270,y),(1270,y+500),l=2)
            q.via(1270,y,out)
        if not bus or j==0:g.extend([(1375,y-158),(1435,y-98)])
        elif len(g)==2:g.append((395,y-158))
        q.line('GND',*g,w=18)
        if j:q.line('GND',(175,y-98),(85,y-8),(85,y+312),(175,y+402),l=2,w=18)
        q.via(330,y-158)
        q.block('0'+str(idx)+'  '+key+'   /   '+title,'信号端口 1   ·   公共地 2   /   '+('高阻输出' if bus else '独立通道'),' '.join(tab),[84,sy-182,1610,sy+164])
    for x in (70,520,1020,1540):
        for y in (49,h-50):q.via(x,y)
    return q

if __name__=='__main__':
    for k in sys.argv[2:]:
        try:make(k).save(Path(sys.argv[1]).resolve()/k)
        except Exception as exc:print(k,str(exc)[-800:],flush=True)
