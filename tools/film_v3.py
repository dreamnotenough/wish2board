"""按音频时长逐帧编排。原生录屏和设计截图不重绘操作界面。"""
from film_board import *
import imageio_ffmpeg,wave,os,time,re,functools
from PIL import ImageFilter
F=50;W=1920;H=1080
FF=imageio_ffmpeg.get_ffmpeg_exe()
SRC=Path(os.getenv('WISH_SOUND',ROOT/'docs/demo/v4'))
text=(SRC/'voice.txt').read_text('utf8').replace('案例诶','第一个案例').splitlines()
mint='#67f8cf';gold='#ffc77c';ice='#eff9ff';gray='#93acbe'
font=functools.lru_cache(None)(font)
def put(im,x,y,s,n,col=ice,b=True,mono=False,anchor='lm'):
 dr=ImageDraw.Draw(im)
 f=font(n,b,mono)
 dr.text((x,y),s,font=f,fill=col,anchor=anchor)
def card(w,h):return Image.new('RGBA',(w,h))
def ez(t):
 t=min(1,max(0,t));return t*t*t*(10+t*(6*t-15))
def paste(im,img,x,y):im.paste(img,(round(x),round(y)),img if img.mode=='RGBA' else None)
def board(k,kind='pcb'):return Image.open(Path(os.getenv('WISH_CASES',ROOT/'cases'))/k/'out'/(kind+'.png')).convert('RGB')
def fit(pic,w,h):return ImageOps.contain(pic,(w,h),Image.Resampling.LANCZOS)
def background():
 y,x=np.mgrid[0:H,0:W]/1080
 f=np.exp(-((x-1.3)**2+(y-.49)**2)*3.2)
 a=np.array([4,12,23])+f[:,:,None]*[5,43,47]+np.random.default_rng(24).normal(size=(H,W,1))*1.5
 a[::67,:,:]+=3;a[:,::67,:]+=3
 return Image.fromarray(np.uint8(a.clip(0,255)))
BG=background()
heads=[
('从一句话','到一块板','工程几何重建  ·  器件外形示意'),
('给我一块','会闪的小灯板','案例 A   /   原始需求'),
('梦想电路','许愿台','输入需求   →   生成工程   →   验证'),
('六个模型','同一道题','本机复验   /   结构通过 6 次'),
('运行案例 A','读取参数','原始日志节选   /   加速展示'),
('满电也差','0.3 V','旧定时器最低工作电压 4.5 V'),
('低压定时','1.02 Hz','TLC555CDR   /   标称值估算'),
('沿着铜线','看信号','工程走线重建   /   A · 双层'),
('换个插座','取消插孔','JST PH   /   2.00 mm   /   C160352'),
('','',''),('','',''),('','',''),
('慢下来','0.48 Hz','原有器件位置保持不变'),
('六层展开','电源与地','工程几何重建   /   内层示意'),
('多层规则','检查通过','D · 四层   /   E · 六层'),
('这次','停止生成','案例 C   /   超出工具支持范围'),
('三十份工程','逐一打开','样例与变体   /   2、4、6 层'),
('改一个数字','再看那根线','设计验证阶段   /   尚未实物测试')]
def label(i):
 p=card(850,600);a,b,c=heads[i-1]
 put(p,0,92,a,89);put(p,0,220,b,105,gold if i in (6,9,15,16) else mint)
 put(p,2,345,c,27,gray,False)
 if i==18:
  put(p,0,442,'github.com/dreamnotenough/wish2board',31,ice,mono=True)
  put(p,0,516,'#嘉立创EDAAI生态热身赛',34,mint)
 return p
