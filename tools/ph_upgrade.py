"""将两针逻辑符号和临时插件封装同步迁移到立式贴片 PH 座。"""
import math,json,hashlib
from device_values import records
from timer_prepare import encode
MPN='B2B-PH-SM4-TB(LF)(SN)'
FP='JST_PH_B2B-PH-SM4-TB_2P'
def clean(s):
 for a,b in [('CONN-TH_XH2.54-2P',FP),('XH2.54-2PIN-直针',MPN),('XH2.54-2PIN',FP),('XH2.54-2P','PH-2P'),('C9900011425','C160352')]:s=s.replace(a,b)
 return s
def mm(x):return round(x/.0254,5)
def edit(p,k,d):
 rows=records(p);lines=[]

 def emit(h,b):lines.append(encode(h)+'||'+encode(b)+'|')
 refs={b['parentId']:b['value'] for h,b,_ in rows if h.get('type')=='ATTR' and b['key']=='Designator'}
 parts={h['id']:b for h,b,_ in rows if h.get('type')=='COMPONENT'}
 phrefs={q['id'] for q in d['parts'] if 'B2B-PH' in q.get('ic','')}
 for h,b,line in rows:
  t=h.get('type')
  if t=='DOCHEAD':doc=b['docType'];ph=cap=False
  if t=='META':
   ph=doc=='FOOTPRINT' and 'CONN-TH_XH' in b['title']
   cap=doc=='FOOTPRINT' and b['title'] in ('C0603','R0603')
   if ph:b.update(description='立式贴片，带两个固定焊脚',tags=['JST','PH'],source='')
   if doc=='DEVICE' and 'XH2.54' in line:
    a=b['attributes'];b['source']=''
    for key in list(a):
     if '3D Model' in key:del a[key]
    a.update(Name='JST PH 2P',Manufacturer='JST',Datasheet='https://www.jst.co.uk/downloads/series/ePH.pdf')
  if ph and t in ['FILL','POLY','LINE']:continue
  if ph and t=='PAD':
   sg=-1 if b['num']=='1' else 1
   b.update(centerX=mm(sg),centerY=mm(-.5),layerId=1,hole=None,padOffsetX=0,padOffsetY=0,topSolderExpansion=2)
   b['defaultPad'].update(width=mm(1),height=mm(5.5))
   emit(h,b)
   a=dict(b,centerX=mm(sg*3.4),centerY=mm(1.75),num='MP'+b['num'],defaultPad=dict(b['defaultPad'],width=mm(1.6),height=mm(3)),zIndex=51+sg)
   emit(dict(h,ticket=61+sg,id='eMP'+b['num']),a)
   if sg==1:
    for j,(ly,xy) in enumerate([(48,[-3.975,4.25,3.975,4.25,3.975,-.75,-3.975,-.75,-3.975,4.25]),(3,[-4,3.7,-4,4.18,4,4.18,4,3.7]),(3,[-4,-.15,-4,-.77,-1.95,-.77,-1.95,-3.2]),(3,[4,-.15,4,-.77,1.95,-.77]),(3,[-1.95,-3.2,-2.42,-2.8,-2.42,-3.2,-1.95,-3.2])]):
     v=list(map(mm,xy));v.insert(2,'L')
     emit(dict(type='POLY',ticket=70+j,id='ePH'+str(j)),dict(groupId=0,netName='',layerId=ly,width=6 if ly==3 else 2,path=v,locked=False,zIndex=70+j,polyType='NORMAL'))
   continue
  if cap and t=='POLY' and b['layerId']==3:
   if b['path'][2]!='L' or abs(b['path'][0])>18:continue
   b['width']=6;b['path'][3]=math.copysign(30,b['path'][3])
  if doc=='SCH_PAGE' and t=='ATTR' and b.get('valueVisible') and refs.get(b.get('parentId')) in phrefs:
   c=parts[b['parentId']];sg=-1 if c['rotation']==180 else 1
   if b['key'] in ['Name','Designator']:
    b.update(x=c['x']+sg*20,align='LEFT_BOTTOM' if sg==1 else 'RIGHT_BOTTOM',y=c['y']+(8 if b['key']=='Designator' else -12))
    if b['key']=='Name':b.update(fontSize=9)
    emit(h,b);continue
  if doc=='PCB':
   if t=='ATTR' and b.get('valueVisible') and b['key']=='Designator':
    r=b['value']
    loc={'R':{'J3':(1520,347),'J2':(1480,725)}}.get(k,{})
    if k in set('ABDEKN'):loc={'J2':(815,729)}
    if r in loc:
     x,y=loc[r];b.update(x=x,y=y,fontSize=32);emit(h,b);continue
   if t=='STRING' and b['text'].startswith('K    +5V'):b['y']=285
   if t=='COMPONENT':
    ref=refs[h['id']]
    if ref in d['pcb']['place']:
     x,y,ang=d['pcb']['place'][ref]
     b.update(x=x,y=y,angle=ang)
   if t=='STRING' and b.get('text') in ['+','-'] and b['y']==895:
    b.update(x=752 if b['text']=='+' else 908,y=729,fontSize=32)
  if t and (ph or cap or t in ('META','COMPONENT','STRING')):emit(h,b)
  else:lines.append(line)
 p.write_text(clean('\n'.join(lines)+'\n'),'utf8')

