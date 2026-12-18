from pathlib import Path
import cv2,json,numpy as np,subprocess,imageio_ffmpeg,wave
import sys
p=Path(__file__).resolve().parents[1]/'docs/demo/stars'
lines=json.loads((p/'cue.json').read_text('utf8'))
v=np.frombuffer(wave.open(str(p/'voice.wav')).readframes(5040000),'<i2').astype(float)
for label in ('配乐版','无配乐版'):
 file=Path(sys.argv[1])/f'繁星若尘_许愿台_{label}.mp4'
 x=np.frombuffer(subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(),'-xerror','-loglevel','error','-i',str(file),'-map','0:a','-ar','24000','-ac','1','-f','s16le','-']),'<i2').astype(float)
 offsets=[];corr=[]
 for _,_,a,b in lines:
  l,r=round(a*24000),round(b*24000)
  m=cv2.matchTemplate(x[l-2400:r+2400].astype('f').reshape(-1,1),v[l:r].astype('f').reshape(-1,1),cv2.TM_CCORR_NORMED)
  offsets.append(abs(m.argmax()-2400));corr.append(m.max())
 print(file.name,len(lines),max(offsets),min(corr),len(x))
 assert len(lines)==51 and max(offsets)<=480 and min(corr)>.9
 cap=cv2.VideoCapture(str(file));assert cap.get(5)==50 and cap.get(7)==10500

 expect=np.zeros(10500,bool)
 for _,_,a,b in lines:expect[int(np.ceil(a*50)):int(np.ceil(b*50))]=True
 actual=[]
 while True:
  ok,img=cap.read()
  if not ok:break
  actual.append((img[980:1055,110:1810,1]>152).sum()>200)
 print('帧数与不一致帧',len(actual),np.flatnonzero(expect!=actual)[:20])
 assert np.array_equal(expect,actual)
