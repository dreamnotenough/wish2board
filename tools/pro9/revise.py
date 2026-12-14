"""在用户指定的副本上调整 PC13 指示灯亮度，复验并断言布局、走线和网表冻结。"""
from assembly import *
from device_values import edit
def frozen(p):
 pos={};traces=[]
 for h,b,_ in records(p):
  t=h.get('type')
  if t=='DOCHEAD':pcb=b['docType']=='PCB'
  if pcb and t=='COMPONENT':pos[h['id']]=[b[n] for n in ['x','y','angle']]
  if pcb and t in ('LINE','VIA','PAD_NET'):traces.append((h['id'],b))
 return pos,sorted(traces)
def revise(src,dst):
 if dst.exists() or src.name not in PROFILES:raise ValueError('需要原始高级板和空白输出目录')
 k=src.name;work=dst/k;out=work/'out'
 d=read(src/'design.json');p=next(item for item in d['parts'] if item['id']=='R6')
 assert p['value']=='1k' and p['pins']=={'1':'V33','2':'LED_A'}
 p['value']='2.2k';choices=read(src/'choice.json');choices['R6'][0]=p['value']
 for name in ['pcb','sch']:shutil.copytree(src/'out'/name,out/name)
 shutil.copy2(next((src/'out').glob('*.eprj3')),out)
 write(work/'design.json',d);write(work/'choice.json',choices)
 pcb=out/'pcb/PCB1.epcb2';before=frozen(pcb)
 for path in [pcb,next(out.rglob('*.esch2'))]:
  text,refs=edit(path,{'R6':'2.2k'})
  assert refs=={'R6'}
  path.write_text(text,'utf8')
 export(work,full=True)
 info=verify(work);check=inspect(work)
 assert frozen(pcb)==before,'锁定数据变化'
 write(work/'revision.json',dict(wish='降低板载红灯亮度，冻结全部器件位置和走线',change='R6 1k → 2.2k',frozen_components=len(before[0]),frozen_objects=len(before[1]),assembly=check,audit=info))
if __name__=='__main__':revise(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
