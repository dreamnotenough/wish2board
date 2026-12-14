"""从保存后的工程、客户端报告和实际制造文件回读验证。"""
from power import *
from timer_audit import regions,area,inside
from collections import Counter
import zipfile,re,base64,io,openpyxl,math
def verify(root):
 k=root.name;out=root/'out';design=read(root/'design.json');layers=design['board']['layers']
 raw=read(root/'export.json');v=raw['value'];a=v['review']
 assert raw['ok'] and a['saved'] and a['passed'] and a['rule']==a['wanted'] and a['results']==[True]*layers and a['count']==layers
 assert all(e['type']=='warn' for e in v['schRules'])
 sch=dict(Counter(e['rule'] for e in v['schRules']))
 m=out/'manufacture';m.mkdir(exist_ok=True);blobs={}
 for key,extension in [('gerber','zip'),('bom','xlsx'),('cpl','xlsx')]:
  buf=base64.b64decode(v[key]['b64'],validate=True)
  assert len(buf)==v[key]['bytes'] if 'bytes' in v[key] else buf
  (m/f'wishboard-{k}_{key}.{extension}').write_bytes(buf);blobs[key]=buf
 def sheet(key):return list(openpyxl.load_workbook(io.BytesIO(blobs[key]),read_only=True).active.values)[1:]
 bom={ref.strip():row for row in sheet('bom') if row[3] for ref in row[3].split(',')}
 cpl={row[0]:row for row in sheet('cpl') if row[0]}
 parts={p['id']:p for p in design['parts']}
 assert set(parts)==set(cpl)==set(bom),set(parts)^set(bom)
 for r,p in parts.items():
  if r[0] in 'RC':assert bom[r][5]==p['value'],(r,bom[r][5],p['value'])
  if k in PROFILES or p['value'] in [MX,HDR]:
   for x,y in zip(cpl[r][5:7],design['pcb']['place'][r][:2]):
    assert abs(float(x.removesuffix('mm'))-.0254*y)<.015,(r,x,y,cpl[r][:8])
 z=zipfile.ZipFile(io.BytesIO(blobs['gerber']));assert not z.testzip()
 drill=z.read('Drill_PTH_Through.DRL').decode()
 sizes={t:float(s) for t,s in re.findall(r'(T\d+)C([\d.]+)',drill)}
 holes=[];tool=''
 for line in drill.splitlines():
  if line in sizes:tool=line
  if line.startswith('X') and 'G85' not in line:
   x,y=line[1:].split('Y');holes.append((float(x),float(y),sizes[tool]))
 rows=records(out/'pcb/PCB1.epcb2');pcb=rows[max(i for i,(h,b,l) in enumerate(rows) if h.get('type')=='DOCHEAD' and b['docType']=='PCB'):]
 def objects(t):return [b for h,b,l in pcb if h.get('type')==t]
 vias=objects('VIA');report={};minGap=None
 if k in PROFILES:
  assert bom['J1'][8]=='C165948'
  assert drill.count('G85')==4 and 0.6 in sizes.values()
  b=Board(k)
  dims={r:ext(b,r) for r in parts}
  minGap=min((round(.0254*gap(dims[r],dims[s]),3),r,s) for r,s in itertools.combinations(parts,2))
  assert minGap[0]>=.38,minGap
  for r,(value,tag,code) in b.bom.items():
   if code:assert bom[r][8]==code,(r,bom[r][8],code)
  for j,n in enumerate([G,V,'VBUS',G][:layers-2],1):
   polys=regions(z.read(f'Gerber_InnerLayer{j}.G{j}').decode())
   pct=100*sum(area(g) for g in polys)/(b.w*2350*.0254**2)
   hits=[p for p in vias if p['netName']!=n and any(inside((p['centerX']*.0254,p['centerY']*.0254),g) for g in polys)]
   assert not hits and 70<pct<=100 and any(p['netName']==n for p in vias),(j,n,pct,len(hits))
   report[j]=[n,round(pct,2)]
 else:
  for r,p in parts.items():
   if p['value'] not in (MX,HDR):continue
   mx=p['value']==MX
   assert bom[r][8]==('C5188452' if mx else 'C492403')
   x,y,ang=design['pcb']['place'][r];assert ang in [0,270]
   for u in ([-75,75] if mx else [-150,-50,50,150]):
    pt=((x+(u if not ang else 0))*.0254,(y-(u if ang else 0))*.0254,1.3 if mx else 1.1)
    assert any(math.dist(pt,h)<.002 for h in holes),(r,pt)
   report[r]=[p['value'],p['pins']]
 net=(root/'netcheck.txt').read_text('utf8');assert 'netcheck: OK' in net
 for f,t in [('netcheck.txt','netcheck.txt'),('6mil.txt','drc-6mil.txt'),('4mil.txt','drc.json'),('export.json','export.json')]:shutil.copy2(root/f,out/t)
 for f,t in [('P1','sch'),('pcb','pcb')]:shutil.copy2(out/'shots'/(f+'.png'),out/(t+'.png'))
 drc=(root/'6mil.txt').read_text('utf8');assert '(0 error(s)' in drc
 warnings=re.findall(r'^warn (D\d+)',drc,re.M)
 assert not set(warnings)-{'D007','D010'}
 client=dict(passed=True,count=0,rule_set=a['rule'],errors=[])
 write(out/'drc-client.json',client)
 note=dict(case=k,board_name=design['name'],status='prototype',layers=layers,components=len(parts),vias=len(vias),tracks=len(objects('LINE')),netcheck=net.strip().splitlines()[-1],drc_client=client,schematic=sch,local=warnings,checks=report,minimum_mil_box_gap_mm=minGap)
 write(out/'finish-note.json',note)
 print(k,len(parts),sch,minGap or list(report),len(warnings),flush=True)
 return note
if __name__=='__main__':
 for arg in sys.argv[1:]:
  try:verify(Path(arg))
  except Exception as e:print(arg,type(e).__name__,str(e)[:180],e.__traceback__.tb_next.tb_lineno)
