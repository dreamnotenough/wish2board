"""在独立副本中按原厂尺寸调整连接器孔，保留孔中心和网络。"""
from pathlib import Path
import shutil,sys,subprocess,traceback
from legacy_planes import export,ROOT
from timer_audit import read,need,SK,audit
from legacy_audit import audit as other
from timer_prepare import encode
from device_values import records
def widen(p):
 """按韩荣 TYPE-C-31-M-12 和 JST B2B-XH-A 的机械图修订插件孔，尺寸以 mil 写入。"""
 lines=[];count=0
 for h,b,line in records(p):
  if h.get('type')=='PAD' and (b.get('hole') or {}).get('holeType')=='SLOT':
   a=b['defaultPad'];hole=b['hole']
   need(b['plated'] and b['num'] in ('1','2','3','4'),'非预期插脚')
   if a['padType']=='OVAL':
    need(b['relativeAngle']==90 and abs(hole['height']-31.496)<.01,'USB-C 原始槽宽不符')
    length=1.4 if b['num'] in ('2','3') else 1.7
    hole.update(width=round(length/.0254,5),height=round(.6/.0254,5))
    a.update(width=52,height=round((length+.52)/.0254,5))
   else:
    need(a['padType']=='RECT' and abs(hole['width']-41.338)<.01 and abs(hole['height']-39.37)<.01,'XH 原始孔不符')
    hole.update(holeType='ROUND',width=39.37008,height=39.37008)
   count+=1;line=encode(h)+'||'+encode(b)+'|'
  lines.append(line)
 need(count>0,'未找到待修订的孔')
 p.write_text('\n'.join(lines)+'\n','utf8')
def run(p):
 k=p.name
 src=ROOT/'cases'/k
 out=p/'out'
 if not out.exists():
  p.mkdir(parents=True,exist_ok=True)
  if (src/'plan.json').exists():shutil.copy2(src/'plan.json',p)
  shutil.copy2(src/'design.json',p)
  for folder in ('pcb','sch'):shutil.copytree(src/'out'/folder,out/folder)
  shutil.copy2(next((src/'out').glob('*.eprj3')),out)
  if (src/'out/build.log').exists():
   shutil.copy2(src/'out/build.log',p);shutil.copy2(p/'build.log',out)
  widen(out/'pcb/PCB1.epcb2')
 res=subprocess.run(['node',SK/'drc.js','--dir',out,'--clearance','6'],capture_output=True,encoding='utf8')
 need('(0 error(s)' in res.stdout,res.stdout[:500]+res.stderr[:150])
 if not (p/'screen-pcb.json').exists():export(p,unchanged_sch=src/'out')
 if k not in set('ABDEKN'):other(p)
 else:audit(p)
 print('完成',k,flush=True)
if __name__=='__main__':
 failures=[]
 for k in sys.argv[2:]:
  try:run(Path(sys.argv[1]).resolve()/k)
  except Exception:failures.append(k);traceback.print_exc()
 if failures:raise SystemExit(str(failures))