def install(out,design,key):
 # 旧库仅提供原理图双针符号。写出前同步替换两端库、器件属性和走线。
 k=key
 d=json.loads(clean(encode(design)))
 pcb=out/'pcb/PCB1.epcb2'
 if 'CONN-TH_XH2.54-2P' not in pcb.read_text('utf8'):
  raise ValueError('未找到两针符号对应的临时封装，请检查输入库')
 for p in (pcb,next((out/'sch').rglob('*.esch2'))):edit(p,k,d)
 rows=records(pcb);lines=[];extra=[]
 ticket=max(h.get('ticket',0) for h,_,_ in rows)+1
 def add(t,b):
  h=dict(type=t,ticket=ticket+len(extra),id=hashlib.sha256((k+str(len(extra))+'PH6').encode()).hexdigest()[:16])
  extra.append(encode(h)+'||'+encode(b)+'|')
 def track(n,w,*pts,ly=1):
  for (x,y),(u,v) in zip(pts,pts[1:]):
   if (x,y)!=(u,v):add('LINE',dict(partitionId='',groupId=0,netName=n,layerId=ly,startX=x,startY=y,endX=u,endY=v,width=w,locked=False,zIndex=-1))
 def via(x,y,n='GND'):
  add('VIA',dict(partitionId='',groupId=0,netName=n,ruleName='',centerX=x,centerY=y,holeDiameter=12,viaDiameter=26,viaType='NORMAL',topSolderExpansion=None,bottomSolderExpansion=None,locked=False,unusedInnerLayers=[],propagationDelay=0))
 tim=k in set('ABDEKN')
 for h,b,l in rows:
  t=h.get('type')
  if t=='STRING':
   if k=='R' and b['text'].startswith('J3'):b.update(x=915,y=182)
   if k=='P' and b['text'].startswith('TB6612'):b.update(fontSize=32,x=62,y=52)
   l=encode(h)+'||'+encode(b)+'|'
  if t=='LINE' and b.get('netName'):
   n=b['netName'];ly=b['layerId'];x,y,u,v=[b[a] for a in ['startX','startY','endX','endY']];w=b['width']
   if tim:
    if n=='VBAT' and (x in (757,791) and y>=845):continue
    if n=='VBAT' and (x,u)==(757,757):
     track(n,w,(757,293),(757,740),(757,846),(791,880));track(n,w,(757,740),(896,740));continue
    if n=='GND' and (x,y)==(889,910):
     if ly==1:track(n,18,(889,875),(1037,875),(1037,910));via(925,875)
     else:track(n,18,(925,875),(925,839),(889,803),(889,464),ly=2)
     continue
   elif k=='R':
    if n=='V33' and x>=1420:continue
    if n=='GND' and x>=1559:continue
   elif k not in set('LMP') and n=='GND':
    if ly==1 and x in (170,175) and y>v and u in (235,237):
     track(n,w,(x,y),(300,y),(330,y-30),(330,v));continue
    if ly==1 and x in (235,237) and y==v:track(n,w,(330,y),(u,v));continue
    if ly==2 and min(x,u)==85:
     if x==u:track(n,w,(330,y-150),(330,v+30),ly=2)
     continue
    if ly==2 and x==1435 and u==1375:via(1375,v);continue
  lines.append(l)
 if k=='R':
  track('V33',26,(1420,434),(1501,353),(1501,185))
  track('GND',17,(1559,915),(1559,745));via(1559,745)
  track('GND',17,(1559,745),(1559,565),(1559,385),(1580,364),ly=2);via(1580,364);track('GND',17,(1580,364),(1580,185))
 pcb.write_text('\n'.join(lines+extra)+'\n','utf8')
