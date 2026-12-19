"""繁星若尘版。50 帧时间轴按旁白起止驱动字幕、镜头与章节。"""
from pathlib import Path
import os,sys,math,json,functools,subprocess,bisect
import numpy as np,cv2,imageio_ffmpeg
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[1]
demo=root/'docs/demo'
assets=demo/'stars'
live=demo/'live'
work=Path(sys.argv[1]).resolve() if __name__=='__main__' else assets
work.mkdir(exist_ok=True,parents=True)
os.environ['WISH_FILM']=str(work)
from film_board import Engine
ff=imageio_ffmpeg.get_ffmpeg_exe()
W,H=1920,1080
cv2.setNumThreads(3)
cue=json.loads((assets/'cue.json').read_text('utf8'))
marks=[0]+[(a[3]+b[2])/2 for a,b in zip(cue,cue[1:])]+[210]
gold='#f7d396';jade='#72e7d6';white='#f4f3e9';grey='#a9c3c8';black='#07121b'
@functools.lru_cache(90)
def font(n,f='b'):
 return ImageFont.truetype('C:/Windows/Fonts/'+dict(b='msyhbd.ttc',r='msyh.ttc',c='consolab.ttf',k='STXINGKA.TTF',s='simsun.ttc')[f],n)
def text(im,x,y,s,n,c=white,f='b',a='lm'):
 ImageDraw.Draw(im).text((x,y),s,fill=c,font=font(n,f),anchor=a)
def ease(u):return (1-math.cos(math.pi*min(1,max(0,u))))/2
def rgb(c):return tuple(bytes.fromhex(c[1:]))
def photo(im,p,box,cover=False):
 pic=Image.open(p).convert('RGB') if not isinstance(p,Image.Image) else p
 x,y,w,h=box
 if cover:
  from PIL.ImageOps import fit
  pic=fit(pic,(w,h))
 else:pic.thumbnail((w,h),Image.Resampling.LANCZOS)
 im.paste(pic,(int(x+(w-pic.width)/2),int(y+(h-pic.height)/2)))
def board(k,tilt=False):
 if k.startswith('L') and k[1:].isdigit():return root/'labs'/k/'review'/('tilt.jpg' if tilt else 'front.jpg')
 return root/'docs/3d'/(k+('-tilt' if tilt else '')+'.jpg')
def path(k,s):return next(root.glob('*/'+k+'/out/'+s+'.png'))
def brand(im,x,y,n):
 p=Image.open(assets/'brand.png').convert('RGBA').resize((n,n),Image.Resampling.LANCZOS)
 im.paste(p,(x,y),p)
def back():
 y,x=np.mgrid[0:H,0:W].astype('f')
 v=np.exp(-((x-1400)**2/760000+(y-360)**2/280000))
 r=np.exp(-((x-120)**2/270000+(y-930)**2/140000))
 rng=np.random.default_rng(21)
 m=np.stack([5+6*v+18*r,12+36*v+11*r,22+42*v+6*r],axis=2)+rng.normal(0,0.56,(H,W,1))
 im=Image.fromarray(np.clip(m,0,255).astype('uint8'))
 d=ImageDraw.Draw(im)
 for _ in range(1700):
  x,y=rng.integers([0,0],[W,H]);d.point((x,y),fill=tuple(int(i) for i in rng.integers(42,104,3)))
 for j in range(10):
  x=j*132;z=j*17
  d.line([(x,0),(x,25+z),(x+85,110+z),(x+85,142+z)],fill='#152933',width=2)
 return im
bg=back()
def frame(im,j,cap):
 d=ImageDraw.Draw(im)
 text(im,88,89,'W I S H B O A R D',30,jade,'c')
 text(im,414,88,'/    '+cap,29,grey)
 text(im,1824,88,f'{j:02}   /   11',29,gold,'c','rm')
 d.line((90,139,1830,139),'#294850',2)
