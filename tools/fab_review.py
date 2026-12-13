"""按嘉立创 1 oz 能力表复核工程和实际交付的钻孔、铜层。依赖 shapely 2。"""
from pathlib import Path
import math,re,json,csv,subprocess,sys,zipfile,tempfile,hashlib
from shapely import Point,LineString,Polygon,box
from assembly_review import check_assembly
from device_values import records
from timer_audit import SK,read,need
from review_v2 import KEYS,ROOT

def holes(text):
 tools={};diam=None
 for line in text.splitlines():
  m=re.fullmatch(r'(T\d+)C([\d.]+)',line)
  if m:tools[m[1]]=float(m[2])
  if line in tools:diam=tools[line]
  if line.startswith('X'):
   pts=[(float(x),float(y)) for x,y in re.findall(r'X([-\d.]+)Y([-\d.]+)',line)]
   need(len(pts)==1 or len(pts)==2 and 'G85' in line,line)
   yield (LineString(pts) if len(pts)>1 else Point(*pts[0])),diam

def copper_margin(text,foreign):
 # 区域使用绝对 4.5 格式。补计描边半宽和多段圆弧，焊盘闪光另算。
 need('%FSLAX45Y45*%' in text and '%MOMM*%' in text and '%LPC' not in text,'不支持此光绘格式')
 aps={a:float(b)/2 for a,b in re.findall(r'%ADD(\d+)C,([.\d]+)\*%',text)}
 shapes=[];region=None;ap=None;last=None
 for s in text.splitlines():
  if s=='G36*':region=[];continue
  if s=='G37*':
   shapes.append(Polygon(region).buffer(0));region=None;continue
  m=re.fullmatch(r'(?:G54)?D(\d+)\*',s)
  if m:ap=m[1];continue
  if 'D03*' in s:continue
  m=re.fullmatch(r'(G0[123])?X(-?\d+)Y(-?\d+)(?:I(-?\d+)J(-?\d+))?D0([12])\*',s)
  if not m:
   need('D01*' not in s and 'D02*' not in s,s);continue
  p=complex(int(m[2]),int(m[3]))/1e5
  if m[6]=='2':
   if region is not None:need(not region,'多轮廓区域需拆分');region.append((p.real,p.imag))
   last=p;continue
  pts=[last]
  if m[4]:
   c=last+complex(int(m[4]),int(m[5]))/1e5
   phase=lambda z:math.atan2(z.imag,z.real)
   a=phase(last-c);d=(phase(p-c)-a)%(2*math.pi)
   if m[1]=='G02':d-=2*math.pi
   n=max(2,math.ceil(abs(d)*max(32,math.sqrt(abs(last-c)/.002))))
   pts+=[c+abs(last-c)*complex(math.cos(a+d*i/n),math.sin(a+d*i/n)) for i in range(1,n)]
  pts.append(p);xy=[(z.real,z.imag) for z in pts];last=p
  if region is not None:region.extend(xy[1:])
  else:shapes.append(LineString(xy).buffer(aps[ap],quad_segs=24))
 need(shapes and foreign,'缺少铜区或异网孔')
 from shapely import union_all
 copper=union_all(shapes)
 return min(copper.distance(x) for x in foreign)-.002

