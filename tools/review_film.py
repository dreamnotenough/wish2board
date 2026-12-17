"""按实际 PCB、诊断结果和逐句配音合成演示。"""
import os,tempfile
from pathlib import Path
P=Path(tempfile.mkdtemp(prefix='wish-film-'))
print('本次视频临时目录',P)
os.environ['WISH_FILM']=str(P/'cache')
os.environ.pop('WISH_CASES',None)
from film_board import *
import os,time,wave,functools,imageio_ffmpeg as ff
A=ROOT/'docs/demo/review-audio'
def previous():
 for name in ('design.json','out/pcb/PCB1.epcb2'):
  out=P/'before/F'/name
  out.parent.mkdir(parents=True,exist_ok=True)
  src=subprocess.check_output(['git','show','80f3453:cases/F/'+name],cwd=ROOT)
  out.write_bytes(src)
W,H=1920,1080
F=50;exe=ff.get_ffmpeg_exe()
font=functools.lru_cache(None)(font)
mint='#79fadc';ice='#edf7fc';gold='#ffd080';grey='#a5bccc'
def text(g,x,y,t,n=37,c=ice,anchor='lm',b=True):
 g.text((round(x),round(y)),t,fill=c,font=font(n,b),anchor=anchor)
def ease(x):
 x=min(1,max(x,0));return x*x*(3-2*x)
def pop(u):return 1-(1-min(1,max(0,u)))**4
def bg():
 y,x=np.mgrid[0:270,0:480];t=np.exp(-((x-345)**2+(y-110)**2)/14800)
 A=np.array([6,15,26])+t[...,None]*[10,50,54]
 im=Image.fromarray(A.astype('uint8')).resize((W,H))
 g=ImageDraw.Draw(im)
 for x in range(36,W,56):
  for y in range(0,940,56):g.ellipse((x,y,x+2,y+2),fill='#28505a')
 return im
background=bg()
narr=(A/'narration.txt').read_text('utf-8-sig').splitlines()
meta=[
('元件挤在一起','检查通过，还要看什么？','F   /   双级脉宽平滑','装配间距','原生数据重建'),
('腾出焊接空间','输入插座旁的 R1','向右移动 1.27 mm','输入端局部','俯视位置示意'),
('再找最近的一对','从 J1 和 R1 到 J2 和 TP2','全板最小包络间距','装配复验','原生数据重建'),
('先把需求拆开','电流  ·  电压  ·  两点温度','B41   /   四层监测板','原理图','原生工程'),
('两个电压范围','串联电阻无法替代分压','ADS1115    /    VDD = 3.3 V','输入边界','接口示意'),
('从电阻两端取样','主电流与检测支路分开','R10    /    0.10 Ω','电流检测','走线按工程投影'),
('把两根线排齐','终端电阻与插座对齐','B42   /   CAN 采样节点','通信接口','走线按工程投影'),
('灯太亮了','只改限流电阻 R6','B22   /   增量改版','设计锁定','改版记录'),
('同一句需求','四款本地模型独立解析','锂电池供电的 555 呼吸灯','模型验证','单题实测'),
('40 份工程','新增九款 STM32 板','二层、四层、六层各三款','工程总览','B62 叠层示意'),
('亲自打开看看','核对引脚，再检查布线','github.com/dreamnotenough/wish2board','开始复核','尚未实物验证')]
def pins(g,k,rect,u):
 data,d,tr=load(k)
 x0,y0,x1,y1=rect;factor=min(800/(x1-x0),685/(y1-y0))
 def xy(x,y):return int(1340+(x-(x0+x1)/2)*factor),int(501-(y-(y0+y1)/2)*factor)
 names=['SHP','SHM'] if k=='B41' else ['CAN_H','CAN_L']
 for n,c in zip(names,[mint,gold]):
  lines=[v for v in tr if v['netName']==n]
  for j,v in enumerate(lines):
   a,b=xy(v['startX'],v['startY']),xy(v['endX'],v['endY'])
   g.line([a,b],fill='#385663',width=15)
   t=ease((u*2.5-j/len(lines))*2)
   if t:g.line([a,tuple(int(x+(y-x)*t) for x,y in zip(a,b))],fill=c,width=10 if v['layerId']==1 else 5)
 for p in data['pads']:
  if not (x0<p['x']<x1 and y0<p['y']<y1):continue
  a,b=xy(p['x'],p['y']);w,h=[round(s*factor*.5) for s in p['pad'][1:3]]
  color=[mint,gold][names.index(p['net'])] if p['net'] in names else '#416371'
  g.rounded_rectangle((a-w,b-h,a+w,b+h),5,fill=color)
 for r,(x,y,ang) in d['pcb']['place'].items():
  if not (x0<x<x1 and y0<y<y1):continue
  a,b=xy(x,y)
  if r.startswith('U'):
   g.rounded_rectangle((a-65,b-83,a+65,b+83),9,fill='#07131b',outline=grey,width=2)
   text(g,a,b,r,31,ice,'mm')
  elif r.startswith('R'):text(g,a+72,b-47,r,26)
  elif r.startswith('J'):text(g,a-263,b,r,28,grey)
 text(g,1035,871,names[0],31,mint);text(g,1510,871,names[1],31,gold)