def panel(i):
 im=card(1100,720);d=ImageDraw.Draw(im)
 def lines(rows,col=mint):
  for j,(a,b) in enumerate(rows):
   y=110+j*(480/max(1,len(rows)-1))
   d.line((38,y+57,1040,y+57),fill='#356269',width=2)
   put(im,42,y,f'{j+1:02}',28,gray,mono=True);put(im,125,y,a,42)
   put(im,1030,y,b,40,col,anchor='rm')
 if i==2:
  put(im,40,95,'cases/A/wish.md',32,mint,mono=True)
  for j,s in enumerate(['做一块锂电池供电、Type-C 充电的','555 呼吸灯板。','要求：5V 输入、呼吸节奏大概 1 秒一次、','板子别太大、成本控制在 15 元以内。']):
   put(im,40,215+j*88,s,45 if j<2 else 41,ice if j<2 else gold)
  d.line((40,602,1030,602),fill=mint,width=3)
 if i==3:lines([('接口供电','USB-C'),('单节充电','TP4056'),('低压定时','TLC555'),('灯光驱动','2N7002')])
 if i==4:
  for j,s in enumerate(['Ministral 3','Qwen 3.5','DeepSeek R1','GLM 4','Qwen 3','Gemma 3']):
   x=36+j%2*514;y=78+j//2*156
   d.rounded_rectangle((x,y,x+489,y+128),18,fill='#102f3c',outline='#247370',width=2)
   put(im,x+30,y+62,s,38);put(im,x+402,y+62,'通过',27,mint)
  put(im,40,611,'另附 OpenAI Codex 会话验证，单独记录',32,gold)
 if i==5:
  d.rounded_rectangle((10,50,1090,656),22,fill='#030c14',outline='#286763',width=2)
  for j,s in enumerate((ROOT/'docs/demo/v2/run.txt').read_text('utf-8-sig').splitlines()):
   put(im,41,105+j*70,s[:64]+('…' if len(s)>64 else ''),26,mint if j>=5 else ice,False,True)
 if i==6:
  for j,(t,l,c) in enumerate([('满电锂电池     4.2 V',840,mint),('旧芯片下限     4.5 V',900,gold),('新芯片下限     2.0 V',400,ice)]):
   y=146+j*190;put(im,50,y,t,41,c);d.rounded_rectangle((50,y+52,50+l,y+78),13,fill=c)
 if i==7:
  pic=board('A','sch');pic=fit(pic.crop((60,555,825,961)),1060,590)
  paste(im,pic,20,64)
  put(im,22,663,'A   /   原理图局部     ·     定时网络',30,mint)
 if i==8:
  pic=artwork('A').resize((1050,660),Image.Resampling.LANCZOS);paste(im,pic,25,30)
 if i==9:
  pic=artwork('A').crop((1130,0,2230,720))
  paste(im,pic,0,0)
 if i==13:lines([('定时电容','4.7 → 10 µF'),('标称频率','1.02 → 0.48 Hz'),('输出测试点','新增 TP1'),('器件总数','20 → 21')])
 if i==15:lines([('制造文件','检查内层铜区'),('异网孔铜间距','约 0.254 mm'),('客户端规则','已切换多层'),('打样前','按工厂工艺复核')],gold)
 if i==16:lines([('预算上限','5 元'),('目标输出','USB PD 100 W'),('额外要求','3.3 V 降压'),('结果','功能不支持')],gold)
 return im
def caplist(i):
 s=text[i-1];parts=[]
 for a in re.split('(?<=[，。？！])',s):
  if not a:continue
  if parts and len(parts[-1]+a)<=23:parts[-1]+=a
  else:parts.append(a)
 tot=sum(map(len,parts));out=[];z=0
 for a in parts:
  z+=len(a)
  m=card(1840,76);b=ImageDraw.Draw(m)
  w=int(b.textlength(a,font=font(40)))//2+30
  b.rounded_rectangle((920-w,0,920+w,74),18,fill=(2,9,17,237))
  put(m,920,34,a,40,ice,anchor='mm');out.append((z/tot,m))
 return out