def plate(im,title,info,lines,x=1250):
 text(im,x,306,title,43,jade)
 text(im,x,452,info,65,gold)
 for i,l in enumerate(lines):text(im,x,602+84*i,l,37,white if i==0 else grey,'r')
def bullet(im,x,y,s):
 d=ImageDraw.Draw(im);d.rounded_rectangle((x,y,x+210,y+58),12,fill='#123a40');text(im,x+105,y+29,s,28,jade,'b','mm')
@functools.lru_cache(3)
def scene(i,sub=0):
 im=bg.copy();d=ImageDraw.Draw(im)
 if i==0:
  text(im,93,313,'从一句话',82,white)
  text(im,86,462,'到一块板',112,gold)
  text(im,94,644,'W I S H B O A R D    /    4 0',35,jade,'c')
  text(im,94,800,'嘉立创 EDA   ·   六层结构示意',32,grey)
 elif i==1:
  photo(im,assets/'issue.png',(1088,132,625,805))
  text(im,136,310,'这两个封装，',78)
  text(im,136,438,'怎么挤到一起了？',80,gold)
  text(im,140,644,'用户反馈截图   /   丝印与封装复核',36,jade)
  text(im,140,730,'先分清图形重叠和实体干涉。',36,grey,'r')
 elif i in (2,50):
  brand(im,653,84,614)
  text(im,960,748,'繁 星 若 尘',66,gold,'k','mm')
  text(im,960,855,'愿望写进电路' if i==2 else 'github.com/dreamnotenough/wish2board',36,jade,'b' if i==2 else 'c','mm')
 elif i<=5:
  frame(im,1,'对话节选   /   据原消息重新排版')
  d.rounded_rectangle((215,201,1705,875),36,fill='#0b1d29',outline='#375161',width=2)
  text(im,291,264,'Codex    /    嘉立创比赛',36)
  text(im,1623,264,'繁星若尘',34,gold,'b','rm')
  if i>=3:
   d.rounded_rectangle((517,350,1615,521),30,fill='#194b4c')
   text(im,568,404,'继续把剩下39块板子都在嘉立创EDA里实际打开三维预览，',35,white,'r')
   text(im,568,468,'逐个检查元器件的方向、封装和间距有没有问题',35,white,'r')
  if i>=4:
   text(im,294,615,'Codex',36,jade)
   text(im,295,703,'我会先用 EasyEDA API 和嵌入式工程技能核对检查记录，',37,white,'r')
   text(im,295,777,'再用嘉立创客户端逐板打开三维预览。',37,white,'r')
 elif i<=10:
  frame(im,2,'工作台   /   参数试算')
  n=0 if i<=6 else 2 if i==10 else 1
  photo(im,live/f'bench{n}.png',(86,178,1128,710))
  plate(im,*[('呼吸灯','1 Hz',['原始方案','定时电容  4.7 µF']),('频率翻倍','1 → 2 Hz',['重新选择定时电容','检查误差和预算']),('定时电容','2.2 µF',['原值  4.7 µF','核对实际频率']),('容差超限','9.1%  >  8%',['先给出偏差','等待调整方案']),('预算不足','¥ 1',['低于预算下限','停止生成工程'])][i-6])
 elif i<=15:
  frame(im,3,'嘉立创 EDA 专业版   /   B42 窗口实录')
  plate(im,*[('先看原理图','B42',['四层采样板','55 个器件']),('通信电路','U5',['CAN 收发器','核对终端电阻']),('定位收发器','PCB',['找到 U5','核对走线起点']),('沿线找接口','CAN',['CAN_H   /   CAN_L','仅总线两端接终端电阻']),('三维预览','55 个器件',['看插座朝向','检查插拔空间'])][i-11],x=1325)
 elif i<=20:
  frame(im,4,'二层   /   B21 双点温差与四路状态面板')
  if i<18:
   photo(im,board('B21',i==17),(95,164,1110,742))
   plate(im,'四路按键','B21',['J5   /   2 至 5 脚','输入上拉，按下接地','低电平点亮对应灯'])
  else:
   text(im,115,244,'按键与指示灯',61)
   text(im,1812,245,'逻辑仿真    /    非实板录像',32,gold,'b','rm')
   text(im,960,856,['原版    /    循环点亮','新版    /    独立按键，可同时按下','连续 3 次采样一致，才更新灯态'][i-18],42,jade,'b','mm')
 elif i<=24:
  frame(im,5,'四层   /   B42 布局复核')
  photo(im,board('B42') if i==21 else path('B42','pcb'),(80,168,1104,744))
  plate(im,*[('四层采样板','B42',['接口靠板边','先查最近的两个器件']),('调整电容','C5  /  C9',['纵移  0.406 mm','横移  0.610 mm']),('最小包络间距','0.5736 mm',['原来  0.4017 mm','现最近  C4 与 Y1']),('过孔总数','94  →  82',['少用 12 个过孔','同步复查连接关系'])][i-21])
 elif i<=28:
  frame(im,6,'六层   /   B62 低压功耗与温度监测')
  if i<=26:
   text(im,104,315,'B62',98,gold,'c')
   text(im,107,466,'六层展开',67)
   text(im,110,607,'电压   /   温度   /   电流',35,jade)
   text(im,110,804,'按工程坐标绘制，层间距放大',28,grey)
  else:
   text(im,112,245,'ADS1115    /    单次转换',50)
   text(im,112,811,'寄存器时序示意   •   非测量数据',30,grey)
   plate(im,'读取转换标志','OS = 1' if i==28 else 'OS = 0',['就绪后读取结果','超时或通道不符时报告错误'] if i==28 else ['转换中，暂不取值','不能把旧值当新数据'],x=1200)
 elif i<=32:
  frame(im,7,'四十板   /   装配复核')
  if i<=30:
   keys='A B D E K L M N P Q R Y Z AA AB AC AD AE AF B21 B22 B23 B41 B42 B43 B61 B62 B63 L1 L2 L3 L4 L5 L6 L7 L8 L9 L10 L11 L12'.split()
   for j,k in enumerate(keys[sub*10:sub*10+10]):
    x=85+j%5*354;y=196+j//5*354
    photo(im,board(k,i==30),(x,y,326,248));label=k
    if k.startswith('L') and k[1:].isdigit():
     label+='   '+['水位','电阻','温度','加湿控制','电压','光控台灯','电子秤','照度','热电偶','模拟密码锁','测距','智能花盆'][int(k[1:])-1]
    text(im,x+7,y+276,label,29,gold)
  else:
   for j,k in enumerate(['P','Q']):
    x=103+912*j
    photo(im,board(k),(x,180,790,555));text(im,x,820,k+'    /    '+('双路电机驱动' if j==0 else 'STM32 最小系统'),42)
   text(im,960,902,'原理图与 PCB 曾分组存放' if i==31 else '已合并到各自的同一板组',31,jade,'b','mm')
 elif i<=36:
  frame(im,8,'A 板   /   USB-C 固定焊脚 J1.2')
  d.rounded_rectangle((325,192,796,877),235,fill=gold)
  d.rounded_rectangle((453,285,667,784),107,fill=black)
  d.line((560,392,560,677),jade,3)
  for yy in [392,677]:d.ellipse((553,yy-7,567,yy+7),fill=jade)
  for y,x,l in [(285,560,'1.40 mm'),(535,667,'0.60 mm')]:
   d.line((x,y,846,y),'#58b8b9',4);text(im,862,y,l,32,jade,'c')
  plate(im,*[('长槽预警','D010',['先看槽孔形状','再核对焊盘尺寸']),('旧算法','短边 − 全长',['两个数不在同一轴上','负值来自误判']),('分轴检查','长轴  /  短轴',['检查中心偏移','同时核对两面铜层']),('最窄焊环','≈ 0.26 mm',['钻孔文件与铜层复算','保留原始提示'])][i-33],x=1150)
 elif i<=39:
  frame(im,9,'AA 板   /   原理图与网表')
  pic=Image.open(path('AA','sch'));w,h=pic.size
  photo(im,pic.crop((int(w*.035),int(h*.10),int(w*.964),int(h*.699))),(83,180,1100,730))
  plate(im,*[('网格检查','18 处',['器件和线端','偏离原理图网格']),('同步归位','18  →  0',['保留电气连接','复跑原理图规则']),('网表一致','26 个引脚',['26 个焊盘','逐个网络核对'])][i-37])
 elif i<=43:
  frame(im,10,'同题复测   /   三份历史答复')
  text(im,106,256,'同样三道题，换三个助手',56)
  for n,(s,v) in enumerate([('DeepSeek Harness','3 / 3'),('TRAE CN','3 / 3'),('WorkBuddy','0 / 3    →    3 / 3' if i>=42 else '0 / 3')]):
   y=404+145*n;d.line((104,y+70,1790,y+70),'#2b5057',2)
   text(im,112,y,s,48);text(im,1756,y,v if i>=41 else '—',58,gold if n==2 else jade,'c','rm')
  text(im,110,852,['比较模块划分与要求','首轮漏掉灯的驱动模块','补充约定后再次测试','首轮结果和复测结果同时保留'][i-40],37,grey)
 elif i<=48:
  frame(im,11,'下载与复现   /   硬件尚未实测')
  if i==44:photo(im,assets/'gallery.jpg',(80,175,1130,710))
  elif i<=47:photo(im,board('L12',True) if i==45 else board('L7') if i==47 else root/'labs/L2/review/schematic.png',(84,166,1124,729))
  if i<=47:plate(im,*[('40 份推荐工程','12 份测控',['两种 STM32 主控','传感器按说明外接']),('L12   /   六层','智能花盆',['水位联锁与超时保护','泵与灯需独立驱动']),('L2   /   四层','电阻表',['保留 sch 和 pcb','用标准电阻标定']),('L7   /   双层','称重计数',['核对外接称重模块','去皮后用砝码校准'])][i-44])
  else:
   text(im,960,416,'软件检查已完成',82,jade,'b','mm')
   text(im,960,597,'焊接、上电与功能仍待实板验证',57,white,'b','mm')
 elif i==49:
  brand(im,775,122,370)
  text(im,960,618,'你想先试哪一块？',81,gold,'b','mm')
  text(im,960,794,'B21     /     B42     /     B62',43,jade,'c','mm')
 return np.asarray(im)