load=functools.lru_cache(None)(load)
def frame(i,u):
 im=background.copy();g=ImageDraw.Draw(im)
 title,subtitle,detail,section,kind=meta[i-1]
 text(g,92,78,'WISHBOARD    /    许愿台',30,mint)
 text(g,1810,78,f'{i:02}   /   11      '+section,30,ice,'rm')
 g.line((90,134,1825,134),fill='#35515b',width=2)
 text(g,91,310+45*(1-pop(u*7)),title,78)
 text(g,96,422,subtitle,40,grey)
 text(g,96,528,detail,25 if i==11 else 32,mint)
 text(g,1810,901,kind,24,grey,'rm',False)
 def stat(v,t):
  text(g,96,682,v,66,gold);text(g,98,776,t,31,grey)
 if i in (1,3,10,11):
  if i==1:
   shot=eng.shot(-1.2+.67*ease(u),-.36+.56*u,1.08-.33*u,.405,.0,0,u*6)
   stat('0.156 mm','改版前的最小间距')
  elif i==3:
   shot=eng.shot(-.22-.52*ease(u),.11-.34*u,.8-.07*u,.39,.01,0,6+u*6)
   stat(f'{.156+.2548*ease(u*2):.3f} mm','改版后的最近器件     J2  /  TP2')
  elif i==10:
   shot=eng.shot(-.52-.39*ease(u),-.28+.52*u,.76,.42,.025,.153*ease(1.9*u),u*7)
   stat('2   /   4   /   6','铜层按结构分开展示')
  else:
   shot=eng.shot(-.82+.32*u,.3-.55*u,.7+.09*u,.43,.02,0,u*7)
   stat('打开 .eprj3','请保留同级 pcb 和 sch 目录')
  im.paste(shot,(0,0),shot)
 elif i==2:
  s=ease((u-.48)*3);a=int(1360+150*s)
  g.rounded_rectangle((860,185,1260,820),25,fill='#214653',outline=ice,width=4)
  for y in [370,630]:g.rounded_rectangle((946,y-40,1196,y+40),12,fill=gold)
  text(g,1060,505,'J1',51,ice,'mm')
  g.line((1090,370,a+100,370),fill=mint,width=15)
  g.rounded_rectangle((a,303,a+230,437),13,fill=gold)
  g.rectangle((a+47,304,a+183,435),fill='#233545')
  text(g,a+115,370,'R1',41,ice,'mm')
  for x in [1260,a]:g.line((x,464,x,675),fill=grey,width=2)
  g.line((1260,605,a,605),fill=mint,width=6)
  text(g,(1260+a)//2,743,'+ 1.27 mm' if s>.95 else '移动前' if not s else '移动中',37,mint,'mm')
  stat('50 mil','板框与网络保持不变')
 elif i==4:
  w=round(936+65*ease(u));h=round(w*sch.height/sch.width)
  im.paste(sch.resize((w,h),Image.Resampling.BILINEAR),(1320-w//2,510-h//2))
  stat('3 类测量','先定量程，再定接口')
 elif i==5:
  for j,(x,n,v,c) in enumerate([(852,'USB-C 供电','5 V',gold),(1352,'模拟量输入','0 – 3.3 V',mint)]):
   y=int(300+66*(1-pop((u-.28*j)*6)))
   g.rounded_rectangle((x,y,x+432,y+380),26,fill='#122d3a',outline=c,width=3)
   text(g,x+216,y+84,n,39,ice,'mm');text(g,x+216,y+221,v,70,c,'mm')
   g.line((x+58,y+312,x+58+int(314*ease((u-j*.31)*3)),y+312),fill=c,width=12)
  stat('不要直接接 5 V','先核对外部信号的最大值')
 elif i in [6,7]:
  pins(g,'B41' if i==6 else 'B42',(160,45,1000,880) if i==6 else (2290,45,3100,865),u)
  stat('0 至 100 mA','低压测量支路，需实测校准') if i==6 else stat('1.24 mm','两线长度差   /   顶层无过孔')
 elif i in (8,9):
  if i==8:stat('1 kΩ   →   2.2 kΩ','原理图与物料表同步')
  else:stat('4  /  4','只检查需求解析')
  rows=[('元件位置','41 个'),('布线、过孔及网络','583 个'),('网表和 PCB 规则','复验通过')] if i==8 else [('Qwen 3.5','重试后通过'),('DeepSeek R1','首次通过'),('GLM 4','首次通过'),('Ministral 3','首次通过')]
  for j,(l,r) in enumerate(rows):
   x=int(914+230*(1-pop((u-.115*j)*4)));y=260+j*143
   g.rounded_rectangle((x,y,x+860,y+113),17,fill='#103244')
   text(g,x+38,y+56,l,40);text(g,x+815,y+56,r,39,mint,'rm')
 caption=segments[min(len(segments)-1,int(u*len(segments)))]
 text(g,960,970,caption,min(48,1600//len(caption)),ice,'mm',False)
 g.line((90,1040,1825,1040),fill='#35515b',width=4)
 g.line((90,1040,90+1735*(i-1+u)/11,1040),fill=mint,width=5)
 return im
def clip(i,preview):
 global eng,segments,sch
 if i==1:
  os.environ['WISH_CASES']=str(P/'before');(TMP/'F.json').unlink(missing_ok=True)
 if i in (1,3,10,11):eng=Engine({1:'F',3:'F',10:'B62',11:'B61'}[i])
 if i==1:
  os.environ.pop('WISH_CASES');(TMP/'F.json').unlink(missing_ok=True)
 if i==4:sch=Image.open(ROOT/'advanced/B41/out/sch.png').convert('RGB')
 t=narr[i-1];candidates=[j+1 for j,ch in enumerate(t) if ch in '。？，！' and j<len(t)-2]
 z=min(candidates,key=lambda j:abs(j-len(t)/2));segments=[t[:z],t[z:]]
 if preview:frame(i,.86).resize((720,405)).save(P/f'pre{i:02}.jpg',quality=94);return
 wav=A/f'wav/{i:02}.wav'
 if not wav.exists():raise FileNotFoundError(wav)
 time.sleep(.3)
 with wave.open(str(wav)) as w:dur=w.getnframes()/w.getframerate()+.45
 n=round(dur*F)
 cmd=[exe,'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r',str(F),'-i','-','-i',str(wav),'-vf',f'fade=in:d=0.16,fade=out:st={dur-.18}:d=0.18,format=yuv420p','-af','loudnorm=I=-16:TP=-1.5:LRA=8,adelay=170:all=1,apad','-t',str(n/F),'-c:a','aac','-ar','48000','-c:v','libx264','-threads','6','-preset','veryfast','-crf','17',str(P/f'clip{i}.mp4')]
 proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 for j in range(n):proc.stdin.write(frame(i,j/(n-1)).tobytes())
 proc.stdin.close();assert proc.wait()==0;print(i,n,flush=True)
if __name__=='__main__':
 if len(sys.argv)!=2 or sys.argv[1] not in ('render','preview'):raise SystemExit('选择 preview 或 render')
 previous()
 for i in range(1,12):
  if sys.argv[1]=='render' and (P/f'clip{i}.mp4').exists():continue
  clip(i,sys.argv[1]=='preview')
 if sys.argv[1]=='render':
  (P/'mix.txt').write_text(''.join(f"file 'clip{i}.mp4'\n" for i in range(1,12)))
  subprocess.run([exe,'-loglevel','error','-y','-f','concat','-safe','0','-i',P/'mix.txt','-c','copy','-movflags','faststart',P/'wishboard-review.mp4'],check=True)
