"""使用前版成片及本轮三维取证照片重新剪辑。输入为 f59ad5f 的 wishboard-live.mp4。"""
from pathlib import Path
import math,subprocess,sys,tempfile,wave,re
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont
import imageio_ffmpeg

root=Path(__file__).resolve().parents[1]
demo=root/'docs/demo'
qc=demo/'inspection'
ff=imageio_ffmpeg.get_ffmpeg_exe()
mint='#78f1d8'
gold='#ffce7b'
pale='#c9dae5'
bg='#071822'
@lru_cache(None)
def font(size):
    return ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',size)
def label(im,x,y,s,n=38,color='white',anchor='lm'):
    ImageDraw.Draw(im).text((x,y),s,font=font(n),fill=color,anchor=anchor)
def smooth(t):
    return .5-.5*math.cos(math.pi*max(0,min(t,1)))
@lru_cache(20)
def slide(j,part):
    im=Image.new('RGB',(1920,1080),bg)
    d=ImageDraw.Draw(im)
    label(im,76,60,'WISHBOARD    /    嘉立创 EDA 专业版      •      工程复核',32,mint)
    label(im,1844,60,f'0{j+1}    /    04',32,mint,'rm')
    d.line((76,110,1844,110),'#25515d',2)
    if j==0:
        label(im,76,177,'40 份工程，逐板打开三维预览',50)
        keys='A B D E F G H I J K L M N O P Q R S T U V W X Y Z AA AB AC AD AE AF B21 B22 B23 B41 B42 B43 B61 B62 B63'.split()
        for i,k in enumerate(keys[part*10:part*10+10]):
            pic=Image.open(root/f'docs/3d/{k}.jpg')
            pic.thumbnail((334,268),Image.Resampling.LANCZOS)
            x=76+i%5*358;y=262+i//5*335
            im.paste(pic,(x,y))
            label(im,x,y+274,k,30,gold)
        label(im,960,980,'先看插座朝向，再检查引脚与相邻器件。',42,anchor='mm')
    elif j==1:
        pic=Image.open(root/'docs/3d/B42.jpg').resize((1170,850),Image.Resampling.LANCZOS)
        im.paste(pic,(64,126))
        label(im,1280,232,'B42   /   四层 CAN 采样板',39,mint)
        label(im,1280,350,'最小封装包络间距',42)
        label(im,1280,495,'0.4017 mm',58,pale)
        label(im,1280,716,'0.5736 mm',75,gold)
        label(im,1280,879,'调整后最近的是 C4 和 Y1',35)
        label(im,960,1007,'移开 C5 和 C9 后重新布线，过孔从 94 个减到 82 个。',40,anchor='mm')
    elif j==2:
        label(im,76,185,'A 板  /  USB-C 固定脚 J1.2',48)
        d.rounded_rectangle((360,265,822,937),231,fill=gold)
        d.rounded_rectangle((486,356,696,846),105,fill=bg)
        for y in [461,741]:d.ellipse((584,y-7,598,y+7),fill=mint)
        d.line((591,461,591,741),mint,3)
        for x,y,s in [(822,590,'0.60 mm'),(822,340,'1.40 mm')]:
            offset=696 if y==590 else 591
            d.line((offset,590 if y==590 else 356,890,y),mint,4)
            label(im,910,y,s,32,mint)
        label(im,1175,318,'制造文件回读',48)
        label(im,1175,451,'槽宽 0.60   /   全长 1.40 mm',36,pale)
        label(im,1175,580,'双面最小焊环下界',41)
        label(im,1175,712,'约 0.260 mm',63,gold)
        label(im,1175,846,'核对钻孔文件、顶层和底层铜箔',33,mint)
        label(im,960,1012,'长槽要分别核对两轴尺寸，再检查孔中心偏移。',40,anchor='mm')
    else:
        pic=Image.open(root/'cases/AA/out/sch.png').convert('RGB')
        pic=pic.crop((int(pic.width*.04),int(pic.height*.10),int(pic.width*.96),int(pic.height*.69)))
        pic.thumbnail((1170,785),Image.Resampling.LANCZOS)
        im.paste(pic,(65,204))
        label(im,1280,244,'AA    /    双输入或非门',40,mint)
        label(im,1280,406,'原理图网格提示',43)
        label(im,1280,528,'18   →   0',74,gold)
        label(im,1280,693,'26 个引脚',45)
        label(im,1280,790,'26 个焊盘',45)
        label(im,960,1005,'移动器件时同步移动线端，再比较原理图与 PCB 网表。',40,anchor='mm')
    return im

