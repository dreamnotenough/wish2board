"""生成板层展开片头、结尾、发光走线扫掠与转场音效。"""
import subprocess, math, re, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from film_board import Engine
from live_film import assets, demo, ff, run, fontdir

W,H=1920,1080
RATIO=1.017
INTRO=3.8
OUTRO=5.5
end=INTRO+294.6/RATIO
def ease(u):
    v=min(1,max(0,u))
    return v*v*(3-2*v)
def title(im,x,y,s,n,col,latin=False):
    font=ImageFont.truetype(str(fontdir/('segoeuib.ttf' if latin else 'msyhbd.ttc')),n)
    ImageDraw.Draw(im).text((x,y),s,fill=col,font=font,anchor='lm')
def render(path,n,func,alpha=False):
    opts=['-c:v','qtrle'] if alpha else ['-c:v','libx264','-preset','veryfast','-crf','14','-pix_fmt','yuv420p']
    cmd=[ff,'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba' if alpha else 'rgb24','-s','1920x1080','-r','50','-i','-',*opts,str(path)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for j in range(n):proc.stdin.write(func(j/(n-1)).tobytes())
    proc.stdin.close()
    assert proc.wait()==0

def cut(u):
    im=Image.new('RGBA',(W,H))
    g=ImageDraw.Draw(im)
    x=-650+3650*ease(u)
    for off,w,color in [(0,190,(69,239,211,70)),(30,38,(164,255,233,230)),(-210,260,(5,30,40,246)),(-263,4,(251,194,116,255)),(-384,40,(62,210,192,120))]:
        z=x+off
        g.polygon([(z,0),(z+w,0),(z+w-332,H),(z-332,H)],fill=color)
    for i in range(12):
        y=67+84*i;z=x-y*.307-280
        v=z-110-(i*97)%420
        g.line([(z,y),(v+56,y),(v,y+56),(v-91,y+56)],fill=(100,246,226,round(190*math.sin(math.pi*u))),width=3)
        g.ellipse((v-99,y+48,v-83,y+64),fill=(190,255,251,round(240*math.sin(math.pi*u))))
    return im

def titles(work):
    engine=Engine('B62')
    y,x=np.mgrid[:H,:W]
    light=np.exp(-((x-1390)**2+(y-490)**2)/460000)
    bg=Image.fromarray(np.stack([6+6*light,20+52*light,31+55*light],axis=-1).astype('uint8'))
    d=ImageDraw.Draw(bg)
    for a in range(20,W,42):
        for b in range(30,H,42):d.ellipse((a,b,a+2,b+2),fill='#24505b')
    def frame(u,closing=False):
        im=bg.copy()
        k=ease(u*1.78)
        a=1-k
        glow=Image.new('RGB',(W,H))
        pen=ImageDraw.Draw(glow)
        for j in range(16):
            h=39+j*65
            start=int(((u*1.55+j*.173)%1)*2680)-550
            pts=[(start-260,h),(start-74,h),(start,h-74),(start+135,h-74)]
            pen.line(pts,fill='#155859',width=3)
            pen.ellipse((start+129,h-80,start+141,h-68),fill='#5ef9dc')
        from PIL import ImageChops
        im=ImageChops.add(im,ImageChops.add(glow,glow.filter(ImageFilter.GaussianBlur(12))))
        board=engine.shot(-.82+.09*math.sin(3*u),.44-.34*u+.55*a,.65+.22*a,.444+.31*a,0,.18*(1-ease((u-.5)*2)) if closing else .17*k,6*u)
        im.paste(board,(0,0),board)
        shift=round(240*(1-ease(u*3.1)))
        words=Image.new('RGBA',(W,H))
        title(words,109-shift,266,'许愿台    /    嘉立创 EDA 专业版',38,'#8ff2ce')
        title(words,96-shift,428,'WishBoard',148,'#f2fbff',True)
        title(words,106-shift,586,'打开工程，动手改一版' if closing else '从一句话，到一块板',60,'#f2fbff')
        title(words,110-shift,735,'github.com/dreamnotenough/wish2board' if closing else '40 份工程    ·    2 / 4 / 6 层    ·    三维装配预览',32,'#ffd18c')
        title(words,110,958,'设计预览    /    未实物验证' if closing else 'B62    /    六层结构示意',27,'#acccd2')
        im.paste(words,(0,0),words)
        val=ease(u*10)*(1-ease((u-.84)/.16) if closing else 1-ease((u-.94)/.06))
        return Image.blend(Image.new('RGB',im.size),im,val)
    render(work/'opening.mp4',190,frame)
    render(work/'ending.mp4',275,lambda u:frame(u,True))
    render(work/'wipe.mov',32,cut,True)

def finish(work):
    work=Path(work)
    if not (work/'wipe.mov').exists():titles(work)
    raw=(work/'base.txt').read_text()
    chapters=[(0,'片头')]+[(INTRO+int(x)/1000/RATIO,t) for x,t in re.findall(r'START=(\d+).*?title=([^\n]+)',raw,re.S)]+[(end,'片尾'),(end+OUTRO,'结束')]
    meta=';FFMETADATA1\n'
    for (x,t),(y,_) in zip(chapters,chapters[1:]):
        meta+=f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={round(x*1000)}\nEND={round(y*1000)}\ntitle={t}\n'
    (assets/'chapters.txt').write_bytes(meta.encode())
    fx=np.zeros(round((end+OUTRO)*48000),dtype='f4')
    rng=np.random.default_rng(317)
    for j,(at,_) in enumerate(chapters[:-1]):
        t=np.arange(48000)/48000
        start=round(max(at-.32,0)*48000)
        wind=np.convolve(rng.normal(size=len(t)),np.ones(19)/19,mode='same')
        sound=wind*np.exp(-100*(t-.31)**2)*.094
        for f in ([220,330,440,660] if j in (0,18) else [740,1110]):
            sound+=np.sin(2*np.pi*f*t)*np.exp(-6*np.maximum(0,t-.31))*np.clip((t-.31)*100,0,1)*(.029 if j in (0,18) else .007)
        fx[start:start+48000]+=sound
    with wave.open(str(work/'fx.wav'),'wb') as w:
        w.setparams((1,2,48000,0,'NONE',''));w.writeframes((fx*32767).astype('<i2').tobytes())
    inputs=[]
    for f in ['opening.mp4','base.mp4','ending.mp4','wipe.mov',assets/'start.wav',assets/'end.wav','fx.wav',assets/'chapters.txt']:
        inputs+=['-i',work/f]
    marks=chapters[1:-1]
    graph=f"[1:v]setpts=(PTS-STARTPTS)/{RATIO},fps=50[main];[0:v][main][2:v]concat=n=3:v=1:a=0[v0];[3:v]split={len(marks)}"+''.join(f'[s{i}]' for i in range(len(marks)))+';'
    for i,(at,_) in enumerate(marks):
        graph+=f'[s{i}]setpts=PTS-STARTPTS+{round((at-.32)*50)}/50/TB[w{i}];[v{i}][w{i}]overlay=repeatlast=0:eof_action=pass[v{i+1}];'
    graph+=f'[4:a]loudnorm=I=-17:TP=-2:LRA=8,aresample=48000,adelay=460,apad,atrim=duration=3.8,asetpts=N/SR/TB[o];[1:a]atempo={RATIO},atrim=duration={end-INTRO},asetpts=N/SR/TB[m];[5:a]loudnorm=I=-17:TP=-2:LRA=8,aresample=48000,adelay=290,apad,atrim=duration=5.5,asetpts=N/SR/TB[e];[o][m][e]concat=n=3:v=0:a=1[n];[n][6:a]amix=inputs=2:normalize=0,alimiter=limit=0.91:level=false,afade=out:st={end+4.7}:d=0.78,asetpts=N/SR/TB[a]'
    graph+=f';[v{len(marks)}]fps=50,trim=duration={end+OUTRO}[picture]'
    run(*inputs,'-filter_complex',graph,'-map','[picture]','-map','[a]','-map_chapters','7','-c:v','libx264','-threads','8','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','faststart',demo/'wishboard-live.mp4')
