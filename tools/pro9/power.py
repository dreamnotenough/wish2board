"""迁移旧版独立直流入口。保留原网络和位号，分离共享的信号座库。"""
from build import *
MX='MX128L-3.81-02P-GN01-Cu-Y-A'
HDR='PZ254V-11-04P'
KEYS='Q AF AA AB AC AD AE P'.split()
def pack(h,b):return encode(h)+'||'+encode(b)+'|'
def uid(s):return hashlib.sha256(s.encode()).hexdigest()[:16]
def patch_power(p,k,loc):
 rows=records(p);q=k in ['Q','AF'];motor=k=='P'
 docs={};parts={};refs={};devices={};doc=''
 for h,b,l in rows:
  t=h.get('type')
  if t=='DOCHEAD':doc=b['docType'];id=b['uuid'];docs[id]=[]
  docs[id].append((h,b,l))
  if doc in ('PCB','SCH_PAGE') and t=='ATTR':
   if b['key']=='Designator':refs[b['parentId']]=b['value']
   if b['key']=='Device':devices[b['parentId']]=b['value']
  if t=='COMPONENT' and b.get('attrs',{}).get('DeviceName'):devices[h['id']]=json.loads(b['attrs']['DeviceName'])['uuid']
 targets={key:r for key,r in refs.items() if r in loc};assert len(targets)==len(loc)
 rewrite={};extra=[];replace={}
 for key,r in targets.items():
  mx=r=='J1' or motor;name=MX if mx else HDR;code='C5188452' if mx else 'C492403'
  old=devices[key];new=old if q else uid(old+MX)
  items=deepcopy(docs[old]);meta=next(b for h,b,l in items if h.get('type')=='META')
  attr=meta['attributes'];fp=attr['Footprint'];nf=fp if q else uid(fp+MX)
  rewrite[key]=(new,nf,name)
  if new not in replace:
   meta.update(title=name,source='',description='',tags=[])
   attr={j:v for j,v in attr.items() if j in ('Symbol','SymbolName','Designator','Add into BOM','Convert to PCB')}
   attr.update(Name=name,Value=name,Footprint=nf,FootprintName=encode(dict(name=name,uuid=nf,source='')),Manufacturer='MAX' if mx else 'XFCN',Supplier='LCSC')
   attr.update({'Supplier Part':code,'Manufacturer Part':name,'Supplier Footprint':'P=3.81mm' if mx else 'P=2.54mm'})
   meta['attributes']=attr;items[0][1]['uuid']=new
   replace[new]=[pack(h,b) if h else l for h,b,l in items]
  if nf in replace:continue
  lines=[];replace[nf]=lines
  for h,b,l in deepcopy(docs[fp]):
   t=h.get('type')
   if t=='DOCHEAD':b['uuid']=nf
   elif t=='META':b.update(title=name,source='',description='',tags=[])
   elif t=='PAD':
    if not b['num'].isdigit():continue
    diam=mm(1.30 if mx else 1.10);size=mm(1.80 if mx else 1.70)
    b.update(layerId=12,centerX=(int(b['num'])-1)*(150 if mx else 100)-(75 if mx else 150),centerY=0,padAngle=0,relativeAngle=0,plated=True,hole=dict(holeType='ROUND',width=diam,height=diam),defaultPad=dict(padType='RECT' if b['num']=='1' else 'ELLIPSE',width=size,height=size,radius=0),topPasteExpansion=None,bottomPasteExpansion=None,topSolderExpansion=None,bottomSolderExpansion=None)
   elif t in ('POLY','STRING','FILL','ARC','MODEL','3D_MODEL'):continue
   elif t=='ATTR':
    if b['key']=='Footprint':b['value']=name
    else:continue
   lines.append(pack(h,b) if h else l)
  w,a,c=(150,157.48,133.858) if mx else (200,50,50)
  for j,path in enumerate([[-w,-a,'L',w,-a,w,c,-w,c,-w,-a],[-w,-a+18,'L',-w+18,-a,w,-a,w,c,-w,c,-w,-a+18]]):
   lines.append(pack(dict(type='POLY',id='eBody'+str(j),ticket=112+j),dict(groupId=0,netName='',layerId=48 if not j else 3,width=2 if not j else 6,path=path,locked=False,zIndex=113+j,polyType='NORMAL')))
 out=[];ticket=max(h.get('ticket',0) for h,b,l in rows)
 def add(t,**kw):
  h=dict(type=t,id=uid(k+str(kw)),ticket=ticket+len(extra)+1)
  extra.append(pack(h,dict(partitionId='',groupId=0,layerId=1,locked=False,zIndex=-1)|kw))
 def tr(n,w,z,*pts):
  for (x,y),(u,v) in zip(pts,pts[1:]):add('LINE',netName=n,width=w,layerId=z,startX=x,startY=y,endX=u,endY=v)
 def silk(x,y,s):add('STRING',layerId=3,x=x,y=y,text=s,fontFamily='default',fontSize=32,strokeWidth=6,bold=0,italic=0,origin='LEFT_BOTTOM',angle=0,reverse=False,expansion=0,mirror=False)
 for id,group in docs.items():
  if id in replace:out.extend(replace[id]);continue
  doc=group[0][1].get('docType')
  if doc in ('PCB','SCH_PAGE') and not q:
   for sub in replace.values():out.extend(sub)
  for h,b,l in group:
   t=h.get('type')
   if doc not in ('PCB','SCH_PAGE'):out.append(l);continue
   if t=='COMPONENT' and h['id'] in rewrite:
    key=h['id'];new,nf,name=rewrite[key]
    b['attrs']['DeviceName']=encode(dict(name=name,uuid=new,source=''))
    if doc=='PCB':b.update(zip(('x','y','angle'),loc[targets[key]]))
    else:b['attrs']['FootprintName']=encode(dict(name=name,uuid=nf,source=''))
   elif t=='ATTR' and b['parentId'] in targets:
    key=b['parentId'];new,nf,name=rewrite[key];r=targets[key]
    if b['key']=='Device':b['value']=new
    if b['key']=='Footprint' and b.get('value'):b['value']=nf
    if b['key']=='Name' and b.get('value') and not q:b['value']=name
    if doc=='PCB' and b['key']=='Designator' and (r=='J1' or motor):
     x,y,_=loc[r];b.update(x=365 if q or motor else 130,y=y+125 if q or motor else y+175,angle=0,fontSize=30,strokeWidth=6,origin='LEFT_BOTTOM')
   elif doc=='PCB' and t in ('POUR','POURED'):continue
   elif doc=='PCB' and t=='STRING' and q and b['text']=='5V IN':continue
   elif doc=='PCB' and t=='FILL' and q and b['netName'] in ('VIN5','SWDIO'):continue
   elif doc=='PCB' and t=='VIA':
    x,y=b['centerX'],b['centerY']
    if q and b['netName']=='SWDIO' and x>1899:continue
    if q and x<340 and 1050<y<1420:continue
    if motor and x==220 and y in (300,860):continue
   elif doc=='PCB' and t=='LINE':
    x,y,u,v=[b[z] for z in ('startX','startY','endX','endY')];n=b['netName']
    if q and n=='SWDIO' and x>1775:continue
    if q and n=='GND' and ((abs(y-317.46)<1 and x>1589) or (x>1717 and 1063<y<1195)):continue
    if q and ((n=='VIN5' and x<255 and v>1100) or (n=='GND' and abs(u-350)<1 and abs(v-1250)<1)):continue
    if motor:
     if n in ('VM','VCC') and x<300 and (u<300 or n=='VCC'):continue
     if n=='VM' and x<300 and u>900:b.update(startX=325.8,startY=375)
     if n=='GND' and x==340 and y in (270,870):b['startX']=225
    elif not q and x==175 and abs(y-loc['J1'][1])==49:
     tr(n,b['width'],1,(175,loc['J1'][1]+(75 if n!='GND' else -75)),(201,y));b['startX']=201
   else:out.append(l);continue
   out.append(pack(h,b))
 if p.suffix=='.epcb2':
  if q:
   tr('SWDIO',8,2,(1776.0655,1333.7966),(1900,1333.7966),(1900,410),(1950,360))
   tr('GND',10,1,(1590.096,317.4592),(1720,317.4592),(1747.4592,290),(2080,290),(2150,360))
   tr('GND',11,1,(1717.0656,1063.7873),(1803.2783,1150),(2060,1150),(2150,1240))
   tr('VIN5',18,1,(212.4395,619.9984),(212.4395,940),(100,1052.4395),(100,1245),(180,1325))
   tr('GND',24,1,(630.1384,969.8575),(424.9959,1175),(180,1175))
   silk(364,1305,'+5V');silk(364,1158,'GND')
  if motor:
   tr('VM',20,2,(180,375),(325.8,375));tr('VCC',18,2,(180,975),(320,975),(435,860))
   for y,s in [(300,'VM'),(900,'VCC')]:
    tr('GND',20,1,(180,y-75),(225,y-30))
    silk(365,y+57,'+'+s);silk(365,y-94,'GND')
  out.extend(extra)
 p.write_text('\n'.join(out)+'\n','utf8')
