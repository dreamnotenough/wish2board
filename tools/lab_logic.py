"""分立器件逻辑实验。不同电源之间不作隔离。"""
from pathlib import Path
import sys,traceback
from lab_cards import Card
from lab_finish import finish

DEF={
'AA':('双输入或非门','NOR','两只 MOS 并联下拉。','仅当两个输入都为 0 V 时，输出接近 5 V。'),
'AB':('双输入与非门','NAND','串联下拉。中点允许浮动，不作独立输出。','仅当两个输入都为 5 V 时，输出接近 0 V。'),
'AC':('微电流输入指示灯','LIGHT','LED 支路由独立 5 V 供电，OUT 仅供观察漏极，关断时电位不确定。','输入 5 V 时红灯点亮，电流约 3 mA。输入接地时熄灭。'),
'AD':('慢沿延时反相','DELAY','输入有约 91 ms 的时间常数。实际翻转时间取决于门限，不用于精确定时。','用 1 Hz、0 至 5 V 方波，在示波器上对比输入与漏极翻转时刻。'),
'AE':('五伏逻辑转三伏三反相','SHIFT','供电端接 3.3 V，输入按 5 V 逻辑驱动，输出极性反转。','输入 0 V 时输出接近 3.3 V，输入 5 V 时输出接近 0 V。')}
def make(k):
 title,tag,note,test=DEF[k]
 num=2 if k in ('AA','AB') else 1
 supply='V33' if k=='AE' else 'V5'
 v='3V3' if k=='AE' else '5V'
 h=740+500*num
 q=Card(k,title,'MOS    /    '+tag,1610,h)
 q.c['notes']=[note,'端子 1 为信号或正电源，端子 2 为公共地。输入为 0 或 5 V，输出接高阻仪表。禁止接外部负载。']
 q.c['test']=[test]
 for i in range(num+1):
  y=h-350-500*i;s=485+365*(num-i)
  a='J'+str(i+1);n=supply if i==0 else 'IN'+str(i)
  q.add(a,'XH2.54-2P',[n,'GND'],[255,s+5,180],[175,y-49,270],[132,y+132],'J2')
  q.flag('GND',(275,s+10),(300,s+10),(300,s+72),(180,s+72),(180,s+36))
  q.label(105,y-280,(n if i else v)+'  /  G',30)
  q.via(330,y-158)
  if i:q.line('GND',(175,y-98),(85,y-8),(85,y+312),(175,y+402),l=2,w=18)
  if not i:
   q.add('C1','100nF',[n,'GND'],[550,s-78,270],[550,y-127,270],[605,y-145])
   q.wire(n,(275,s),(550,s),(800,s),label=True)
   q.wire(n,(550,s),(550,s-58));q.flag('GND',(550,s-98),(550,s-139))
   q.line(n,(175,y),(550,y),(820,y),w=18);q.line(n,(550,y),(550,y-99))
   q.line('GND',(175,y-98),(235,y-158),(550,y-158),w=18)
   q.add('R1','1k' if k=='AC' else '10k',[n,'AN' if k=='AC' else 'OUT'],[820,s,0],[850,y,0],[814,y+62])
   ids='J1 C1 R1'
   if k=='AC':
    q.add('D1','LED-R',['AN','OUT'],[1030,s,0],[1050,y,180],[1015,y+65])
    q.d['parts'][-1]['polarity']={'1':'+','2':'-'}
    q.wire('AN',(840,s),(1010,s));q.line('AN',(880,y),(1019,y))
    q.label(1100,y+53,'K',27);ids+=' D1'
   q.wire('OUT',(1050 if k=='AC' else 840,s),(1210,s),label=True)
   q.line('OUT',(1081 if k=='AC' else 880,y),(1210,y),(1210,y-500))
   q.block('01  '+v+'   /   '+('指示灯限流' if k=='AC' else '漏极上拉'),'输入去耦   /   '+title,ids,[84,s-182,1610,s+164])
   continue
  mid='GATE'+str(i);dr='MID' if i==2 and k=='AB' else 'OUT'
  src='MID' if i==1 and k=='AB' else 'GND'
  r='R'+str(i*2);b='R'+str(i*2+1);t='Q'+str(i)
  q.add(r,'100k' if k=='AD' else '1k',[n,mid],[450,s,0],[420,y,0],[390,y+61])
  q.add(b,'1M' if k=='AD' else '100k',[mid,'GND'],[630,s-78,270],[585,y-127,270],[630,y-144])
  q.add(t,'2N7002',[mid,src,dr],[935,s-20,0],[905,y-37,180],[861,y+81],'Q1')
  q.wire(n,(275,s),(430,s),label=True)
  q.wire(mid,(470,s),(630,s),(785,s),(785,s-20),(910,s-20))
  q.wire(mid,(630,s),(630,s-58));q.flag('GND',(630,s-98),(630,s-144))
  q.line(n,(175,y),(390,y));q.line(mid,(450,y),(585,y),(745,y),(866,y))
  q.line(mid,(585,y),(585,y-97))
  ids=[a,r,b,t]
  if k=='AD':
   q.add('C2','1uF',[mid,'GND'],[785,s-85,270],[745,y-127,270],[720,y-220])
   q.wire(mid,(785,s-20),(785,s-65));q.flag('GND',(785,s-105),(785,s-144))
   q.line(mid,(745,y),(745,y-99));ids.append('C2')
  if src=='GND':
   q.flag(src,(935,s-40),(935,s-130));q.line(src,(866,y-74),(866,y-158))
  else:
   q.wire(src,(935,s-40),(935,s-125),(1130,s-125),label=True)
   q.line(src,(866,y-74),(977,y-185),(1050,y-185),(1050,y-537),(944,y-537))
  g=[(175,y-98),(235,y-158),(585,y-158)]
  if i==1:
   q.add('J4','XH2.54-2P',[dr,'GND'],[1460,s-5,0],[1435,y-49,270],[1399,y+132],'J2');ids.append('J4')
   q.flag('GND',(1440,s-10),(1390,s-10),(1390,s-120))
   q.label(1325,y-280,'OUT  /  G',29)
   q.line(dr,(944,y-37),(1080,y-37),(1117,y),(1210,y),(1435,y))
   g.extend([(1375,y-158),(1435,y-98)])
  elif dr=='OUT':q.line(dr,(944,y-37),(1080,y-37),(1117,y),(1210,y),(1210,y+500))
  else:g.append((866,y-158))
  if i==2 and dr=='OUT':g.append((866,y-158))
  if num==2 and i==1:
   q.line('GND',*g[:3],w=18)
   q.line('GND',(1375,y-158),(1435,y-98),w=18)
   q.line('GND',(1435,y-98),(1375,y-158),(330,y-158),w=18,l=2)
   if src=='GND':q.line('GND',(585,y-158),(866,y-158),w=18)
  else:q.line('GND',*g,w=18)
  q.wire(dr,(935,s),(1440 if i==1 else 1190,s),label=True)
  q.block('0'+str(i+1)+'  '+n+'   /   '+title,'栅极限流与下拉   /   共地输入',' '.join(ids),[84,s-182,1610,s+164])
 for x in (70,520,1020,1540):
  for y in (49,h-50):q.via(x,y)
 return q
if __name__=='__main__':
 for k in sys.argv[2:]:
  try:
   p=Path(sys.argv[1]).resolve()/k
   make(k).save(p)
  except Exception:traceback.print_exc()
