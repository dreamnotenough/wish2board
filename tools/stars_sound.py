"""按配音波形自动压低原创配乐。两版共享相同的人声与转场音轨。"""
from pathlib import Path
import numpy as np,json,sys,wave
from scipy.signal import butter,sosfilt
from scipy.ndimage import maximum_filter1d,gaussian_filter1d
work=Path(sys.argv[1])
base=Path(__file__).resolve().parents[1]/'docs/demo/stars'
with wave.open(str(base/'voice.wav')) as f:
 sr=f.getframerate();v=np.frombuffer(f.readframes(f.getnframes()),'<i2').astype('f')/32768
T=len(v)/sr
rng=np.random.default_rng(671)
score=np.zeros((len(v),2),'f')
fx=score.copy()
def sec(n):return np.arange(int(n*sr),dtype='f')/sr
def put(target,t,s,pan=.5):
 start=round(sr*t)
 if start<0:s=s[-start:];start=0
 if start>=len(v):return
 s=s[:len(v)-start]
 target[start:start+len(s)]+=s[:,None]*np.sqrt([1-pan,pan])
def noise(t,hz):
 return sosfilt(butter(2,hz,fs=sr,btype='lowpass',output='sos'),rng.normal(0,1,len(t)))
cues=json.loads((base/'cue.json').read_text())
for i,(a,b) in enumerate(zip(cues,cues[1:]),1):
 if a[0]!=b[0] or i in [1,2,8,10,13,15,18,23,27,31,36,46,48,50]:
  at=(a[3]+b[2])/2
  t=sec(.76)
  envelope=np.exp(-51*(t-.33)**2)
  put(fx,at-.33,.052*noise(t,1580)*envelope,.26)
  put(fx,at-.30,.044*noise(t,2460)*envelope,.74)
  if a[0]!=b[0]:
   t=sec(.43)
   put(fx,at,.055*np.sin(2*np.pi*(55*t+1.7*(1-np.exp(-50*t))))*np.exp(-12*t))
for time in [cues[19][2]+x*.57 for x in range(5)]:
 t=sec(.042)
 put(fx,time,.05*(np.sin(6650*t)+noise(t,6200))*np.exp(-143*t))
# 96 拍，五声音阶拨弦与宽立体声铺底。
beat=60/96
harmony=[[38,45,53,60,64],[34,41,50,57,60],[41,48,55,57,64],[36,43,52,55,62]]
motif=[[69,72,74,76,74,69],[65,69,72,74,72,65],[69,67,65,60,65,69],[67,72,74,79,76,72]]
def pitch(n):return 440*2**((n-69)/12)
for bar in range(84):
 at=bar*beat*4;h=bar%4
 if bar>=82:h=0
 air=bar<5 or 17<=bar<25 or 55<=bar<62 or bar>=79
 for j,n in enumerate(harmony[h]):
  t=sec(3.63)
  env=np.minimum(1,t/.54)*np.clip((3.63-t)/1.17,0,1)
  for side in [-1,1]:
   w=2*np.pi*pitch(n)*t*(1+side*.0018)
   sig=np.sin(w+.15*np.sin(5*t))+.18*np.sin(2*w)+.07*np.sin(3*w)
   put(score,at,.029*sig*env,.5+side*.38)
 for j,off in enumerate([0,.75,1.5,2.5,3,3.5]):
  if (j in [1,4] and (air or bar%2)) or (bar>=81 and j>0):continue
  note=motif[h][j]-(12 if bar%8 in [5,6,7] else 0)
  t=sec(2.12);w=2*np.pi*pitch(note)*t
  env=(1-np.exp(-300*t))*np.exp(-3.55*t)
  sig=env*(np.sin(w+.7*np.exp(-22*t))+.43*np.sin(2.003*w)*np.exp(-6*t)+.17*np.sin(3.001*w)*np.exp(-11*t))
  at2=at+off*beat+rng.normal(0,.007)
  for tap in range(3):put(score,at2+tap*beat*.75,sig*.083*.31**tap,.21 if (j+tap)%2 else .79)
 if air:continue
 for j in range(4):
  t=sec(.42)
  if j in [0,2]:
   put(score,at+beat*j,.132*np.sin(2*np.pi*(48*t+1.4*(1-np.exp(-43*t))))*np.exp(-13*t))
  else:
   put(score,at+beat*j,.045*noise(t,4200)*np.exp(-30*t))
  t=sec(.11);x=rng.normal(size=len(t))
  put(score,at+beat*(j+.5),.018*np.diff(x,prepend=0)*np.exp(-55*t),.68)
for delay in [.079,.127,.249,.351]:
 n=round(sr*delay);score[n:]+=score[:-n,::-1]*.082
envelope=np.sqrt((v.reshape(-1,240)**2).mean(1))
follow=gaussian_filter1d(maximum_filter1d(envelope,22),8)
duck=np.repeat(np.interp(follow,[0,.06,.15],[.61,.30,.21]),240)
fade=np.minimum(1,np.minimum(np.arange(len(v))/(sr*1.25),np.arange(len(v))[::-1]/(sr*2.65)))
score*=((duck*fade)[:,None])
def save(name,a):
 with wave.open(str(work/(name+'.wav')),'wb') as f:
  f.setparams((2,2,sr,0,'NONE',''))
  f.writeframes((np.clip(a,-.92,.92)*32767).astype('<i2').tobytes())
 print(name,round(np.max(abs(a)),3),round(np.sqrt(np.mean(a*a)),4))
clean=v[:,None]+fx
save('dry',clean)
save('score',score)
save('wet',clean+score)
