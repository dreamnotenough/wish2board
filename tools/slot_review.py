"""在独立副本内加宽 USB-C 固定脚焊环，保持钻孔中心、槽长和槽宽。"""
from pathlib import Path
import shutil,sys,subprocess,traceback
from legacy_planes import export,ROOT
from timer_audit import read,need,SK,audit
from legacy_audit import audit as other
from timer_prepare import encode
from device_values import records
def widen(p):
 lines=[];seen=set()
 for h,b,line in records(p):
  if h.get('type')=='PAD' and (b.get('hole') or {}).get('holeType')=='SLOT' and b['defaultPad']['padType']=='OVAL':
   a=b['defaultPad'];hole=b['hole']
   need(b['relativeAngle']==90 and b['plated'] and b['num'] in '1234' and abs(hole['height']-31.496)<.01,'非预期封装')
   a.update(width=52,height=max(a['height'],hole['width']+20.5))
   seen.add(b['num']);line=encode(h)+'||'+encode(b)+'|'
  lines.append(line)
 need(seen==set('1234'),'固定脚数量异常')
 p.write_text('\n'.join(lines)+'\n','utf8')
def run(p):
 k=p.name
 src=ROOT/'cases'/k
 out=p/'out'
 if not out.exists():
  p.mkdir(parents=True,exist_ok=True)
  shutil.copy2(src/'design.json',p)
  for folder in ('pcb','sch'):shutil.copytree(src/'out'/folder,out/folder)
  shutil.copy2(next((src/'out').glob('*.eprj3')),out)
  if (src/'out/build.log').exists():
   shutil.copy2(src/'out/build.log',p);shutil.copy2(p/'build.log',out)
  widen(out/'pcb/PCB1.epcb2')
 res=subprocess.run(['node',SK/'drc.js','--dir',out,'--clearance','6'],capture_output=True,encoding='utf8')
 need('(0 error(s)' in res.stdout,res.stdout[:500]+res.stderr[:150])
 if not (p/'screen-sch.json').exists():export(p)
 if k in 'LMR':other(p)
 else:audit(p)
 print('完成',k,flush=True)
if __name__=='__main__':
 for k in sys.argv[2:]:
  try:run(Path(sys.argv[1]).resolve()/k)
  except Exception:traceback.print_exc()
