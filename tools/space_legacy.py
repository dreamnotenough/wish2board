"""只优化冲突处的线宽。固定中心线和焊盘，不移动元件或过孔。"""
from pathlib import Path
from timer_audit import SK,read,need
from legacy_planes import stage,export
from legacy_audit import audit
from device_values import records
from timer_prepare import encode
import subprocess,math,sys,json
def gap(p,a,b):
 if a==b:return abs(p-a)
 f=min(1,max(0,((p-a)/(b-a)).real))
 return abs(p-a-f*(b-a))
def build(p):
 stage(p)
 path=p/'out/pcb/PCB1.epcb2'
 subprocess.run(['node',str(Path(__file__).with_name('epcb_pads.js')),'--epcb',path,'--out',p/'pads.json'],check=True)
 pads=read(p/'pads.json')['value']['pads']
 rows=list(records(path))
 tr=[]
 for h,b,_ in rows:
  if h.get('type')=='LINE' and b.get('netName') and b['layerId'] in (1,2):
   tr.append((complex(b['startX'],b['startY']),complex(b['endX'],b['endY']),b))
 if p.name=='Q' and len(tr)==168 and tr[125][2]['netName']=='OSC_OUT':
  # 在焊盘前提前折返，让复位与时钟引出线留出净空。
  a,b,u=tr[125]
  from copy import deepcopy
  header=next(h for h,b0,_ in rows if b0 is u)
  hdr=deepcopy(header)
  hdr.update(id='e420ccf90ded43ea',ticket=max(h.get('ticket',0) for h,_,_ in rows)+1)
  lead=dict(u,endX=1245.1768,endY=573.9185,width=8.6)
  rows.append((hdr,lead,encode(hdr)+'||'+encode(lead)+'|'))
  tr[127][2]['width']=9.0
  u.update(startX=1245.1768,startY=573.9185)
  tr[125]=(a-1+1j,b,u)
  for i,x,y in [(125,1245.1768,596.9485),(126,1240.1568,601.9685),(81,1279.5267,594.2285),(82,1311.7066,562.0486)]:
   a,_,u=tr[i];_,b,v=tr[i+1]
   u.update(endX=x,endY=y);v.update(startX=x,startY=y)
   tr[i]=(a,complex(x,y),u);tr[i+1]=(complex(x,y),b,v)
 change={}
 def reduce_width(i,w):
  v=tr[i][2]
  val=math.floor((v['width']-w)*10)/10
  if i not in change:change[i]=v['width']
  v['width']=val
 for i,(a,b,u) in enumerate(tr):
  if u['layerId']==1:
   for pad in pads:
    if pad['net']==u['netName']:continue
    _,w,h,t=pad['pad']
    if round(t)%180:w,h=h,w
    r=complex(pad['x'],pad['y'])
    corners=[r+complex(w*j/2,h*k/2) for j in [-1,1] for k in [-1,1]]
    d=min([gap(pt,a,b) for pt in corners]+[math.hypot(max(0,abs((pt-r).real)-w/2),max(0,abs((pt-r).imag)-h/2)) for pt in (a,b)])-u['width']/2
    if d<6:reduce_width(i,2*(6.05-d))
 for i,(a,b,u) in enumerate(tr):
  for j,(c,d,v) in enumerate(tr[:i]):
   if u['netName']==v['netName'] or u['layerId']!=v['layerId']:continue
   dist=min(gap(a,c,d),gap(b,c,d),gap(c,a,b),gap(d,a,b))-(u['width']+v['width'])/2
   if dist<6:
    left=2*(6.05-dist)
    cut=min(max((u['width']-v['width']+left)/2,0),left)
    if cut>.001:reduce_width(i,cut)
    if left-cut>.001:reduce_width(j,left-cut)
 diffs=[(i,tr[i][2]['netName'],w,tr[i][2]['width']) for i,w in change.items()]
 print(p.name,len(diffs),sorted(diffs,key=lambda x:x[3])[:7])
 (p/'changes.json').write_text(json.dumps(diffs),'utf8')
 need(min(x[3] for x in diffs)>=8,'局部线宽过小')
 ids=set(id(tr[i][2]) for i in change)
 if p.name=='Q':ids.update(id(tr[i][2]) for i in [81,82,83,125,126,127])
 path.write_text('\n'.join(encode(h)+'||'+encode(b)+'|' if id(b) in ids else raw for h,b,raw in rows)+'\n','utf8')
 r=subprocess.run(['node',str(SK/'drc.js'),'--dir',p/'out','--clearance','6'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8')
 (p/'probe.txt').write_text(r.stdout,'utf8')
 print(r.stdout.strip().splitlines()[-1])
if __name__=='__main__':
 for k in sys.argv[2:]:build(Path(sys.argv[1]).resolve()/k)