@functools.lru_cache(3)
def video(n):
 cap=cv2.VideoCapture(str(live/f'screen{n}.mp4'))
 assert cap.isOpened()
 return cap
@functools.lru_cache(60)
def title(i):
 l=cue[i][1]
 size=min(58,int(1660/len(l)))
 im=Image.new('RGB',(W,116),black)
 text(im,960,52,l,size,white,'b','mm')
 return np.asarray(im)
@functools.lru_cache(1)
def engine():return Engine('B62',size=(1600,900))
def dynamic(frame,t,i,u):
 if i==0 or i in [25,26]:
  v=(t-marks[25])/(marks[27]-marks[25]) if i else u
  lift=.17*math.sin(math.pi*ease(v)) if i else .018*ease(u)
  pic=engine().shot(-.88+.11*math.sin(v*5.1),-.43+v*.82,.8 if i else .93-.2*ease(v),.33,.01,lift,-1.7+v*3.5)
  arr=cv2.resize(np.asarray(pic),(W,H))
  cv2.copyTo(arr[:,:,:3].copy(),arr[:,:,3],frame)
 if 11<=i<=15:
  n,a,b=(1,11,13) if i<13 else (2,13,15) if i<15 else (3,15,16)
  v=(t-marks[a])/(marks[b]-marks[a])
  cap=video(n)
  target=int(v*(cap.get(7)-1))
  if not hasattr(dynamic,'last'):dynamic.last={}
  last,buf=dynamic.last.get(n,(-1,None))
  if target<last or target-last>8:cap.set(1,target);last=target-1
  while last<target:
   ok,pic=cap.read()
   if not ok:break
   buf=cv2.cvtColor(cv2.resize(pic,(1200,716)),cv2.COLOR_BGR2RGB);last+=1
  dynamic.last[n]=(last,buf)
  frame[185:901,77:1277]=buf
 if 18<=i<=20:
  mask=1<<(int(t*2)%4) if i==18 else [1,3,2,10,8,0][min(5,int(u*6))] if i==19 else [0,0,0,4,4,4,4,4][int(u*7.999)]
  for idx in range(4):
   x=394+376*idx;on=bool(mask&(1<<idx))
   color=rgb(gold if on else '#3a5860')
   if on:
    patch=frame[293:543,x-125:x+125];cv2.add(patch,halo,dst=patch)
   cv2.circle(frame,(x,416),52,color,-1,cv2.LINE_AA)
   cv2.circle(frame,(x,416),64,color,2,cv2.LINE_AA)
   cv2.line(frame,(x,484),(x,547),color,3)
   y=543+(15 if on else 0)
   cv2.rectangle(frame,(x-124,y),(x+124,y+170),rgb('#17323f'),-1)
   cv2.rectangle(frame,(x-124,y),(x+124,y+170),color,3)
   cv2.putText(frame,'K'+str(idx+1),(x-45,y+106),cv2.FONT_HERSHEY_DUPLEX,2,color,3,cv2.LINE_AA)
 if i in [23,24]:
  for n,w in enumerate(([317,450] if i==23 else [451,394])):
   cv2.line(frame,(1250,779+48*n),(1250+round(w*ease(u*2.4-.35*n)),779+48*n),rgb(grey if not n else jade),15)
 if i in [27,28]:
  for k in range(7):cv2.line(frame,(117,354+58*k),(1090,354+58*k),(32,65,81),1)
  pts=[(120,657),(280,657),(280,407),(368,407),(368,657),(733,657),(733,407),(1090,407)]
  cv2.polylines(frame,[np.array(pts)],False,rgb('#426470'),6)
  limit=int(378+339*u) if i==27 else int(720+366*u)
  cv2.polylines(frame[:,:limit],[np.array(pts)],False,rgb(jade),6)
  cv2.circle(frame,(limit,657 if limit<733 else 407),14,rgb(gold),-1,cv2.LINE_AA)
 if 33<=i<=36:
  a=t*1.8
  cv2.circle(frame,(560+int(169*math.sin(a)),534+int(285*math.cos(a))),10,rgb(white),-1,cv2.LINE_AA)
 if i in [22,37,38,45]:
  y=185+round(671*ease(u));cv2.line(frame,(85,y),(1184,y),rgb(jade),3)
 if i in [0,2,49,50]:
  for x,y,s,o in stars:
   X=int((x+t*s*4)%W);Y=int((y-t*s*4)%H)
   if abs(X-960)>400 or i==0:
    c=(.52+.45*math.cos(t*1.9+o))
    cv2.circle(frame,(X,Y),int(s),tuple(int(z*c) for z in [234,212,162]),-1,cv2.LINE_AA)
 if i in [0,2,25,26,49,50]:
  # 星芒与镜头横向光晕
  x=int(938+64*math.sin(math.pi*u)) if i in [2,50] else int(70+1680*ease(u))
  y=235 if i in [2,50] else 771
  a=max(0,x-510);b=min(1920,x+510)
  box=frame[y-88:y+88,a:b]
  cv2.addWeighted(box,1,flare[:,a-x+510:b-x+510],math.sin(math.pi*u)**2,0,dst=box)
 if i not in [0,1,2,49,50]:
  x=int(90+1740*ease(u))
  cv2.line(frame,(90,139),(x,139),rgb('#4bafac'),2)
  cv2.circle(frame,(x,139),5,rgb(jade),-1,cv2.LINE_AA)
 return frame
