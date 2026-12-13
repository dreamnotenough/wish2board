"""读取交付电路的阻容标称值和网络做线性节点分析，不替代实物或晶体管模型。"""
from pathlib import Path
import json,math,itertools
ROOT=Path(__file__).resolve().parents[1]
def parts(k):
 return json.loads((ROOT/'cases'/k/'design.json').read_text('utf8'))['parts']
def num(v):
 for suffix,m in [('nF',1e-9),('uF',1e-6),('k',1e3),('M',1e6),('R',1)]:
  if v.endswith(suffix):return float(v[:-len(suffix)])*m
 return float(v)
def solve(k,sources,f=0,external=(),current=None):
 fixed={'GND':0,**sources}
 branches=[(a,b,1/r) for a,b,r in external]
 for p in parts(k):
  if p['id'][0] not in 'RC':continue
  v=num(p['value']);a,b=p['pins']['1'],p['pins']['2']
  y=1/v if p['id'].startswith('R') else 2j*math.pi*f*v
  if y:branches.append((a,b,y))
 unknown=sorted({n for a,b,y in branches for n in (a,b)}-fixed.keys())
 rows=[]
 for n in unknown:
  row=[0j]*len(unknown)+[(current or {}).get(n,0)]
  for a,b,y in branches:
   if n not in (a,b):continue
   other=a if n==b else b
   row[unknown.index(n)]+=y
   if other in fixed:row[-1]+=fixed[other]*y
   else:row[unknown.index(other)]-=y
  rows.append(row)
 for j in range(len(rows)):
  pivot=max(range(j,len(rows)),key=lambda i:abs(rows[i][j]))
  rows[j],rows[pivot]=rows[pivot],rows[j]
  rows[j]=[a/rows[j][j] for a in rows[j]]
  for i in range(len(rows)):
   if i!=j:rows[i]=[a-rows[i][j]*b for a,b in zip(rows[i],rows[j])]
 return {**fixed,**{n:rows[j][-1] for j,n in enumerate(unknown)}}
def check():
 log=['# 标称电路计算','','按 design.json 的引脚与阻容值进行复数节点分析。假设理想电源、高阻测量及理想开关，直流下电容开路。下表增益为输出与输入的幅值比，未计入寄生参数、容差及温漂。','','| 样板 | 20 Hz | 1 kHz | 20 kHz |','|---|---:|---:|---:|']
 for k in 'FGHIJO':
  g=[abs(solve(k,{'IN':1} if k!='O' else {'LEFT':1,'RIGHT':0},f)['OUT' if k!='O' else 'SUM']) for f in [20,1000,20000]]
  log.append('| '+k+' | '+' | '.join(f'{v:.5f}' for v in g)+' |')
  if k in 'FI':assert g[0]>g[1]>g[2]
  if k in 'GJ':assert g[0]<g[1]<g[2]
  if k=='H':assert g[1]>max(g[0],g[2])
  if k=='O':assert .47<g[1]<.49
 assert abs(solve('I',{'IN':5})['OUT']-3)<1e-8
 for code in range(16):
  out=solve('S',{f'D{j}':3.3*((code>>j)&1) for j in range(4)})['SUM']
  assert abs(out-code*.22)<1e-9
 for r in (10000,5000):
  o=solve('T',{'VREF':3.3},external=[('OUT1','GND',r)])
  assert abs(o['OUT1']-3.3*r/(r+10000))<1e-9 and abs(o['OUT2']-1.65)<1e-9
 for j,v in enumerate([.3,1.0551,2.2],1):
  o=solve('X',{f'K{j}':0,'V':3.3},external=[('SUM','V',10000)])
  assert abs(o['SUM']-v)<.001
 for ma in (4,12,20):
  o=solve('Z',{},current={'LOOP1':ma/1000,'LOOP2':ma/1000})
  assert all(abs(o[n]-.1*ma)<1e-9 for n in ['OUT1','OUT2'])
 log.extend(['','- I 的 5 V 输入对应 3 V。S 的 16 种输入码均符合每级 0.22 V。','- T 的外接电阻从 10 kΩ 换成 5 kΩ 时，测量支路从 1.65 V 降到 1.10 V，参考支路保持 1.65 V。','- X 外接 10 kΩ 上拉后，三个单键电压依次为 0.30、1.06、2.20 V。','- Z 两路输入 4、12、20 mA 时分别得到 0.4、1.2、2 V。每只 100 Ω 电阻在 20 mA 时耗散 40 mW，仍需核对实际规格和降额。'])
 for k in ('AA','AB'):
  for a,b in itertools.product([0,5],repeat=2):
   o=solve(k,{'V5':5,'IN1':a,'IN2':b})
   paths={'GND'}
   for _ in range(2):
    for p in parts(k):
     if p['id'].startswith('Q'):
      g,s,d=[p['pins'][str(i)] for i in (1,2,3)]
      if s in paths and o[g].real>4.5:paths.add(d)
   assert ('OUT' in paths)==bool((a or b) if k=='AA' else (a and b))
 log.append('- AA、AB 按导通路径检查各四种输入组合，对应或非、与非。实际栅极门限、上升沿和漏电流需单独验证。')
 (ROOT/'docs/calculations.md').write_text('\n'.join(log)+'\n','utf8')
 print('标称节点分析与开关路径检查通过')
if __name__=='__main__':check()
