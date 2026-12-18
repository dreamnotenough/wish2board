"""将成片字幕像素与单层模板逐帧比对，同时查找播放器可能加载的外挂字幕。"""
from pathlib import Path
import sys,subprocess
import numpy as np
from PIL import Image
from stars_film import title, cue, ff

def check(path):
    sidecars=[f for f in path.parent.iterdir() if f.suffix.lower() in ('.srt','.ass','.ssa','.vtt','.sub')]
    if sidecars: raise ValueError(f'请隔离同目录字幕 {sidecars}')
    meta=subprocess.run([ff,'-i',str(path)],capture_output=True).stderr
    if b'Subtitle:' in meta: raise ValueError('发现额外字幕轨')
    refs=[np.asarray(Image.fromarray(title(i)).convert('L').resize((960,58)))>135 for i in range(len(cue))]
    blank=np.zeros_like(refs[0])
    cmd=[ff,'-v','error','-xerror','-i',str(path),'-an','-vf','crop=1920:116:0:964,scale=960:58,format=gray','-f','rawvideo','-']
    ids=np.full(10500,-1)
    for i,(_,_,a,b) in enumerate(cue):ids[int(np.ceil(a*50)):int(np.ceil(b*50))]=i
    worst=1.
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        for j,i in enumerate(ids):
            data=proc.stdout.read(blank.size)
            if len(data)!=blank.size:raise ValueError(f'帧数不足 {j}')
            got=np.frombuffer(data,dtype='u1').reshape(blank.shape)>135
            ref=blank if i<0 else refs[i]
            score=np.count_nonzero(got&ref)/max(1,np.count_nonzero(got|ref)) if i>=0 else float(not got.any())
            if score<worst:worst=score;frame=j
        if proc.stdout.read() or proc.wait():raise ValueError('帧数异常或解码失败')
    print(path, '10500 帧，单层模板最低交并比', round(worst,4),'帧号',frame if worst<1 else '-',flush=True)
    if worst<.88:raise ValueError('字幕与单层模板差异较大')
if __name__=='__main__':
    for p in sys.argv[1:]:check(Path(p))