yf,xf=np.mgrid[-88:88,-510:510]
flare=np.minimum(254,(np.exp(-(yf/4)**2-(xf/230)**2)*.55+np.exp(-(xf**2+yf**2)/1300)*.9+np.exp(-(xf/3)**2-(yf/31)**2)*.6)[:,:,None]*[217,179,117]).astype('uint8')
rng=np.random.default_rng(26)
stars=list(zip(rng.random(184)*W,rng.random(184)*H,rng.uniform(.5,3,184),rng.random(184)*6))
yy,xx=np.mgrid[-125:125,-125:125]
halo=(np.exp(-(xx**2+yy**2)/4300)[:,:,None]*[180,88,23]).astype('uint8')
# 转场使用斜向掠光、方向模糊和短暂曝光提升。
def wipe(im,v):
 x=int(W*(-.45+1.9*ease(v)))
 c=math.sin(math.pi*v)**2
 if c>.02:im=cv2.blur(im,(int(25*c)*2+1,1))
 for offset,width,col in [(0,185,(10,43,51)),(-38,26,rgb(jade)),(-82,5,rgb(gold)),(194,5,rgb(white))]:
  x0=x+offset
  cv2.fillConvexPoly(im,np.array([(x0+171,0),(x0+171+width,0),(x0-171+width,H),(x0-171,H)]),col,cv2.LINE_AA)
 return cv2.convertScaleAbs(im,alpha=1+.19*c,beta=16*c)
