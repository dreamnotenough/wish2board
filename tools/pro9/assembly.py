"""按保存后的封装位置和 Gerber 文件检查全部器件包络与固定片。"""
from check import *
import tempfile
from assembly_review import check_assembly,flashes
def inspect(root):
 k=root.name;out=root/'out';p=out/'pcb/PCB1.epcb2';d=read(root/'design.json')
 with tempfile.TemporaryDirectory() as tmp:
  path=Path(tmp)/'pads.json'
  subprocess.run(['node',HERE.parent/'epcb_pads.js','--epcb',p,'--out',path],stdout=subprocess.DEVNULL,check=True)
  geo=read(path)['value']
 with zipfile.ZipFile(next((out/'manufacture').glob('*gerber.zip'))) as z:
  result=check_assembly(out,p,d,geo['pads'],geo['viaList'],z)
  if k in PROFILES:
   layers=[flashes(z,t) for t in ('TopLayer.GTL','TopPasteMaskLayer.GTP')]
   for ref,(val,tag,code) in read(root/'choice.json').items():
    if not tag.startswith('PH'):continue
    pads=[a for a in geo['pads'] if a['ref']==ref]
    assert len(pads)==int(tag[2])+2
    for pad in pads:
     mp=pad['num'].startswith('MP')
     x,y=pad['x']*.0254,pad['y']*.0254
     w,h=(1.6,3) if mp else (1,5.5)
     assert all(any(math.dist(v,(x,y,w,h))<.003 for v in layer) for layer in layers),(ref,pad['num'])
    result['connectors'].append(dict(ref=ref,code=code))
  return result
def boards(base):
 for k in sorted([p.name for p in (REPO/'cases').glob('[A-Z]*/design.json') for p in [p.parent]]+['AF']+list(PROFILES)):
  yield (base/('v3' if k in PROFILES else 'dc' if k=='P' else 'alt') if base and k in [*KEYS,*PROFILES] else REPO/('advanced' if k in PROFILES or k=='AF' else 'cases'))/k
if __name__=='__main__':
 results={}
 for root in boards(Path(sys.argv[1]) if len(sys.argv)>1 else None):
  try:results[root.name]=inspect(root)
  except Exception as e:print(root.name,str(e)[:140],e.__traceback__.tb_next.tb_lineno)
 print(len(results),sum(x['pairs'] for x in results.values()))
 if len(results)==40:write(REPO/'advanced/assembly.json',results)
