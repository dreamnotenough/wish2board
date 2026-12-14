"""九个工程共用的功能块、物料、引脚和冻结布局。PCB 坐标使用 mil。"""
from pathlib import Path
from copy import deepcopy
from collections import Counter
import os,json,sys,subprocess
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
SK=Path(os.getenv('EASYEDA_SKILL','D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts'))
def read(p):return json.loads(p.read_text('utf-8-sig'))
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=1)+'\n','utf8')
def mm(v):return round(v/.0254,4)
def pad(i,x,y,w,h):return [str(i),mm(x),mm(y),mm(w),mm(h)]
def dual(n,pitch,span,w,h):
 return [pad(i+1,(-1 if i<n//2 else 1)*span/2,((n//2-1)/2-min(i,n-1-i))*pitch,w,h) for i in range(n)]
PKG={'SO8':dual(8,1.27,5.4,1.55,.6),'PW16':dual(16,.65,5.8,1.5,.45),'DGS10':dual(10,.5,4.4,1.45,.3),'DBV6':dual(6,.95,2.6,1.1,.6),'SOT25':[pad(j+1,x,y,.8,.55) for j,(x,y) in enumerate([(-1.2,.95),(-1.2,0),(-1.2,-.95),(1.2,-.95),(1.2,.95)])],'ASFL1':[pad(j+1,x,y,1.7,1.5) for j,(x,y) in enumerate([(-1.27,-1.1),(1.27,-1.1),(1.27,1.1),(-1.27,1.1)])],'R1206':[pad(1,-1.5,0,1.4,1.8),pad(2,1.5,0,1.4,1.8)]}
for n in range(2,7):PKG[f'PH{n}']=[pad(i+1,2*i-(n-1),-.5,1,5.5) for i in range(n)]
PROFILES={
 'B21':('双点温差与四路状态面板',['TEMP','IO']),
 'B22':('四路采集与可编程参考输出',['ADC','DAC']),
 'B23':('双串口温度遥测终端',['TEMP','RS']),
 'B41':('低压功耗与温漂记录仪',['INA','ADC','TEMP']),
 'B42':('CAN 采样与远程数字接口',['ADC','IO','CAN']),
 'B43':('双路串行与 CAN 协议网关',['RS','TEMP','CAN']),
 'B61':('八路测量与双路电压激励',['ADC','ADC2','DAC','DAC2']),
 'B62':('CAN 远端功率与温度监测',['INA','ADC','CAN','TEMP']),
 'B63':('串口控制混合信号实验台',['ADC','DAC','RS','IO'])}
V='V33';G='GND';NC='NC'
CAT={'AP2112K-3.3TRG1':('SOT25','C51118','VIN GND EN NC OUT'),'TMP75AIDR':('SO8','C30389','SDA SCL ALERT GND A2 A1 A0 VS'),'SN65HVD230DR':('SO8','C12084','D GND VCC R VREF CANL CANH RS'),'DAC7571IDBVR':('DBV6','C118112','VOUT GND VDD SDA SCL A0'),'ADS1115IDGSR':('DGS10','C37593','ADDR RDY GND A0 A1 A2 A3 VDD SDA SCL'),'TCA9534PWR':('PW16','C783615','A0 A1 A2 P0 P1 P2 P3 GND P4 P5 P6 P7 INT SCL SDA VCC'),'MAX3232IPWR':('PW16','C113205','C1P VP C1N C2P C2N VN TX2 RX2 RO2 DI2 DI1 RO1 RX1 TX1 GND VCC'),'INA219AIDR':('SO8','C138706','A1 A0 SDA SCL VS GND INM INP'),'ASFL1-8.000MHZ-EK-T':('ASFL1','','OE GND CLK VDD')}
for n,code in [(2,'C160352'),(3,'C160353'),(4,'C160354'),(6,'C471518')]:
 CAT[f'B{n}B-PH-SM4-TB(LF)(SN)']=(f'PH{n}',code,' '.join(str(i+1) for i in range(n)))
class Board:
 def __init__(self,k):
  self.k=k;title,self.mods=PROFILES[k];self.w=2500 if len(self.mods)==2 else 3300
  self.d=dict(name=k+' '+title,board=dict(width=self.w,height=2350,layers=int(k[1])),sheet='P1',sheetNames=['P1'],frame=dict(titleBlock=True),powers={G:'down',V:'up','VBUS':'up'},parts=[],blocks=[],sch=dict(place={},frames={},wires=[],autoFrames=False,flags=[]),pcb=dict(place={},mode='placed-only'))
  self.sch=self.d['sch'];self.bom={};self.count=Counter();self.details={};self.syms={}
  self.core()
  for j,mod in enumerate(self.mods):
   width=self.w//min(3,len(self.mods));x=width*j+width//2 if j<3 else 2720;y=0 if j<3 else 1210
   self.module(j,mod,x,y)
  self.wire()
 def block(self,i,title,desc):
  # 上排电源、主控和调试，中排时钟与扩展，下排预留标题栏。
  x,y=[(70,758),(665,758),(1260,758),(70,406),(665,406),(1260,406),(70,54),(665,54)][i]
  if i==7:x=615
  self.org=x,y
  self.d['blocks'].append(dict(title=f'{i+1:02}  '+title,desc=desc,parts=[]))
  self.sch['frames'][str(len(self.d['blocks']))]=[x,y,x+(530 if i>=6 else 580),y+335]
 def add(self,r,p,pos,xy,pinmap,tag='',code=''):
  self.count[r]+=1;ref=r+str(self.count[r]);p['id']=ref
  self.d['parts'].append(p);self.d['blocks'][-1]['parts'].append(ref)
  self.d['pcb']['place'][ref]=list(pos)+([0] if len(pos)==2 else [])
  self.sch['place'][ref]=[self.org[0]+xy[0],self.org[1]+xy[1],0]
  self.details[ref]=pinmap;self.bom[ref]=[p['value'],tag,code]
  return ref
 def custom(self,r,value,package,code,names,nets,pos,xy):
  assert len(nets)==len(names.split())==len(PKG[package]),(value,nets)
  pins={str(i+1):v for i,v in enumerate(nets)}
  key='WB_'+package+'_'+r+'_'+names.split()[0].replace('+','P')
  if r=='U':key='WB_'+value.split('-')[0].replace('.','_')
  symbol=dict(name=key,designator=r,pitch=200 if len(nets)>4 else 40,pins=[f'{j+1}:{s}' for j,s in enumerate(names.split())])
  self.syms[key]=symbol
  p=dict(pins=pins,symbol=symbol,footprint=dict(name='WB_'+package,designator=r,pads=PKG[package]),value=value)
  return self.add(r,p,pos,xy,key,package,code)
 def ic(self,value,nets,pos,xy,r='U'):
  pkg,code,names=CAT[value];return self.custom(r,value,pkg,code,names,nets,pos,xy)
 def conn(self,nets,pos,xy):
  return self.ic(f'B{len(nets)}B-PH-SM4-TB(LF)(SN)',nets,pos,xy,'J')
 def pair(self,r,value,a,b,pos,xy):
  sym,fp={'C':('CAP','C0603'),'R':('RES','R0603'),'D':('LED','LED0603')}[r]
  return self.add(r,dict(value=value,symbol=sym,footprint=fp,pins={'1':a,'2':b}),pos,xy,{'1':[-20,0],'2':[20,0]},fp)
 def cap(self,pos,xy,v='100nF',n=V,g=G):return self.pair('C',v,n,g,pos,xy)
 def res(self,v,a,b,pos,xy):return self.pair('R',v,a,b,pos,xy)
 def wire(self):
  coords=json.loads(subprocess.check_output(['node',HERE/'pins.js'],input=json.dumps(self.syms).encode()))
  for p in self.d['parts']:
   r=p['id'];x,y,_=self.sch['place'][r];pin=self.details[r]
   if isinstance(pin,str):pin=coords[pin]
   u,v=next(iter(pin.values()))
   x=round((x+u)/10)*10-u;y=round((y+v)/10)*10-v
   self.sch['place'][r]=[x,y,0]
   for j,n in p['pins'].items():
    if n==NC:continue
    u,v=pin[j];w=70 if r=='U1' else (50 if len(n)>4 else 40)
    self.sch['wires'].append(dict(net=n,points=[[x+u,y+v],[x+u+(-w if u<0 else w),y+v]],label=True))
 def core(self):
  self.block(0,'电源入口','USB-C 仅取电   /   5 V 输入   /   3.3 V 稳压')
  usb=next(p for p in read(REPO/'cases/A/design.json')['parts'] if p['id']=='J1')
  pts={'A1B12':[-35,55],'B1A12':[-35,-55],'A4B9':[-35,45],'B4A9':[-35,-45],'A5':[-35,25],'B5':[-35,-35],**{str(i):[35,-65+i*10] for i in range(1,5)}}
  self.add('J',usb,(305,2190,180),(125,173),pts,'USB-C','C165948')
  self.res('5.1k','CC1',G,(400,1890),(310,245));self.res('5.1k','CC2',G,(214,1890,180),(485,245))
  self.block(1,'主控与启动','STM32F103C8T6    /    8 MHz 外部时钟旁路')
  cpu=next(p for p in read(REPO/'cases/Q/design.json')['parts'] if p['id']=='U1')
  pins=cpu['pins'];pins.update({'5':'HSE','6':NC,'20':'BOOT1','42':'SCL','43':'SDA'})
  if 'CAN' in self.mods:pins.update({'32':'CAN_RX','33':'CAN_TX'})
  if 'RS' in self.mods:pins.update({'12':'TX2','13':'RX2','21':'TX3','22':'RX3'})
  self.add('U',cpu,(1240,1530),(185,149),{str(i):[-85,125-i*10] if i<=24 else [85,-115+(i-25)*10] for i in range(1,49)},'LQFP48','C8734')
  self.res('10k',V,'NRST',(1405,1155),(440,235));self.cap((1405,1245),(440,175),n='NRST')
  self.res('10k','BOOT0',G,(925,1455,180),(440,115));self.res('10k','BOOT1',G,(1550,1430),(440,55))
  self.org=(70,758);previous=self.d['blocks'];previous[0],previous[1]=previous[1],previous[0]
  self.ic('AP2112K-3.3TRG1',['VBUS',G,'VBUS',NC,V],(762,1965),(390,150))
  self.cap((610,1965,90),(305,50),'4.7uF','VBUS');self.cap((912,1965,270),(483,50),'4.7uF')
  previous[0],previous[1]=previous[1],previous[0]
  self.block(2,'下载与监视','SWD 与串口均为 3.3 V 电平   /   1 脚为参考电源')
  self.conn([V,'SWDIO','SWCLK',G],(1350,2120),(125,191))
  self.conn([V,'UART_TX','UART_RX',G],(1980,2120),(390,191))
  self.res('1k',V,'LED_A',(1790,1750),(140,65));self.pair('D','RED','LED_A','LED_K',(1950,1750),(390,65))
  self.block(3,'时钟与去耦','有源时钟接 PD0   /   PB6 与 PB7 共用 3.3 V 上拉')
  self.ic('ASFL1-8.000MHZ-EK-T',[V,G,'HSE',V],(957,1135),(100,198),'Y')
  self.cap((804,1190,90),(100,94),'10nF')
  self.res('33R','HSE','OSC',(1150,1080,180),(100,34))
  next(p for p in self.d['parts'] if p['id']=='Y1')['pins']['3']='OSC'
  for i,pos in enumerate([(1070,1780),(1520,1670),(1330,1800),(1290,1230,90),(1130,1250)]):
   self.cap(pos,(277+(i%2)*170,245-60*(i//2)),'1uF' if i==4 else '100nF')
  self.res('4.7k',V,'SCL',(770,1575),(277,55));self.res('4.7k',V,'SDA',(770,1480),(447,55))

 def module(self,j,tag,x,y):
  titles={'TEMP':'双点温度采集','ADC':'四路输入采样','ADC2':'第二组采样','DAC':'电压输出','DAC2':'第二路电压输出','IO':'状态显示与数字输入','CAN':'CAN 物理层','RS':'双通道 RS232','INA':'低压电流采样'}
  tips={'TEMP':'0x48 与 0x49，和 ADC 共板时改用 0x4C 与 0x4D','ADC':'0x48   /   A0 至 A3 各串 1 kΩ，输入 0 至 3.3 V','ADC2':'0x49   /   B0 至 B3 各串 1 kΩ，输入 0 至 3.3 V','DAC':'0x4C   /   高阻负载，串联 100 Ω','DAC2':'0x4D   /   高阻负载，串联 100 Ω','IO':'0x20   /   P0 至 P3 下拉点亮，P4 至 P7 见接口','CAN':'3.3 V 收发器   /   仅在总线末端安装 120 Ω','RS':'两路串行口   /   仅接 RS232 电平','INA':'0x40   /   0.1 Ω 取样   /   0 至 5 V，限 100 mA'}
  self.block(4+j,titles[tag],tips[tag])
  def q(dx,dy,a=0):return (x+dx,y+dy,a)
  def small(i):return (293+(i%2)*145,251-49*(i//2))
  if tag=='TEMP':
   for i in range(2):
    t=-235 if not i else 235
    self.ic('TMP75AIDR',['SDA','SCL',NC,G,V if 'ADC' in self.mods else G,G,V if i else G,V],q(t,525),(122,184) if not i else (375,184))
    self.cap(q(t+80,698),(125+i*255,54))
   self.conn([V,'SCL','SDA',G],q(0,190),(250,106))
  if tag.startswith('ADC'):
   a='A' if tag=='ADC' else 'B';nn=[a+str(i) for i in range(4)];raw=['IN'+n for n in nn]
   self.ic('ADS1115IDGSR',[G if a=='A' else V,NC,G,*nn,V,'SDA','SCL'],q(0,683),(120,196))
   self.cap(q(194,683,270),small(0))
   self.conn([G,*raw,G],q(0,190),(121,65))
   for i in range(4):
    tx=-342+228*i
    self.res('1k',raw[i],nn[i],q(tx,455,90),small(i*2+1))
    self.cap(q(tx+86,455,270),small(i*2+2),'10nF',nn[i])
  if tag.startswith('DAC'):
   a='D0' if tag=='DAC' else 'D1'
   self.ic('DAC7571IDBVR',[a,G,V,'SDA','SCL',G if a=='D0' else V],q(0,650),(115,182))
   self.cap(q(-160,605,90),small(0))
   self.res('100R',a,a+'OUT',q(-75,450),small(1))
   self.conn([a+'OUT',G],q(0,190),small(2))
   self.cap(q(86,450),small(3),'1nF',a+'OUT')
  if tag=='INA':
   self.ic('INA219AIDR',[G,G,'SDA','SCL',V,G,'SHM','SHP'],q(-125,660),(125,180))
   self.cap(q(85,610,90),small(0))
   self.custom('R','0.10R 1%','R1206','','1 2',['SHP','SHM'],q(216,710,270),small(1))
   self.conn(['SHP','SHM',G],q(230,190),(110,54))
  if tag=='CAN':
   self.ic('SN65HVD230DR',['CAN_TX',G,V,'CAN_RX',NC,'CAN_L','CAN_H',G],q(-50,660),(125,185))
   self.cap(q(-245,640,90),small(0))
   self.res('120R','CAN_H','CAN_L',q(110,430),small(1))
   self.conn(['CAN_H','CAN_L',G],q(100,190),(115,54))
  if tag=='RS':
   self.ic('MAX3232IPWR',['C1P','VPLUS','C1N','C2P','C2N','VMINUS','TXB','RXB','RX3','TX3','TX2','RX2','RXA','TXA',G,V],q(0,630),(110,172))
   for i,(a,b,xx,yy) in enumerate([('C1P','C1N',-242,716),('C2P','C2N',-242,547),('VPLUS',G,-350,716),('VMINUS',G,-350,547),(V,G,220,700)]):
    self.cap(q(xx,yy,270),small(i),'100nF',a,b)
   self.conn(['TXA','RXA',G,G,'TXB','RXB'],q(0,190),(345,62))
  if tag=='IO':
   def small(i):return (285+(i%2)*145,273-40*(i//2))
   self.ic('TCA9534PWR',[G,G,G,'O0','O1','O2','O3',G,'IN4','IN5','IN6','IN7',NC,'SCL','SDA',V],q(0,640),(110,192))
   self.cap(q(217,715,270),small(0))
   for i in range(4):
    self.res('1k',V,'L'+str(i),q(-245,742-97*i,180),small(1+i*2))
    self.pair('D','RED','L'+str(i),'O'+str(i),q(-405,742-97*i),small(2+i*2))
    self.res('47k',V,'IN'+str(i+4),q(363,745-94*i),small(9+i))
   self.conn([V,'IN4','IN5','IN6','IN7',G],q(0,190),(110,57))
def save(root,k):
 b=Board(k);p=root/k;p.mkdir(parents=True,exist_ok=True)
 write(p/'design.json',b.d);write(p/'choice.json',b.bom)
 return p
if __name__=='__main__':
 for k in sys.argv[2:] or PROFILES:
  p=save(Path(sys.argv[1]).resolve(),k);print(k,len(read(p/'design.json')['parts']))