def review(k,case,tmp):
 out=case/'out';d=read(case/'design.json');layers=d['board']['layers']
 path=next((out/'pcb').glob('*.epcb2'))
 sch=next((out/'sch').rglob('*.esch2'))
 target=tmp/(k+'.json')
 def node(script,*a):
  r=subprocess.run(['node',script,*map(str,a)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8')
  return r.stdout
 node(ROOT/'tools/epcb_pads.js','--epcb',path,'--out',target)
 geo=read(target)['value']
 proof=node(SK/'netcheck.js','--dir',out,'--design',case/'design.json')
 need('netcheck: OK' in proof,proof[-300:])
 raw=node(SK/'drc.js','--dir',out,'--clearance',6)
 need('(0 error(s)' in raw,raw[-300:])
 pads=geo['pads'];vias=geo['viaList']
 mech=sorted(p['ref']+'.'+p['num'] for p in pads if not p['net'] and p['num'] in ('MP1','MP2'))
 nc=sorted(p['ref']+'.'+p['num'] for p in pads if not p['net'] and p['num'] not in ('MP1','MP2'))
 expect=sorted(p['id']+'.'+a for p in d['parts'] for a,n in p['pins'].items() if n=='NC')
 marks=sum(h.get('type')=='ATTR' and b.get('key')=='NO_CONNECT' and b.get('value')=='yes' for h,b,_ in records(sch))
 need(nc==expect and marks==len(nc),str((k,marks,nc,expect)))
 # 仅接受已经核对用途的空脚，未知引脚必须重新评审。
 approved=set()
 if k in set('ABDEKNLMR'):
  approved={'J1.A8','J1.B8'}
  if k not in 'KN':approved.update({'J1.A6','J1.A7','J1.B6','J1.B7'})
  if k in set('ABDEKN'):approved.update({'U2.6','U2.7'})
 if k in ('Q','AF'):
  approved={'U1.'+str(j) for j in [3,4,*range(10,20),21,22,*range(25,30),32,33,*range(38,44),45,46]}
 if k=='AF':approved.difference_update({'U1.42','U1.43'})
 need(approved==set(nc),k+' 存在未核准的空脚差异')
 review_data=read(out/'export.json')['value']['review']
 need(review_data['passed'] and review_data['count']==layers,'客户端未通过')
 if layers>2:
  need(review_data['rule']==review_data['wanted'] and 'Multiple Layers' in review_data['rule'],'实际多层规则不符')
  conf=review_data['expected']['config']
  # 按导出客户端参数回读保存后的原生规则，拒绝仅改模板名。
  rr={tuple(json.loads(h['id'])[1:]):b['ruleContext'] for h,b,_ in records(path) if h.get('type')=='RULE'}
  for tag,table in conf['Spacing']['Safe Spacing'].items():
   values=rr['SAFE',tag]['safeSpacing'][0]['content']
   need([[round(x*.0254,4) for x in row] for row in values]==table['table'],'间距规则回读不一致')
  for tag,table in conf['Physics']['Track'].items():
   v=rr['TRACK',tag]['track']['content'][0]
   for f,g in [('Min','Min'),('Def','Default'),('Max','Max')]:
    need(abs(v['stro'+f]*.0254-table['form']['strokeWidth'+g])<.0001,'线宽规则回读不符')
  for field,tag in [('Radius','Outer'),('Inner','Inner')]:
   for f,g in [('min','Min'),('def','Default'),('max','Max')]:
    need(abs(rr['RADIUS','viaSize'][f+field]*.0508-conf['Physics']['Via Size']['viaSize']['form']['via'+tag+'diameter'+g])<.0001,'孔规则回读不符')
 checks=[];problems=[]
 def check(key,x,lim):
  checks.append([key,round(x,5),lim])
  if x<lim-.00005:problems.append(key)
 z=zipfile.ZipFile(next((out/'manufacture').glob('*gerber.zip')))
 raw_export=read(out/'export.json')['value']
 need('schRules' in raw_export and all(item.get('type')=='warn' for item in raw_export['schRules']),'原理图客户端检查失败')
 assembly=check_assembly(out,path,d,pads,vias,z)
 need(len(mech)==2*len(assembly['connectors']),'固定片数量异常')
 cut=list(holes(z.read('Drill_PTH_Through.DRL').decode()))
 plug=[p for p in pads if p['hole']]
 need(len(cut)==len(vias)+len(plug),str((len(cut),len(vias),len(plug))))
 scale=.0254
 xy=lambda p:Point(p['x']*scale,p['y']*scale)
 bounds=box(0,0,d['board']['width']*scale,d['board']['height']*scale)
 def edge(shape):
  return shape.distance(bounds.boundary) if bounds.covers(shape) else -1
 copper=[];thermals=[];rings={};mounts=[];ph=[];vh=[];slotmeta=[]
 for p in pads:
  x,y=xy(p).coords[0];_,w,h,_=p['pad'];w*=scale/2;h*=scale/2
  shape=box(x-w,y-h,x+w,y+h);copper.append(shape)
  if not p['hole']:continue
  a,b=min(cut,key=lambda it:xy(p).distance(it[0].centroid))
  cut.remove((a,b))
  need(xy(p).distance(a.centroid)<.003 and abs(a.length+b-p['hole']*scale)<.003,'孔与焊盘不符')
  ph.append(a.buffer(b/2))
  key=p['ref']+'.'+p['num']
  if p['hole']:
   usb=a.length>0
   if usb:
    need(p['ref']=='J1' and p['num'] in ('1','2','3','4') and abs(b-.6)<.001,'固定槽宽或位号')
    need(h>w and abs(a.bounds[0]-a.bounds[2])<.001,'槽孔方向')
    need(abs(a.length+b-(1.4 if p['num'] in ('2','3') else 1.7))<.001,'槽长不符')
   else:need(abs(b-1)<.001,'XH 针孔直径不符')
   actual=[]
   for layer in ['TopLayer.GTL','BottomLayer.GBL']:
    ger=z.read('Gerber_'+layer).decode()
    ids={m[1]:(float(m[2]),float(m[3])) for m in re.finditer(r'%ADD(\d+)'+('O' if usb else 'R')+r',([.\d]+)X([.\d]+)\*%',ger)}
    ap=None
    for line in ger.splitlines():
     sel=re.fullmatch(r'(?:G54)?D(\d+)\*',line)
     if sel:ap=sel[1]
     flash=re.search(r'X(-?\d+)Y(-?\d+)D03',line)
     if ap in ids and flash:
      cx,cy=int(flash[1])/1e5,int(flash[2])/1e5
      if math.hypot(cx-x,cy-y)<.003:
       width,height=ids[ap]
       need(abs(width-2*w)<.002 and abs(height-2*h)<.002,'光圈尺寸不符')
       delta=(height-width)/2
       shape=LineString([(cx,cy-delta),(cx,cy+delta)]).buffer(width/2,quad_segs=128) if usb else box(cx-w,cy-h,cx+w,cy+h)
       actual.append(a.distance(shape.boundary)-b/2-.0001)
       break
   need(len(actual)==2,'上下层槽孔焊盘闪光缺失')
   rings[key]=round(min(actual),5)
   need(shape.contains(a),'孔超出铜面')
   mounts.append(dict(ref=p['ref'],pin=p['num'],x=round(a.centroid.x,5),y=round(a.centroid.y,5),diameter=b,length=round(a.length+b,5),ring=rings[key],type='HRO' if usb else 'XH'))
  if a.length:slotmeta.append((b,b+a.length))
  thermals.append((p['net'],shape))
 for ref in sorted({m['ref'] for m in mounts}):
  g=[m for m in mounts if m['ref']==ref]
  xx=[m['x'] for m in g];yy=[m['y'] for m in g]
  x=sum(xx)/len(xx);y=sum(yy)/len(yy)
  if g[0]['type']=='XH':
   need(len(g)==2 and abs(math.hypot(xx[0]-xx[1],yy[0]-yy[1])-2.5)<.002,'XH 孔距')
   w,h=(3.7,3.4) if abs(yy[0]-yy[1])<.01 else (3.4,3.7)
   shell=box(x-w,y-h,x+w,y+h)
   need(bounds.covers(shell),ref+' 座体越界')
  else:
   need(len(g)==4 and all(abs(abs(m['x']-x)-4.325)<.003 and abs(abs(m['y']-y)-2.09)<.003 for m in g),'固定槽中心距错误')
   pegs=list(holes(z.read('Drill_NPTH_Through.DRL').decode()))
   need(len(pegs)==2 and all(abs(dia-.6)<.001 and abs(abs(pt.x-x)-2.89)<.05 and abs(pt.y-y+1.59)<.05 for pt,dia in pegs),'定位孔不符')
   shell=box(x-4.47,y-3.675,x+4.47,y+3.675)
  for pad in pads:
   if pad['ref']==ref:continue
   px,py=xy(pad).coords[0];pw,phh=pad['pad'][1]*.0127,pad['pad'][2]*.0127
   need(not shell.intersects(box(px-pw,py-phh,px+pw,py+phh)),ref+' 外廓触碰 '+pad['id'])
 if rings:check('插件焊环',min(rings.values()),.25 if layers==2 else .20)
 if slotmeta:check('最小槽长宽比',min(y/x for x,y in slotmeta),2)
 if slotmeta:
  check('槽宽',min(x for x,y in slotmeta),.5 if layers==2 else .35)
  check('槽长',min(y for x,y in slotmeta),1 if layers==2 else .7)
 if len(ph)>1:check('插件孔间距',min(a.distance(b) for i,a in enumerate(ph) for b in ph[:i]),.45)
 for v in vias:
  a,b=min(cut,key=lambda it:xy(v).distance(it[0]))
  cut.remove((a,b));need(not a.length and xy(v).distance(a)<.002 and abs(v['hole']*scale-b)<.002,'过孔钻径或位置异常')
  vh.append(a.buffer(b/2))
  shape=xy(v).buffer(v['width']*scale/2);copper.append(shape);thermals.append((v['net'],shape))
 if vias:
  check('过孔内径',min(v['hole'] for v in vias)*scale,.15)
  check('过孔外径',min(v['width'] for v in vias)*scale,.25)
  check('过孔内外径差',min(v['width']-v['hole'] for v in vias)*scale,.1)
 if len(vh)>1:check('过孔间距',min(a.distance(b) for i,a in enumerate(vh) for b in vh[:i])-.0004,.2)
 if vh and ph:check('过孔与插件孔间距',min(a.distance(b) for a in vh for b in ph)-.0004,.2)
 tracks=[b for h,b,_ in records(path) if h.get('type')=='LINE' and b.get('netName') and b['layerId'] in (1,2)]
 check('线宽',min(t['width'] for t in tracks)*scale,.1 if layers==2 else .09)
 for v in tracks:
  copper.append(LineString([(v[i+'X']*scale,v[i+'Y']*scale) for i in ('start','end')]).buffer(v['width']*scale/2))
 check('走线焊盘至板边',min(map(edge,copper)),.2)
 for j in range(1,layers-1):
  n='GND' if j%2 else 'VBAT'
  txt=z.read(f'Gerber_InnerLayer{j}.G{j}').decode()
  check(f'内层{j} {n} 至异网孔铜',copper_margin(txt,[shape for net,shape in thermals if net!=n]),.09)
 alerts=[]
 for warn in re.findall('^warn .*',raw,re.M):
  m=re.search(r'D010: pad (J1\.[1234]) ',warn)
  if m and m[1] in rings:result=f'{m[1]} 实测图形下界 {rings[m[1]]} mm'
  elif 'D007:' in warn and (nc or mech):
   need(f'{len(nc)+len(mech)} pad(s)' in warn,'悬空数不符')
   result=f'原理图明确悬空 {len(nc)} 脚，独立机械固定片 {len(mech)} 个'
  else:raise ValueError(warn)
  alerts.append([warn,result])
 return dict(case=k,layers=layers,client_rule=review_data['rule'],pins=len(pads),nc=nc,mechanical=mech,assembly=assembly,marked=marks,checks=checks,alerts=alerts,issues=problems,mounts=mounts,slots=len(slotmeta),short_slots=sum(y<2*x for x,y in slotmeta),sha256=hashlib.sha256(path.read_bytes()).hexdigest())
if __name__=='__main__':
 import traceback
 failed=False
 folder=Path(sys.argv[1]);folder.mkdir(exist_ok=True,parents=True)
 with tempfile.TemporaryDirectory() as tmp:
  for k in sys.argv[2:] or KEYS:
   case=ROOT/'cases'/k
   try:
    rep=review(k,case,Path(tmp))
    (folder/(k+'.json')).write_text(json.dumps(rep,ensure_ascii=False,indent=1),'utf8')
    print(k,rep['issues'],flush=True)
   except Exception:print('失败',k,flush=True);traceback.print_exc();failed=True
   else:failed=failed or bool(rep['issues'])
 if failed:raise SystemExit(1)