def prepare(base,k):
 from legacy_planes import pour
 root=base/k;out=root/'out';src=REPO/('advanced' if k=='AF' else 'cases')/k
 for name in ('pcb','sch'):shutil.copytree(src/'out'/name,out/name,dirs_exist_ok=True)
 shutil.copy2(next((src/'out').glob('*.eprj3')),out)
 d=read(src/'design.json');place=d['pcb']['place'];loc={}
 for part in d['parts']:
  r=part['id']
  if r=='J1' or (k=='P' and r=='J2') or (k in ('Q','AF') and r.startswith('J')):
   mx=r=='J1' or k=='P'
   if mx and k in ('Q','AF','P'):place[r]=[180,place[r][1],270]
   loc[r]=place[r]
   part['value']=MX if mx else HDR
   if 'ic' in part:part['ic']=MX
   if 'footprint' in part:
    f=part['footprint'];f['name']=part['value'];f['pads']=[[str(j+1),x,0,mm(1.8 if mx else 1.7),mm(1.8 if mx else 1.7),mm(1.3 if mx else 1.1)] for j,x in enumerate([-75,75] if mx else [-150,-50,50,150])]
 write(root/'design.json',d)
 for p in [out/'pcb/PCB1.epcb2',next(out.rglob('*.esch2'))]:patch_power(p,k,loc)
 pour(root)
 for script,args in [('drc',['--clearance','6']),('netcheck',['--design',root/'design.json'])]:
  z=subprocess.run(['node',SK/(script+'.js'),'--dir',out,*args],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8')
  (root/(script+'.txt')).write_text(z.stdout,'utf8');print(k,z.stdout.splitlines()[-1][:120])
if __name__=='__main__':
 for k in sys.argv[2:] or KEYS:prepare(Path(sys.argv[1]).resolve(),k)