def render(i,preview=False):
 wav=SRC/f'{i:02}.wav'
 while not preview and not wav.is_file():time.sleep(4)
 if wav.exists():
  with wave.open(str(wav)) as r:sec=r.getnframes()/r.getframerate()
 else:sec=10
 N=round((sec+1.1)*F)
 path=TMP/f'{i:02}.mp4'
 if path.exists() and not preview:return
 title=label(i);right=panel(i);caps=caplist(i)
 live=10<=i<=12
 if live:
  recording=ROOT/'docs/demo/v3'/f'{i}.webm'
  source=imageio_ffmpeg.read_frames(str(recording),pix_fmt='rgb24',output_params=['-vf','fps=50'])
  meta=next(source);last=None
 if i==8:
  traces=[v for v in load('A')[2] if v['netName']=='OUT' and v['layerId']==1]
 if i==17:q=fit(board('Q'),1040,695)
 hero=i in [1,14,18]
 if hero:e=Engine('E' if i==14 else 'A')
 if i==17:
  import csv
  deck=[]
  for row in csv.DictReader((ROOT/'datasets/cases.csv').open(encoding='utf-8-sig')):
   k=row['case'];m=Image.new('RGB',(522,363),'#153440');p=fit(artwork(k),450,288)
   paste(m,p,261-p.width/2,180-p.height/2);put(m,12,30,k,48,mint);deck.append(m)
  assert len(deck)==30
 if not preview:
  proc=subprocess.Popen([FF,'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r',str(F),'-i','-','-c:v','libx264','-preset','veryfast','-crf','16','-threads','4','-pix_fmt','yuv420p',str(path.with_suffix('.part.mp4'))],stdin=subprocess.PIPE)
 plate=BG.copy()
 put(plate,85,69,'W I S H B O A R D    /    梦想电路许愿台',26,mint)
 put(plate,1838,69,f'{i:02}  /  18',28,gray,mono=True,anchor='rm')
 if live:put(plate,960,69,['查看工程','修改参数','打开验收报告'][i-10]+'    ·    实际操作录屏',26,ice,anchor='mm')
 for f in ([N//2] if preview else range(N)):
  t=f/F;u=f/N;arr=ez(t/1.15);drift=ez(u)
  im=plate.copy()
  if not live:
   # 各条光迹以不同深度和速率穿过背景，在版面外缘留出文字区。
   sky=ImageDraw.Draw(im)
   for j in range(56):
    phase=(j*.618033989+t*(.045+.006*(j%9)))%1
    x=round(phase*2400)-230;y=round(136+(j*137)%761+24*math.sin(phase*4+j))
    length=20+(j*67)%200
    col=['#123040','#0d2939','#133549','#144454'][j%4]
    sky.line([(x-length,y),(x,y),(x+23,y-23)],fill=col,width=2)
    sky.ellipse((x+20,y-26,x+26,y-20),fill=col)
   if i in (1,14,18):
    for j in range(4):
     r=round((.5+(t*.095+j*.25)%1)*545)
     sky.arc((1250-r,550-r,1250+r,550+r),j*114+t*12,j*114+t*12+171,fill='#175160',width=2)
  if hero:
   if i==1:obj=e.shot(-1.12+.78*drift,-.55+.68*drift,2.8-1.96*ez(u*1.5),.33,.035,0,-1.6+3.8*u)
   if i==14:obj=e.shot(-.49-.55*ez(u*2),-.20+.48*drift,.85-.1*arr,.365,.01,.26*ez((u-.12)*2.2),-1.6+3.6*u)
   if i==18:obj=e.shot(-.68+.21*drift,.22-.40*drift,.82-.07*drift,.383,.048,0,-1.7+3.5*u)
   paste(im,obj,0,0)
  elif live:
   frame=next(source,None)
   if frame:last=Image.frombytes('RGB',meta['size'],frame)
   paste(im,last,240,108)
  elif i==17:
   if u>.55:
    v=ez((u-.55)/.18)
    w=round(q.width*(.78+.22*v))
    p=q.resize((w,round(w*q.height/q.width)),Image.Resampling.BILINEAR)
    paste(im,p,1250-w/2+1220*(1-v),521-p.height/2)
   for j,tile in enumerate(deck):
    # 从板阵内部拉远，按景深错开，最后停在可逐项核对的六列五行。
    col=j%6;row=j//6
    pull=1-ez((t-.04*j)/4.1)
    depth=1+pull*(3.5+.55*math.cos(j*17.7))
    mx=1195+1550*ez((u-.48)/.2)+(col-2.5)*183*depth+pull*155
    my=517+(row-2)*146*depth+pull*110
    if mx+88*depth<0 or my+65*depth<0 or mx-88*depth>W or my-65*depth>H:continue
    sprite=tile.resize((round(174*depth),round(121*depth)),Image.Resampling.BILINEAR)
    if pull>.002:sprite=sprite.convert('RGBA').rotate(pull*(12+7*math.cos(j)),resample=Image.Resampling.BILINEAR,expand=True)
    paste(im,sprite,mx-sprite.width/2,my-sprite.height/2)
  else:
   # 让段落沿阅读顺序出现，并保留完整静止时间。
   bound=round(720*ez((t-.12)/min(4,sec*.45)))
   if i in (7,8,9):bound=720
   if i==3:
    bound=720;current=right.copy();d=ImageDraw.Draw(current)
    for j in range(4):
     yy=110+j*160;phase=ez((u-j*.18)*5)
     if phase>0:
      d.line((38,yy+57,38+1002*phase,yy+57),fill=mint,width=5)
      x=38+1002*phase
      d.ellipse((x-8,yy+49,x+8,yy+65),fill=ice)
   elif i==13:
    current=right.copy();bound=720
    d=ImageDraw.Draw(im)
    for j,tau in enumerate([1.02,.48]):
     pts=[(93+x,758+78*j-42*(1-math.exp(-4*((x/120*tau)%1)))) for x in range(round(485*ez(u*2)))]
     if len(pts)>1:d.line(pts,fill=gold if j==0 else mint,width=4)
   elif i==6:
    current=right.copy();d=ImageDraw.Draw(current)
    for j,ll in enumerate([840,900,400]):
     y=146+j*190
     d.rounded_rectangle((50,y+52,50+ll,y+78),13,fill='#193747')
     reach=ll*ez((u-.19*j)/.32)
     if reach>1:d.rounded_rectangle((50,y+52,50+reach,y+78),12,fill=[mint,gold,ice][j])
    bound=720
   elif i in (7,8,9):
    current=right.copy()
    if i==7:
     delta=round(28*ez(u))
     current=right.crop((delta,delta,1100-delta,720-delta)).resize((1100,720),Image.Resampling.BILINEAR)
    if i==8:
     d=ImageDraw.Draw(current)
     for j,(x,y,txt) in enumerate([(260,940,'充电'),(840,910,'电池'),(1510,570,'开关')]):
      a=25+.6*x;b=690-.6*y;v=ez((u-.24*j)*6)
      if v>0:
       r=65+17*(1-v);d.ellipse((a-r,b-r,a+r,b+r),outline=mint,width=4)
       d.rounded_rectangle((a-76,b+73,a+76,b+121),11,fill='#051b27')
       put(current,a,b+95,txt,30,ice,anchor='mm')
     if u>.47:
      for v in traces:
       d.line([(25+.6*v[t+'X'],690-.6*v[t+'Y']) for t in ('start','end')],fill=gold,width=8)
    if i==9:
     d=ImageDraw.Draw(current)
     for j,(x,y,s) in enumerate([(282,242,'固定片'),(818,242,'固定片'),(471,419,'1'),(629,419,'2')]):
      z=ez((u-.12*j)*4)
      if z>0:
       r=(96 if j<2 else 60)+24*(1-z);d.ellipse((x-r,y-r,x+r,y+r),outline=ice if j<2 else gold,width=4)
       put(current,x,y,s,31,'#082332',anchor='mm')
     d.rounded_rectangle((125,615,975,690),20,fill='#031a26')
     put(current,550,650,'两片固定脚   /   正极与地   /   顶视图',34,ice,anchor='mm')
   else:current=right
   if i==5:bound=round(720*ez(t/(sec*.87)))
   if bound:paste(im,current.crop((0,0,1100,bound)),733+round(440*(1-arr)-20*drift),165)
  if not live:
   enter=ez((t-(1.65 if i==1 else 3.6 if i==17 else .03))/1.1)
   paste(im,title,87-840*(1-enter),273 if i!=18 else 218)
   if i==13:
    put(im,597,724,'A',26,gold);put(im,597,803,'B',26,mint)
    put(im,93,884,'节奏示意   /   非实测波形',25,gray)
   if i in (6,15,16):
    d=ImageDraw.Draw(im)
    for j in range(16):
     x=93+j*29
     d.line((x,718,x,718-(38 if j%5==0 else 18)),fill=gold if j/16<=u else '#265367',width=4)
  if .29<t<sec+.61:
   progress=(t-.29)/(sec+.32)
   paste(im,next(v for stop,v in caps if progress<=stop),40,944)
  b=ImageDraw.Draw(im);b.rectangle((0,1073,round(W*(i-1+u)/18),1079),fill=mint)
  # 片头片尾淡入淡出，段落间采用连续扫光。
  a=min(1,f/9,(N-1-f)/9)
  if a<1 and ((i==1 and f<10) or (i==18 and f>N-11)):im=Image.blend(Image.new('RGB',im.size,'#030c14'),im,ez(a))
  if (i<18 and f>N-20) or (i>1 and f<19):
   v=(f-(N-20))/39 if f>N-20 else (20+f)/39
   x=round(-520+2920*ez(v))
   overlay=card(W,H);d=ImageDraw.Draw(overlay)
   d.polygon([(x-365,0),(x+185,0),(x+455,H),(x-95,H)],fill=(13,93,98,95))
   for j in range(14):
    xx=x+j*11;d.line((xx,0,xx+270,H),fill=(100,245,213,185-j*13),width=7)
   paste(im,overlay,0,0)
  if preview or f==N//2:im.resize((800,450)).save(TMP/f'{i:02}.jpg',quality=94)
  if not preview:proc.stdin.write(im.tobytes())
 if not preview:
  proc.stdin.close();assert proc.wait()==0
  path.with_suffix('.part.mp4').replace(path)
  print(i,N,flush=True)
if __name__=='__main__':
 for arg in sys.argv[1:]:render(int(arg),os.getenv('PROOF')=='1')
