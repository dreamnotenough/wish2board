"""从实际旋转后的焊盘生成布线，遇到阻塞时提高未接通分支优先级。"""
from design import *
import ctypes as ct, numpy as np
from collections import defaultdict
import math
def route(root,dll):
 fn=ct.CDLL(str(dll.resolve())).route
 d=ct.c_double;i=ct.c_int
 fn.argtypes=[i]*9+[d,ct.POINTER(d),i,ct.POINTER(i),i,i];fn.restype=i
 buf=(i*15000)()
 w=read(root/'design.json')['board']['width'];h=2350;step=4;col=w//step+1;N=col*(h//step+1)
 a=read(root/'pads.json')['value']['pads']
 groups=defaultdict(list);obs=[]
 for p in a:
  x,y=p['x'],p['y'];dx,dy=[v/2 for v in p['pad'][1:3]]
  if p['ref']=='J1' and p['num'] in ('A1B12','B1A12','B4A9','A4B9'):dx,dy=11.82,25.61
  n=p['net']
  obs.append((n,[0,3 if p['layer']==12 else 1,x-dx,y-dy,x+dx,y+dy,0]))
  if n and n!='NC':groups[n].append((round(x/step),round(y/step),0))
 for x in [305-mm(2.89),305+mm(2.89)]:
  y=(2287.405+2122.845)/2-mm(1.59)
  obs.append(('',[2,3,x,y,x,y,15]))
 edges=[];groups_all={k:set(p) for k,p in groups.items()}
 for n,p in sorted(groups.items()):
  tree=[p.pop(0)]
  while p:
   dist,s,t=min((math.dist(s,t),s,t) for s in p for t in tree)
   p.remove(s);tree.append(s)
   edges.append((dist-500*(n in ['HSE','OSC','CC1','CC2','SHP','SHM','CAN_H','CAN_L']),n,s,t))
 # 两条测量线分别从分流器焊盘引出，防止端子主电流经过检测输入端。
 for n in ('SHP','SHM'):
  if n not in groups_all:continue
  points={p['ref']:(round(p['x']/step),round(p['y']/step),0) for p in a if p['net']==n}
  edges=[e for e in edges if e[1]!=n]
  for idx,ref in enumerate(('J4','U3')):
   edges.append((-900+idx,n,points[ref],points['R10']))
 edges.sort()
 def run(s,t,width):
  c=fn(w,h,step,*s,*t,width,ar.ctypes.data_as(ct.POINTER(d)),len(ar),buf,len(buf),500)
  if c<0 and c!=-1:raise ValueError(c)
  if c<=0:return []
  return [(p%col,(p%N)//col,p//N) for p in buf[:c]]
 for attempt in range(30):
  objects=obs.copy();lines=[];errors=[];nodes=defaultdict(list)
  for edge in edges:
   _,n,s,t=edge
   ar=np.array([o+[float(net==n)] for net,o in objects],dtype='d')
   def closest(p,q):
    return min([p]+nodes[p,n],key=lambda a:math.dist(a,q)+a[2]*35)
   u=closest(s,t);v=closest(t,u)
   if n in ('SHP','SHM'):u,v=s,t
   goal=16 if n in ('VBUS','SHP','SHM') else 12 if n in ('GND','V33','CAN_H','CAN_L') else 8
   for width in dict.fromkeys([goal,8]):
    path=run(u,v,width)
    if path:break
   if not path:
    errors.append(edge);continue
   pool=nodes[s,n]+nodes[t,n]+path[::5]+[s,t]
   for p in pool:
    if p in groups_all[n]:nodes[p,n]=pool
   start=path[0]
   for j,end in enumerate(path[1:],1):
    if j+1<len(path) and all(2*b==a+c for a,b,c in zip(path[j-1],end,path[j+1])):continue
    x,y,z=start;X,Y,Z=end
    item=[1,1<<z,x*step,y*step,X*step,Y*step,width/2] if z==Z else [2,3,x*step,y*step,x*step,y*step,13]
    objects.append((n,item));lines.append([n,*item]);start=end
  print(root.name,attempt,len(lines),sum(t[1]==2 for t in lines),len(errors),errors[:3],flush=True)
  if not errors:
   write(root/'routes.json',lines);return
  edges=errors+[e for e in edges if e not in errors]
 raise RuntimeError(errors)
if __name__=='__main__':route(Path(sys.argv[1]),Path(sys.argv[2]))
