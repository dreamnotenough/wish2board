"""在副本内增大旧实验板的输入座与阻容间距，保留板框、其他位号和网络。"""
from assembly import *
from legacy_planes import pour
import traceback
def run(root):
 k=root.name;src=REPO/'cases'/k;out=root/'out'
 d=read(src/'design.json');ref='R1' if k in 'FI' else 'C1'
 x,y,angle=d['pcb']['place'][ref]
 assert k in 'FGHIJ' and (x,y,angle)==(390,460,0)
 for sub in ['sch','pcb']:shutil.copytree(src/'out'/sub,out/sub)
 shutil.copy2(next((src/'out').glob('*.eprj3')),out)
 pcb=out/'pcb/PCB1.epcb2';parts=records(pcb);lines=[];changes=Counter()
 key=next(b['parentId'] for h,b,l in parts if h.get('type')=='ATTR' and b.get('key')=='Designator' and b['value']==ref)
 for h,b,l in parts:
  t=h.get('type')
  if t=='DOCHEAD':active=b['docType']=='PCB'
  if active:
   if t=='COMPONENT' and h['id']==key:
    assert b['x']==390 and b['y']==460
    b['x']+=50;changes['元件']+=1
   elif t=='ATTR' and b.get('parentId')==key and b['key']=='Designator':
    b['x']+=50;changes['位号']+=1
   elif t=='LINE' and b['startY']==460 and b['endY']==460 and (b['startX'],b['endX']) in [(170,360),(420,565)]:
    b['endX' if b['startX']==170 else 'startX']+=50;changes['铜线']+=1
   else:lines.append(l);continue
   l=pack(h,b)
  lines.append(l)
 assert changes=={'元件':1,'位号':1,'铜线':2},changes
 pcb.write_text('\n'.join(lines)+'\n','utf8')
 d['pcb']['place'][ref][0]+=50;write(root/'design.json',d)
 pour(root);export(root,full=True)
 note=verify(root);detail=inspect(root);assert detail['minimum_mm']>.25
 note['assembly']=detail;note['shift']={ref:[50,0]};write(out/'finish-note.json',note)
 print(k,detail['minimum_mm'],detail['nearest'],flush=True)
if __name__=='__main__':
 for k in sys.argv[2:] or 'FGHIJ':
  try:run(Path(sys.argv[1]).resolve()/k)
  except Exception:traceback.print_exc()
