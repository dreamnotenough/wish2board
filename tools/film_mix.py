"""独立的人声、转场音效与原创合成器配乐。单镜头采样数按视频帧率对齐。"""
from pathlib import Path
import sys,math,wave,os,subprocess,shutil
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt
import imageio_ffmpeg
ROOT=Path(__file__).resolve().parents[1];SRC=Path(os.getenv('WISH_SOUND',ROOT/'docs/demo/v4'))
TMP=Path(os.environ.get('WISH_FILM',ROOT.parent/'studio/film'));TMP.mkdir(exist_ok=True,parents=True)
FF=imageio_ffmpeg.get_ffmpeg_exe()
rate=24000
def frames(i):
 r,s=wavfile.read(SRC/f'{i:02}.wav')
 assert r==rate
 return round((len(s)/r+1.1)*50)
def compose():
 rng=np.random.default_rng(357)
 cuts=[frames(i)*480 for i in range(1,19)]
 size=sum(cuts);vo=np.zeros(size,'f');fx=np.zeros((size,2),'f');bed=fx.copy()
 at=0
 def add(buf,j,s,p=.5):
  j=int(j);s=s[:len(buf)-j]
  if len(s):
   buf[j:j+len(s),0]+=s*math.sqrt(1-p);buf[j:j+len(s),1]+=s*math.sqrt(p)
 def clock(sec):return np.arange(round(sec*rate))/rate
 def hz(m):return 440*2**((m-69)/12)
 sin=lambda t:np.sin(2*np.pi*t)
 for i,n in enumerate(cuts,1):
  _,a=wavfile.read(SRC/f'{i:02}.wav')
  a=sosfilt(butter(2,75,'highpass',fs=rate,output='sos'),a.astype(float)/32768)
  a*=.105/np.sqrt(np.mean(a**2));a=np.tanh(1.14*a)
  j=at+round(.28*rate);vo[j:j+len(a)]=a
  t=clock(1.8)
  if i in (1,3,7,10,13,14,16,17,18):
   add(fx,at,.123*sin(45*t-1.7*np.exp(-27*t))*np.exp(-4*t)*np.minimum(1,t/.02))
   noise=sosfilt(butter(3,[440,2600],'bandpass',fs=rate,output='sos'),rng.normal(0,.054,len(t)))
   add(fx,max(0,at-int(.42*rate)),noise*np.exp(-((t-.44)/.19)**2),.68)
  for z in ({11:[3.2,4.7],12:[.65,2.3],14:[2,2.25,2.5,2.75],17:[.4,.9,1.4,1.9]}.get(i,[])):
   add(fx,at+z*rate,.045*(sin(1046*t)+sin(1568*t)*.48)*np.exp(-24*t)*np.minimum(1,t/.003),.34)
  at+=n
 # 每分钟 96 拍，四组开放和弦随主题推进。
 beat=60/96
 for bar in range(math.ceil(size/rate/(beat*4))):
  root=[38,34,41,36][bar%4];minor=bar%4==0
  chord=[root,root+12,root+15 if minor else root+16,root+19,root+26]
  start=round(bar*4*beat*rate)
  t=clock(4.6)
  for j,note in enumerate(chord):
   f=hz(note)
   env=(1-np.exp(-3*t))*np.exp(-.45*t)*np.minimum(1,(4.6-t)/1.7)
   s=env*(sin(t*f)+.38*sin(t*f*1.005)+.11*sin(t*f*2))*(.035 if j==0 else .017)
   add(bed,start,s,[.5,.28,.78,.56,.43][j])
  for j in range(8):
   a=start+int(j*beat*.5*rate)
   if a>=size:break
   if j%4==0:
    add(bed,a,.052*sin(55*t-1.2*np.exp(-28*t))*np.exp(-10*t)*np.minimum(1,t/.008))
   if j in [0,3,5,7] and bar%8 not in [2,3]:
    f=hz(chord[[1,2,3,4,3,2,3,2][j]]+12)
    s=.021*(sin(f*t)+.22*sin(2*f*t))*np.exp(-3.8*t)*np.minimum(1,t/.012)
    add(bed,a,s,.2+j*.08)
    if a+rate<size:add(bed,a+.46875*rate,s*.24,.81-j*.07)
 for a in (bed,fx):
  a[-rate*3:]*=np.linspace(1,0,rate*3)[:,None]
 for name,sound in [('music',bed),('dry',vo[:,None]+fx),('mix',vo[:,None]+fx+bed)]:
  wavfile.write(TMP/(name+'.wav'),rate,np.int16(np.clip(sound,-1,1)*32767))
 print('时长',size/rate,'秒，总帧数',size//480)
def movie():
 listing=TMP/'timeline.txt';listing.write_text(''.join(f"file '{i:02}.mp4'\n" for i in range(1,19)),'utf8')
 for mode in ('mix','dry'):
  subprocess.run([FF,'-loglevel','error','-y','-f','concat','-safe','0','-i',listing,'-i',TMP/(mode+'.wav'),'-map','0:v','-map','1:a','-c:v','copy','-af','loudnorm=I=-16:TP=-1.7:LRA=8','-ar','48000','-c:a','aac','-b:a','192k','-movflags','+faststart',TMP/(mode+'.mp4')],check=True)
if __name__=='__main__':
 if 'mix' in sys.argv:compose()
 if 'movie' in sys.argv:movie()
