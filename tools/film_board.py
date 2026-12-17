"""从原生 PCB 读取焊盘和铜线，用独立三维几何表现器件和叠层。造型仅供演示。"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
import numpy as np,moderngl as gl,subprocess,json,sys,math
ROOT=Path(__file__).resolve().parents[1]
TMP=Path(__import__('os').environ.get('WISH_FILM',ROOT.parent/'studio/film'))
TMP.mkdir(exist_ok=True,parents=True)
def font(n,b=True,mono=False):
 return ImageFont.truetype('C:/Windows/Fonts/'+('consola.ttf' if mono else 'msyhbd.ttc' if b else 'msyh.ttc'),n)
def read(p):return json.loads(p.read_text('utf-8-sig'))
def load(k):
 c=Path(__import__('os').environ.get('WISH_CASES',ROOT/('advanced' if len(k)==3 else 'cases')))/k
 p=next((c/'out/pcb').glob('*.epcb2'))
 dest=TMP/(k+'.json')
 if not dest.exists() or dest.stat().st_mtime<p.stat().st_mtime:
  subprocess.run(['node',ROOT/'tools/epcb_pads.js','--epcb',p,'--out',dest],check=True)
 data=read(dest)['value']
 traces=[]
 for l in p.read_text('utf8').splitlines():
  if l.startswith('{"type":"LINE"'):
   v=json.loads(l.split('||',1)[1].rstrip('|'))
   if v.get('netName'):traces.append(v)
 return data,read(c/'design.json'),traces

def artwork(k,layer=1):
 data,d,tracks=load(k);w,h=[d['board'][i] for i in ['width','height']]
 z=min(2,4000/max(w,h));inner=layer>2
 im=Image.new('RGB',(int(w*z),int(h*z)),('#91613b' if layer%2==0 else '#216468') if inner else '#093d42')
 g=ImageDraw.Draw(im)
 def pt(x,y):return round(x*z),round((h-y)*z)
 def disk(x,y,r,col):
  a,b=pt(x,y);r=int(z*r);g.ellipse((a-r,b-r,a+r,b+r),fill=col)
 if not inner:
  for l in tracks:
   if l['layerId']!=layer:continue
   a=pt(l['startX'],l['startY']);b=pt(l['endX'],l['endY']);sz=max(1,int(z*l['width']))
   col='#4fd4ba' if l['netName'] in ('VBAT','VBUS','OUT') else '#247576'
   g.line([a,b],fill=col,width=sz)
   for x,y in (a,b):
    r=sz//2;g.ellipse((x-r,y-r,x+r,y+r),fill=col)
 for via in data['viaList']:
  x,y=via['x'],via['y'];disk(x,y,via['width']/2,'#c69253');disk(x,y,via['hole']/2,'#01161d')
 for pad in data['pads']:
  x,y=pad['x'],pad['y']
  if layer!=1 and not pad['hole']:continue
  _,a,b,t=pad['pad']
  if round(t)%180:a,b=b,a
  g.rounded_rectangle([*pt(x-a/2,y+b/2),*pt(x+a/2,y-b/2)],max(1,int(min(a,b)*z*.18)),fill='#ffc873')
  if pad['hole']:disk(x,y,13,'#071722')
 if layer==1:
  for ref,(x,y,_) in d['pcb']['place'].items():
   if ref[0] in 'RC':g.text(pt(x,y+50),ref,font=font(int(19*z),mono=True),fill='#effbe8',anchor='mm')
  g.text(pt(68,104),'W I S H B O A R D    /    '+k,font=font(int(42*z)),fill='#d4fff0',anchor='lm')
  g.line([pt(67,51),pt(w-67,51)],fill='#7bf5cd',width=int(3*z))
 return im

VS="""#version 330
in vec3 pos;in vec3 normal;in vec2 uv;in vec3 color;
out vec2 st;out vec3 col;out vec3 norm;out vec3 coord;
uniform float tilt,spin,scale,offset,lift,dy;
void main(){
 float a=cos(spin),b=sin(spin),c=cos(tilt),d=sin(tilt);
 mat3 R=mat3(a,b*c,b*d,-b,a*c,a*d,0.,-d,c);
 vec3 p=R*(pos+vec3(0,0,lift));
 float w=1.-p.z*.235;
 gl_Position=vec4(p.x*scale*.5625+offset*w,p.y*scale+dy*w,-p.z*.27,w);
 st=uv;col=color;norm=R*normal;coord=p;
}"""
FS="""#version 330
in vec2 st;in vec3 col;in vec3 norm;in vec3 coord;out vec4 o;
uniform sampler2D tex;uniform float t;
void main(){
 bool face=col.r<0.;
 vec3 rgb=face?texture(tex,st).rgb:col;
 float metal=face?smoothstep(.35,.8,rgb.r):.45;
 float line=coord.x+.35*coord.y-t;
 float glow=exp(-line*line*3.);
 float spec=pow(max(dot(normalize(norm),normalize(vec3(-.3,.35,1.))),0.),10.);
 rgb=rgb*(.73+.33*max(0.,dot(norm,normalize(vec3(-.5,.4,1.))))+.33*glow);
 float rim=pow(1.-abs(normalize(norm).z),3.);
 float pulse=smoothstep(.58,.92,sin(t*8.));
 if(col.r>.95 && col.b<.25)rgb+=pulse*vec3(.55,.35,.09);
 rgb+=vec3(.08,.27,.32)*rim*glow;
 rgb+=vec3(.6,.88,1.)*(.025+.18*spec+.1*glow)*(metal+.18);
 o=vec4(rgb,1.);
}"""
def mesh(ctx,pr,k,layer):
 data,d,_=load(k);w,h=[d['board'][i] for i in ['width','height']]
 vs=[]
 def quad(points,n,col):
  for j in (0,1,2,2,3,0):vs.append([*points[j],*n,*[(0,1),(1,1),(1,0),(0,0)][j],*col])
 def box(x,y,z,a,b,c,color,top=None):
  x=(2*x-w)/w;y=(2*y-h)/w;z*=2/w;a/=w;b/=w;c*=2/w
  r=[(x-a,y-b,z),(x+a,y-b,z),(x+a,y+b,z),(x-a,y+b,z)]
  u=[(i,j,z+c) for i,j,_ in r]
  quad(u,(0,0,1),top or color)
  quad(r,(0,0,-1),color)
  for j,n in enumerate([(0,-1,0),(1,0,0),(0,1,0),(-1,0,0)]):
   m=(j+1)%4;quad([r[j],r[m],u[m],u[j]],n,color)
 box(w/2,h/2,-12,w,h,12,(.35,.29,.18),(-1,0,0))
 if layer==1:
  for ref,(x,y,ang) in d['pcb']['place'].items():
   if ref.startswith('TP'):continue
   if len(k)==3 or k in 'FGHIJ':
    part=next(i for i in d['parts'] if i['id']==ref)
    pads=[p for p in data['pads'] if p['ref']==ref]
    if ref.startswith('J') and 'TYPE-C' not in str(part['value']):
     n=len(part['pins']);W=78.74*(n-1)+234
     def ph(dx,dy,z,dxs,dys,H,color):
      u=complex(dx,dy)*(1j**(ang/90))
      if ang%180:dxs,dys=dys,dxs
      box(x+u.real,y+u.imag,z,dxs,dys,H,color)
     ivory=(.93,.91,.85)
     ph(0,68,2,W,196,37,ivory)
     ph(0,68,39,W-32,155,2,(.42,.37,.3))
     ph(0,154,39,W,23,207,ivory)
     for sign in [-1,1]:
      ph(sign*(W/2-12),63,39,24,165,207,ivory)
      ph(sign*(W/2-49),-18,39,77,20,187,ivory)
     for i in range(n):
      xx=78.74*(i-(n-1)/2)
      ph(xx,68,42,20,20,153,(.99,.75,.39))
      ph(xx,-69,3,21,100,12,(.8,.84,.84))
     continue
    if ref.startswith('U'):
     key=read(ROOT/'advanced'/k/'choice.json')[ref][1]
     a,b,c={'LQFP48':(276,276,55),'SO8':(154,193,59),'SOT25':(63,115,42),'DGS10':(118,118,38),'PW16':(173,197,40),'DBV6':(63,115,42)}[key]
     box(x,y,4,a,b,c,(.075,.105,.13))
     for pad in pads:
      px,py=pad['x'],pad['y']
      pw,phh=pad['pad'][1:3]
      box(px,py,1,pw*.78,phh*.78,10,(.69,.73,.77))
      if pad['num']=='1':box(x+(-1 if px<x else 1)*(a*.5-14),y+(-1 if py<y else 1)*(b*.5-14),c+4,9,9,2,(.85,.85,.72))
     continue
    if ref.startswith('Y'):
     box(x,y,2,197,126,39,(.13,.16,.19));box(x,y,41,184,116,6,(.71,.74,.76));continue
    if part['value']=='0.10R 1%':
     box(x,y,2,63,126,20,(.16,.18,.18));continue
   if ref=='J2':
    # 按 PH 立式插座的座体、固定片和中心距分别造型。
    shell=(.91,.88,.78);tin=(.76,.8,.81)
    box(x,y+69,2,313,197,40,shell)
    box(x,y+156,42,310,22,217,shell)
    box(x,y+68,42,250,138,2,(.28,.23,.17))
    for sign in (-1,1):
     box(x+sign*144,y+69,42,24,176,217,shell)
     box(x+sign*96,y-20,42,81,17,178,shell)
     box(x+sign*39.37,y+68,44,19,19,157,(.99,.7,.31))
     box(x+sign*39.37,y-71,3,21,96,14,tin)
     box(x+sign*149,y+69,3,26,102,16,tin)
    continue
   a,b,c,rgb={'R':(51,29,16,(.075,.11,.15)),'C':(49,28,27,(.67,.43,.23)),'U':(188,148,56,(.09,.12,.15)),'Q':(67,99,35,(.09,.11,.13)),'J':(335,258,101,(.57,.63,.68)) if ref=='J1' else (201,144,156,(.9,.85,.71)),'D':(53,30,19,(.98,.69,.22))}[ref[0]]
   if ang%180:a,b=b,a
   box(x,y,2,a,b,c,rgb)
   if ref[0]=='U':
    for pad in data['pads']:
     if pad['ref']!=ref or str(pad['num'])=='9':continue
     px,py=pad['x'],pad['y']
     box(px,py,1,21,38,14,(.64,.68,.73))
    box(x-60,y+46,c+2,13,13,2,(.9,.84,.68))
   if ref=='J1':box(x,y+130,22,271,8,59,(.033,.048,.048))

 buf=ctx.buffer(np.array(vs,'f4').tobytes())
 vao=ctx.vertex_array(pr,[(buf,'3f 3f 2f 3f','pos','normal','uv','color')])
 im=artwork(k,layer)
 tex=ctx.texture(im.size,3,im.tobytes(),alignment=1);tex.build_mipmaps()
 return vao,tex
class Engine:
 def __init__(self,k='A',size=(1920,1080)):
  ctx=self.ctx=gl.create_standalone_context()
  self.p=ctx.program(vertex_shader=VS,fragment_shader=FS)
  self.m=[mesh(ctx,self.p,k,l) for l in ([1]+list(range(3,load(k)[1]['board']['layers']+1))+[2] if k in ('E','B62') else [1])]
  self.fb=ctx.simple_framebuffer(size,components=4);self.fb.use();ctx.enable(gl.DEPTH_TEST)
 def shot(self,tilt,spin,scale,offset,dy,lift,t):
  self.fb.clear(0,0,0,0)
  for j,(vao,tex) in enumerate(self.m):
   for key,val in dict(tilt=tilt,spin=spin,scale=scale,offset=offset,dy=dy,lift=(2.5-j)*lift,t=t).items():self.p[key].value=val
   tex.use();vao.render()
  return Image.frombytes('RGBA',self.fb.size,self.fb.read(components=4)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
if __name__=='__main__':
 for k in ['A','E']:
  e=Engine(k)
  m=e.shot(-.86,.24,1.01,.30,.04,.225 if k=='E' else 0,.55)
  m.thumbnail((800,450));m.save(TMP/(k+'.png'))
