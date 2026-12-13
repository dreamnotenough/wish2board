"""保留模型原始音高，保留气口，现场录屏段预留足够观看时间。"""
from pathlib import Path
import sys,time
from scipy.io import wavfile
from scipy.signal import resample_poly
import numpy as np
import os
dst=Path(os.getenv('WISH_SOUND',Path(__file__).resolve().parents[1]/'docs/demo/v4'))
for i in range(1,19):
 p=Path(sys.argv[2] if len(sys.argv)>2 and i in (9,15) else sys.argv[1])/f'{i:02}.wav'
 for _ in range(300):
  if p.exists() and p.stat().st_size>1000:break
  time.sleep(2)
 sr,a=wavfile.read(p)
 assert sr==24000
 # 仅淡化首尾，保留句内自然气口。
 b=a.astype(float);b[:120]*=np.linspace(0,1,120);b[-360:]*=np.linspace(1,0,360)
 tail=max(0,round(sr*{10:9.6,11:7.8,12:8.7}.get(i,0))-len(b))
 wavfile.write(dst/(p.stem+'.tmp'),sr,np.pad(np.clip(b,-32767,32767).astype(np.int16),(0,tail)))

 (dst/(p.stem+'.tmp')).replace(dst/p.name)