def segment(tmp,j,frames):
    file=tmp/f'audit{j}.mp4'
    if file.exists():return
    voice=qc/f'0{j+1}.wav'
    with wave.open(str(voice)) as w:dur=w.getnframes()/w.getframerate()
    rate=max(1,dur/(frames/50-.42))
    cmd=[ff,'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','50','-i','-','-i',str(voice),'-af',f'atempo={rate},loudnorm=I=-17:TP=-2:LRA=8,aresample=48000,adelay=200,apad','-t',str(frames/50),'-c:a','aac','-b:a','160k','-c:v','libx264','-threads','5','-crf','15','-preset','veryfast','-pix_fmt','yuv420p',str(file)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for i in range(frames):
        u=i/frames
        part=int(u*4) if j==0 else 0
        im=slide(j,part).copy()
        if j==0 and part and u*4-part<.11:
            x=int(1920*smooth((u*4-part)/.11))
            im.paste(slide(j,part-1).crop((x,220,1920,930)),(x,220))
        d=ImageDraw.Draw(im)
        if j==1:
            for y,w,c,t in [(564,351,pale,u*4),(807,502,gold,(u-.35)*4)]:
                d.line((1280,y,1280+round(w*smooth(t)),y),c,13)
        if j==2:
            a=2*math.pi*u
            x=591+math.sin(a)*175;y=601+math.cos(a)*285
            d.ellipse((x-12,y-12,x+12,y+12),fill='white')
        if j==3:
            y=204+int(556*smooth(u))
            d.line((65,y,1222,y),'#149788',5)
        d.line((76,110,76+int(1768*u),110),mint,4)
        if i<15 or i>=frames-15:
            t=(i+15 if i<15 else i-frames+15)/30
            x=int(-700+3400*smooth(t))
            for off,w,c in [(0,120,mint),(-280,257,'#123a4c'),(-300,8,gold)]:
                z=x+off;d.polygon([(z,0),(z+w,0),(z+w-366,1080),(z-366,1080)],fill=c)
        proc.stdin.write(im.tobytes())
    proc.stdin.close()
    if proc.wait():raise RuntimeError(file)

def finish(old,tmp):
    lengths=[428,506,510,456]
    for j,n in enumerate(lengths):segment(tmp,j,n)
    # 切点对齐 50 帧时间轴，保留原声与完整句子。
    slices=[(0,38.02),(64.26,85.18),(141.94,191.22),(202.26,217.06),(249.98,298.96)]
    chapters=[(0,'片头'),(3.8,'嘉立创专业版实录'),(10.88,'总线布线'),(18.9,'三维预览'),(26.54,'工作台试算'),(38.02,'40 板三维复核'),(46.58,'主控板间距'),(56.70,'固定槽焊环'),(66.90,'原理图归位'),(76.02,'打开工程'),(96.94,'电流检测与总线布线'),(114.64,'叠层与增量改版'),(146.22,'三款助手同题复测'),(153.70,'漏项与复测'),(161.02,'上电前检查'),(184.22,'本地部署'),(204.52,'片尾'),(210,'结束')]
    meta=';FFMETADATA1\n'
    for (x,t),(y,_) in zip(chapters,chapters[1:]):
        meta+=f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={round(x*1000)}\nEND={round(y*1000)}\ntitle={t}\n'
    marks=demo/'live/chapters.txt'
    marks.write_bytes(meta.encode())
    cmd=[ff,'-y','-loglevel','error','-i',str(old)]
    for j in range(4):cmd+=['-i',str(tmp/f'audit{j}.mp4')]
    cmd+=['-i',str(marks)]
    graph=[]
    for i,(a,b) in enumerate(slices):
        graph.append(f'[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS,setsar=1[v{i}]')
        graph.append(f'[0:a]atrim=start={a}:end={b},asetpts=N/SR/TB,afade=in:d=0.04,afade=out:st={b-a-.04}:d=0.04[a{i}]')
    for j,n in enumerate(lengths):
        graph.append(f'[{j+1}:v]setsar=1[v{j+5}]')
        graph.append(f'[{j+1}:a]atrim=duration={n/50},asetpts=N/SR/TB[a{j+5}]')
    graph.append(''.join(f'[v{i}][a{i}]' for i in [0,5,6,7,8,1,2,3,4])+'concat=n=9:v=1:a=1[out][aud]')
    cmd+=['-filter_complex',';'.join(graph),'-map','[out]','-map','[aud]','-map_chapters','5','-c:v','libx264','-crf','16','-threads','6','-preset','veryfast','-r','50','-c:a','aac','-b:a','160k','-movflags','faststart',str(demo/'wishboard-live.mp4')]
    subprocess.run(cmd,check=True)

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:finish(Path(sys.argv[1]),Path(td))
