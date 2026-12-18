"""将器件参数与固定脚同步回原理图、PCB，按板层设置铺铜并复验。"""
from design import *
from fit import ext,gap
from router import route
import shutil,hashlib,itertools
sys.path.insert(0,str(HERE.parent))
from device_values import records
from timer_prepare import encode
from legacy_planes import export
from multilayer_rules import apply_rules
def labels(board):
 boxes=[ext(board,r) for r in board.bom]
 loc={}
 for r in sorted(board.bom,key=lambda r:board.bom[r][1] not in ('R0603','C0603','LED0603')):
  x,y,w,h=ext(board,r);a=12*len(r)+4;b=19
  for d in range(10,350,10):
   found=False
   for q in [0,-d,d]:
    for X,Y in [(x+q,y+h+b+d),(x+q,y-h-b-d),(x-w-a-d,y+q),(x+w+a+d,y+q)]:
     z=(X,Y,a,b)
     if X-a<16 or X+a>board.w-16 or Y-b<16 or Y+b>2334:continue
     if all(gap(z,B)>=8 for B in boxes):
      loc[r]=[X-a+4,Y-b+5];boxes.append(z);found=True;break
    if found:break
   if found:break
  assert r in loc,r
 return loc
def patch(p,board):
 rows=records(p);doc='';refs={};dev={};meta={};loc=labels(board)
 for h,b,l in rows:
  t=h.get('type')
  if t=='DOCHEAD':doc=b['docType'];uid=b['uuid']
  if t=='META' and doc=='DEVICE':meta[uid]=b
  if doc in ('SCH_PAGE','PCB'):
   if t=='ATTR':
    if b['key']=='Designator':refs[b['parentId']]=b['value']
    if b['key']=='Device':dev[b['parentId']]=b['value']
   if t=='COMPONENT' and b.get('attrs',{}).get('DeviceName'):dev[h['id']]=json.loads(b['attrs']['DeviceName'])['uuid']
 used={}
 for k,r in refs.items():
  if r not in board.bom:continue
  value,tag,code=board.bom[r];uid=dev[k]
  a=meta[uid]['attributes']
  assert used.setdefault(uid,value)==value,(r,value,used[uid])
  a.update(Name=value,Value=value)
  if code:a['Supplier Part']=code
  if tag in PKG and tag!='R1206':a['Manufacturer Part']=value
 assert set(board.bom)<=set(refs.values())
 out=[]
 def emit(h,b):out.append(encode(h)+'||'+encode(b)+'|')
 for h,b,l in rows:
  t=h.get('type')
  if t=='DOCHEAD':doc=b['docType'];tag=''
  if t=='META':tag=b['title'].removeprefix('WB_') if 'title' in b else ''
  if t=='META' and doc=='DEVICE':emit(h,b);continue
  if doc=='PCB' and t=='COMPONENT' and h['id'] in refs:
   b.update(zip(('x','y','angle'),board.d['pcb']['place'][refs[h['id']]]));emit(h,b);continue
  if doc=='PCB' and t=='ATTR' and b['key']=='Designator':
   x,y=loc[b['value']];b.update(x=x,y=y,fontSize=28,strokeWidth=6,origin='LEFT_BOTTOM',angle=0,valueVisible=True)
   emit(h,b);continue
  if doc=='FOOTPRINT':
   if t=='PAD' and (b.get('hole') or {}).get('holeType')=='SLOT':
    length=1.4 if b['num'] in ('2','3') else 1.7
    b['hole'].update(width=mm(length),height=mm(.6));b['defaultPad'].update(width=52,height=mm(length+.52))
    emit(h,b);continue
   if t=='PAD' and tag.startswith('PH') and b['num']=='1':
    for j,s in enumerate([-1,1],1):
     emit(dict(h,ticket=70+j,id='eMP'+str(j)),dict(b,centerX=mm(s*(int(tag[-1])+1.4)),centerY=mm(1.75),num='MP'+str(j),defaultPad=dict(b['defaultPad'],width=mm(1.6),height=mm(3)),zIndex=51+j))
   if t=='POLY' and tag in ('LED0603','C0603','R0603') and b['layerId']==3:
    if tag=='LED0603':
     b.update(width=6,path=[-62,-24,'L',-62,24]);emit(h,b)
    else:
     b.update(width=6);emit(h,b)
    continue
   if t=='POLY' and tag in PKG:
    if b['layerId']!=48:continue
    ph=tag.startswith('PH')
    if ph:w=mm(int(tag[-1])-1+2.975);top=mm(4.25);bot=-mm(.75)
    else:
     W,H={'SO8':(3.9,4.9),'PW16':(4.4,5),'DGS10':(3,3),'DBV6':(1.6,2.9),'SOT25':(1.6,2.9),'ASFL1':(5,3.2),'R1206':(3.2,1.6)}[tag]
     w=mm(W/2);top=mm(H/2);bot=-top
    b.update(path=[-w,bot,'L',w,bot,w,top,-w,top,-w,bot]);emit(h,b)
    a=max(abs(z[1])+z[3]/2 for z in PKG[tag])+13
    y=max(top,max(abs(z[2])+z[4]/2 for z in PKG[tag]))+13
    paths=[[-a,y,'L',a,y],[-a,-y,'L',a,-y]]
    if ph:paths=[[-w,top,'L',w,top],[-w,0,'L',-w,-70,-w+22,-70],[w,0,'L',w,-70]]
    elif tag!='R1206':
     sg=-1 if tag=='ASFL1' else 1
     paths.append([-a,sg*y,'L',-a,sg*(y-22)])
    for j,path in enumerate(paths):emit(dict(h,ticket=82+j,id=f'eMark{j}'),dict(b,layerId=3,width=6,path=path,zIndex=86+j))
    continue
  out.append(l)
 p.write_text('\n'.join(out)+'\n','utf8')
