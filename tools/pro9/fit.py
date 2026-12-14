from design import *
import itertools
def ext(b,ref):
 p=b.d['pcb']['place'][ref];x,y,rot=p
 tag=b.bom[ref][1]
 if tag.startswith('PH'):w,h=(int(tag[2])-1+3.23)/.0254,170
 elif tag in PKG:
  w=max(abs(i[1])+i[3]/2 for i in PKG[tag]);h=max(abs(i[2])+i[4]/2 for i in PKG[tag])
  w,h=max(w+1,100 if tag=="ASFL1" else 0),max(h,{'SO8':99,'DGS10':61,'PW16':100,'SOT25':60,'DBV6':60,'ASFL1':66}.get(tag,0))
 else:w,h={'USB-C':(199,148),'LQFP48':(200,200),'C0603':(58,33),'R0603':(58,33),'LED0603':(57,35)}[tag]
 if rot%180:w,h=h,w
 return x,y,w,h
def gap(a,b):
 x,y,w,h=a;X,Y,W,H=b
 return max(abs(x-X)-w-W,abs(y-Y)-h-H)
if __name__=='__main__':
 for k in PROFILES:
  b=Board(k);a={r:ext(b,r) for r in b.bom}
  print(k,[(r,s,round(gap(a[r],a[s]),1)) for r,s in itertools.combinations(a,2) if gap(a[r],a[s])<15])
