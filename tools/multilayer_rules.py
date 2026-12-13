"""从本机客户端的多层能力配置读入间距矩阵、线宽、过孔内外径，并保留原始配置供回读核对。"""
import sys,shutil,json,copy
from pathlib import Path
from timer_audit import read,need,audit
from legacy_planes import export
from device_values import records
from timer_prepare import encode
def apply_rules(path,template):
 cfg=template['config']
 mm=lambda x:round(x/.0254,4)
 rows=records(path)
 lines=[];t=max(h.get('ticket',0) for h,b,l in rows)
 seen=[]
 for h,b,l in rows:
  if h.get('type')=='RULE_TEMPLATE':
   b['name']=template['name'];l=encode(h)+'||'+encode(b)+'|'
  if h.get('type')=='RULE':
   _,cat,key=json.loads(h['id'])
   if cat in ('SAFE','TRACK','RADIUS'):
    keys=[key]
    if key=='copperThickness2oz':keys.append('copperThicknessInner0.5oz' if cat=='SAFE' else 'copperThickness0.5oz')
    for code in keys:
     hdr=h.copy();body=copy.deepcopy(b)
     if code!=key:
      t+=1;hdr.update(id=encode(['RULE',cat,code]),ticket=t)
     ctx=body['ruleContext']
     if cat=='SAFE':
      rule=cfg['Spacing']['Safe Spacing'][code]
      ctx['safeSpacing'][0]['content']=[[mm(v) for v in row] for row in rule['table']]
     elif cat=='TRACK':
      rule=cfg['Physics']['Track'][code]
      for field,tag in [('stroMin','Min'),('stroDef','Default'),('stroMax','Max')]:
       ctx['track']['content'][0][field]=mm(rule['form']['strokeWidth'+tag])
     else:
      rule=cfg['Physics']['Via Size'][code]
      for tag,suffix in [('min','Min'),('def','Default'),('max','Max')]:
       for dest,src in [('Radius','Outer'),('Inner','Inner')]:
        ctx[tag+dest]=mm(rule['form']['via'+src+'diameter'+suffix]/2)
     body['ruleState']='DEFAULT' if rule.get('isSetDefault',True) else 'NORMAL'
     lines.append(encode(hdr)+'||'+encode(body)+'|');seen.append((cat,code))
    continue
  lines.append(l)
 need(len(seen)==7,'规则结构不匹配')
 path.write_text('\n'.join(lines)+'\n','utf8')
if __name__=='__main__':
 for k in sys.argv[3:]:
  a=Path(sys.argv[1]).resolve()/k;p=Path(sys.argv[2]).resolve()/k
  p.mkdir(parents=True,exist_ok=True)
  shutil.copy2(a/'design.json',p)
  shutil.copytree(a/'out',p/'out')
  template=read(a/'export.json')['value']['review']['expected']
  apply_rules(p/'out/pcb/PCB1.epcb2',template)
  export(p)
  report=read(p/'export.json')['value']['review']
  print(k,report['rule'],report['passed'],flush=True)
  need(report['rule']==template['name'],'模板未被客户端采用')
  audit(p)
