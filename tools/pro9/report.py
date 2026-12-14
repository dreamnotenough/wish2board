"""在仓库内读取各板的实际输出，更新引脚、装配和提示清单。"""
from assembly import *
import csv
def main():
 fab=REPO/'docs/fab';allinfo=read(REPO/'advanced/assembly.json')
 entries=[];warn=[];sch=[];holes=[];total=[];index=0
 for root in boards(None):
  k=root.name;out=root/'out';p=out/'pcb/PCB1.epcb2';info=allinfo[k]
  exp=read(out/'export.json')['value'];d=read(root/'design.json')
  assert exp['review']['passed'] and exp['review']['count']==d['board']['layers']
  assert 'netcheck: OK' in (out/'netcheck.txt').read_text('utf8')
  for row in exp['schRules']:
   assert row['type']=='warn'
   sch.append([k,row['rule'],' '.join(str(a.get('name','')) for a in row.get('primitives',[])),'网格吸附，移动时检查连接' if row['rule']=='NETOBJECTONGRID' else '物料按原厂型号、引脚和外形复核'])
  parts={a['id']:a for a in d['parts']}
  net=read(root/'choice.json') if k in PROFILES else {}
  with tempfile.TemporaryDirectory() as temp:
   f=Path(temp)/'pads.json'
   subprocess.run(['node',HERE.parent/'epcb_pads.js','--epcb',p,'--out',f],stdout=subprocess.DEVNULL,check=True)
   pads=read(f)['value']['pads']
   drc=subprocess.run(['node',SK/'drc.js','--dir',out,'--clearance','6'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8',check=False).stdout
  assert '(0 error(s)' in drc,(k,drc[:160])
  nc=[]
  for pad in pads:
   if not pad['net']:
    r,j=pad['ref'],pad['num']
    assert j in ['MP1','MP2'] or parts[r]['pins'].get(j)=='NC',(k,r,j)
    nc.append(r+'.'+j)
  errors=[l for l in drc.splitlines() if l.startswith('warn ')]
  for e in errors:
   assert 'D007' in e or 'D010' in e,e
   index+=1;nog='D007' in e
   warn.append([index,k,e,'核对空脚与机械片' if nog else '槽孔用实际长短轴验算，保留原工具提示',', '.join(nc) if nog else '',hashlib.sha256(p.read_bytes()).hexdigest()])
  for r,item in parts.items():
   if not r.startswith('J'):continue
   x,y,ang=d['pcb']['place'][r]
   code=net[r][2] if r in net else 'C5188452' if item['value']==MX else 'C492403' if item['value']==HDR else 'C160352' if 'PH-SM4' in item.get('ic','') else item.get('ic',item.get('value',''))
   pins=item['pins'];entries.append([k,len(parts),info['pairs'],info['minimum_mm'],' / '.join(info['nearest']),r,code,ang,round(x*.0254,4),round(y*.0254,4),pins.get('1',''),pins.get('2',''),' '.join(j+'='+n for j,n in pins.items())])
   for pad in pads:
    if pad['ref']==r and pad['hole']:
     mx=code=='C5188452';hd=code=='C492403'
     if mx or hd:holes.append([k,r,pad['num'],code,round(pad['x']*.0254,5),round(pad['y']*.0254,5),'金属化圆孔',1.30 if mx else 1.10,1.30 if mx else 1.10,.25 if mx else .30,1])
     elif k in PROFILES:
      length=1.4 if str(pad['num']) in ('2','3') else 1.7
      holes.append([k,r,pad['num'],code,round(pad['x']*.0254,5),round(pad['y']*.0254,5),'金属化槽',.6,length,.2597,round(length/.6,3)])
  total.append([k,d['name'],d['board']['layers'],len(parts),info['pairs'],info['minimum_mm'],'/'.join(info['nearest']),0,len(errors),len(exp['schRules']),'通过'])
 def save(name,rows):
  with (fab/name).open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(rows)
 with (fab/'connectors.csv').open(encoding='utf-8-sig') as f:old=list(csv.reader(f))
 save('connectors.csv',[r for r in old if r[0] not in [*PROFILES,*KEYS]]+holes)
 save('placement.csv',[['板号','器件数','器件对数','最小包络间距 mm','最近两件','连接器位号','料号','角度','原点 X mm','原点 Y mm','1 脚','2 脚','全引脚网络']]+entries)
 save('warnings.csv',[['序号','工程','原始警告','独立复核','明确悬空的焊盘','PCB 文件 SHA256']]+warn)
 save('schematic.csv',[['工程','规则','对象','核对内容']]+sch)
 save('boards.csv',[['板号','工程','层数','器件数','器件对数','最小间距 mm','最近两件','6 mil 错误','本地警告','原理图提示','网表']]+total)
 print(len(total),len(warn),len(sch),len(holes))
if __name__=='__main__':main()