def frame_at(t):
 i=bisect.bisect_right(marks,t)-1
 u=(t-marks[i])/(marks[i+1]-marks[i])
 sub=(i-29)*2+int(u>=.5) if i in [29,30] else 0
 im=scene(i,sub).copy()
 im=dynamic(im,t,i,u)
 if i not in [11,12,13,14,15]:
  scale=1+.029*(ease(u) if i%2 else 1-ease(u))
  im=cv2.warpAffine(im,cv2.getRotationMatrix2D((960,540),0,scale),(W,H))
 # 保持切换时文字清晰，前后句独立起落。
 for j in [i,i+1]:
  if j>0 and j<len(cue) and (cue[j-1][0]!=cue[j][0] or j in [1,2,8,10,13,15,18,23,27,31,36,46,48,50]):
   if abs(t-marks[j])<.275:im=wipe(im,(t-marks[j]+.275)/.55)
 im[964:]=0
 if cue[i][2]<=t<cue[i][3]:im[964:]=title(i)
 cv2.line(im,(0,960),(int(W*t/210),960),rgb(gold),3)
 if t<.45 or t>209.35:im=cv2.convertScaleAbs(im,alpha=ease(min(t/.45,(210-t)/.65)))
 return im
if __name__=='__main__':
 if len(sys.argv)>2:
  for i in map(int,sys.argv[2:]):
   frame=frame_at((marks[i]+marks[i+1])/2)
   Image.fromarray(frame).resize((600,338)).save(work/f's{i}.jpg',quality=90)
 else:
  proc=subprocess.Popen([ff,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-s','1920x1080','-pix_fmt','rgb24','-r','50','-i','-','-c:v','libx264','-threads','6','-preset','veryfast','-crf','16','-pix_fmt','yuv420p',str(work/'film.mp4')],stdin=subprocess.PIPE)
  for j in range(10500):
   if j%500==0:print(j,flush=True)
   proc.stdin.write(memoryview(frame_at(j/50)))
  proc.stdin.close()
  if proc.wait():raise RuntimeError('渲染失败')