def copper(p,root,board):
 ticket=max(h.get('ticket',0) for h,b,l in records(p));extra=[]
 def put(t,**kw):
  b=dict(partitionId='',groupId=0,locked=False,**kw)
  h=dict(type=t,ticket=ticket+len(extra)+1,id=hashlib.sha256(encode(b).encode()).hexdigest()[:16])
  extra.append(encode(h)+'||'+encode(b)+'|')
 for x,y,s in [(768,2265,board.k+'  /  '+board.k[1]+'L'),(768,2185,'USB 5V'),(1350,2316,'1 V33  SWD'),(1980,2316,'1 V33  UART')]:
  put('STRING',layerId=3,x=x,y=y,text=s,fontFamily='default',fontSize=36,strokeWidth=6,bold=0,italic=0,origin='CENTER_MIDDLE',angle=0,reverse=False,expansion=0,mirror=False,zIndex=-1)
 for n,k,m,x,y,u,v,r in read(root/'routes.json'):
  if k==1:put('LINE',netName=n,layerId=m,startX=x,startY=y,endX=u,endY=v,width=2*r,zIndex=-1)
  else:put('VIA',netName=n,ruleName='',centerX=x,centerY=y,holeDiameter=12,viaDiameter=26,viaType='NORMAL',topSolderExpansion=None,bottomSolderExpansion=None,unusedInnerLayers=[],propagationDelay=0)
 w=board.w-15;h=2335
 for layer,n in [(1,G),(2,G)]+list(enumerate([G,V,'VBUS',G][:int(board.k[1])-2],15)):
  put('POUR',netName=n,layerId=layer,width=.2,name=f'{n} L{layer}',order=1,path=[[15,15,'L',w,15,w,h,15,h,15,15]],pourType=dict(pourType='SOLID',fineness=8),keepIsland=False,zIndex=-1)
 with p.open('a',encoding='utf8') as f:f.write('\n'.join(extra)+'\n')
 if int(board.k[1])>2:apply_rules(p,read(REPO/'cases/D/out/export.json')['value']['review']['expected'])
def build(root,dll):
 board=Board(root.name);src=root/'base';dst=root/'out'
 for name in ['pcb','sch']:shutil.copytree(src/name,dst/name,dirs_exist_ok=True)
 shutil.copy2(next(src.glob('*.eprj3')),dst)
 pcb=dst/'pcb/PCB1.epcb2'
 from attach_models import attach
 for p in [pcb,next(dst.rglob('*.esch2'))]:
  patch(p,board)
  attach(p)
 subprocess.run(['node',HERE.parent/'epcb_pads.js','--epcb',pcb,'--out',root/'pads.json'],check=True)
 route(root,dll);copper(pcb,root,board)
 for script,args in [('drc',['--clearance','6']),('netcheck',['--design',root/'design.json'])]:
  r=subprocess.run(['node',SK/(script+'.js'),'--dir',dst,*args],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8')
  (root/(script+'.txt')).write_text(r.stdout,'utf8');print(r.stdout[-175:])
if __name__=='__main__':
 root=Path(sys.argv[1]).resolve()
 if sys.argv[2]=='export':export(root,full=True,update=root.name in ('AF','AA','AB','AC','AD','AE'))
 else:build(root,Path(sys.argv[2]))
