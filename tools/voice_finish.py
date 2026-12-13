"""温和降低预设合成声的音高，保留气口，现场录屏段预留足够观看时间。"""
from pathlib import Path
import sys,time
from scipy.io import wavfile
from scipy.signal import resample_poly
import numpy as np
dst=Path(__file__).resolve().parents[1]/'docs/demo/v4'
for i in range(1,19):
 p=Path(sys.argv[2] if len(sys.argv)>2 and i in (9,15) else sys.argv[1])/f'{i:02}.wav'
 for _ in range(100):
  if p.exists() and p.stat().st_size>1000:break
  time.sleep(2)
 sr,a=wavfile.read(p)
 assert sr==24000
 # 降约半个半音，时长增加约 3.1%。
 b=resample_poly(a.astype(float),100,97)
 tail=max(0,round(sr*{10:9.6,11:7.8,12:8.7}.get(i,0))-len(b))
 wavfile.write(dst/p.name,sr,np.pad(np.clip(b,-32767,32767).astype(np.int16),(0,tail)))
