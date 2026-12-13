"""将本次回放日志、原生截图与中文配音合成为横屏演示。"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
import subprocess as sp, math, re, json, csv, sys
import imageio_ffmpeg
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'docs/demo/v2'
TMP=Path(sys.argv[1]).resolve()
TMP.mkdir(exist_ok=True,parents=True)
FF=imageio_ffmpeg.get_ffmpeg_exe()
W,H,F=1920,1080,24
bg='#091722';panel='#122738';ink='#F5F4EB';muted='#A7C2CF';mint='#62F2CA';gold='#FFBA63'
@lru_cache(None)
def font(size,bold=False,mono=False):
    return ImageFont.truetype('C:/Windows/Fonts/'+('consola.ttf' if mono else 'msyhbd.ttc' if bold else 'msyh.ttc'),size)
def txt(d,x,y,t,size=36,color=ink,bold=False,mono=False,anchor='lt'):
    d.text((x,y),str(t),font=font(size,bold,mono),fill=color,anchor=anchor)
def rect(d,box,color=panel,r=22):
    d.rounded_rectangle(box,r,fill=color)
def read(k,path='out/finish-note.json'):
    return json.loads((ROOT/'cases'/k/path).read_text('utf8'))
def img(k,s):
    return Image.open(ROOT/'cases'/k/'out'/(s+'.png')).convert('RGB')
def fit(im,src,box):
    x,y,a,b=box
    src=src.copy()
    src.thumbnail((a-x,b-y),Image.Resampling.LANCZOS)
    if src.width<a-x and src.height<b-y:
        u=min((a-x)/src.width,(b-y)/src.height)
        src=src.resize((round(src.width*u),round(src.height*u)),Image.Resampling.LANCZOS)
    im.paste(src,((x+a-src.width)//2,(y+b-src.height)//2))
def wrap(s,n):
    buf=''
    for ch in s:
        if len(buf)>=n and ch not in '，。、？。':
            yield buf
            buf=''
        buf+=ch
    if buf:yield buf

titles=['把一句愿望，做成一块板','从一句话开始','把需求拆成可检查的条件','六个本地模型，同一道题','运行一次完整的生成流程','先看电源和芯片是否匹配','低压定时与电源去耦','沿着电流方向看布局','检查通过后，仍要读警告','第二次许愿','放慢节奏，保留原有布局','从制造文件反查内层','多层板还需要哪些复核？','不支持的愿望会怎样？','从案例 A 开始复现']
chapters=['愿望','解析','生成','验证','改版','边界']
chapter=[0,0,1,1,2,2,2,2,3,4,4,4,5,5,5]
def base(i):
    im=Image.new('RGB',(W,H),bg);d=ImageDraw.Draw(im)
    for x in range(32,W,48):
        for y in range(35,920,48):d.point((x,y),'#355266')
    for x in [88,107,126]:d.ellipse((x,60,x+11,71),fill=mint)
    txt(d,161,44,'DreamEDA  /  许愿台',34,ink,True)
    for j,n in enumerate(chapters):
        txt(d,1020+j*137,51,n,28,mint if j==chapter[i] else muted,j==chapter[i])
    d.line((88,111,1832,111),'#2A4456',2)
    txt(d,88,151,titles[i],64,ink,True)
    txt(d,1820,165,f'{i+1:02}   /   15',32,muted,False,True,'rt')
    def rows(lines,x=1030,y=335,step=135):
        for j,(a,b) in enumerate(lines):
            y0=y+j*step
            txt(d,x,y0,a,28,mint,True)
            txt(d,x,y0+45,b,41,ink,True)
    if i in (0,7,10,14):
        fit(im,img('B' if i==10 else 'A','pcb').crop((22,65,1108,785)),(80,254,1005,880))
        q={0:[('案例 A','单节锂电呼吸灯'),('工具','嘉立创 EDA 专业版'),('交付','工程、检查记录、制造文件')],
           7:[('01    左上','USB-C  接口与四个固定槽'),('02    中部','锂电充电与电池座'),('03    右侧','TLC555  与发光二极管')],
           10:[('C5    定时电容','4.7 µF   →   10 µF'),('理论频率','1.02 Hz   →   0.48 Hz'),('TP1    输出测试点','OUT    /    (1110, 320) mil'),('锁定检查','板框和原有器件位置不变')],
           14:[('开源工程','github.com/dreamnotenough'),('仓库','wish2board'),('复现入口','README.md    /    cases/A')]}
        rows(q[i],1060,292 if i==10 else 345,137 if i==10 else 157)
        if i==14:txt(d,1060,812,'#嘉立创EDAAI生态热身赛',34,mint,True)
    elif i in (1,9,13):
        k={1:'A',9:'B',13:'C'}[i]
        rect(d,(88,275,1832,875))
        txt(d,146,337,'cases/'+k+'/wish.md',34,mint,False,True)
        s=(ROOT/'cases'/k/'wish.md').read_text('utf8').strip()
        y=452
        for line in s.splitlines():
            for piece in wrap(line,33):
                txt(d,146,y,piece,48,ink,True)
                y+=80
        if i==13:
            txt(d,146,665,'拒绝生成   /   功能未实现，超出预算筛选范围',40,gold,True)
            txt(d,146,761,'保留拒单记录    cases/C/refusal.json',34,muted)
        else:txt(d,146,775,'读取已保存的需求契约' if i==1 else '改版约束    /    板框 · 器件位置 · 安装孔（本板无安装孔）',32,muted)
    elif i==2:
        fit(im,img('A','sch').crop((65,155,1645,960)),(80,274,1165,863))
        rows([('01','USB-C  取电'),('02','TP4056  充电'),('03','TLC555  定时'),('04','LED  驱动')],1240,300,130)
        txt(d,1240,818,'15 元为预算上限，待询价',31,gold)
    elif i==3:
        data=list(csv.DictReader((ROOT/'datasets/local-recheck.csv').read_text('utf-8-sig').splitlines()))
        for j,q in enumerate(data):
            y=273+j*87
            rect(d,(88,y,1832,y+74))
            txt(d,125,y+20,q['model'],34,ink,False,True)
            txt(d,785,y+18,'首次解析通过' if q['ok']=='True' else '未通过',32,mint)
            length=float(q['first_latency_s'])
            rect(d,(1120,y+28,1120+int(9*length),y+46),mint,9)
            txt(d,1760,y+19,f'{length:.2f} s',32,ink,False,True,'rt')
        txt(d,92,833,'另附 OpenAI Codex 会话契约，单独记录。此处只比较解析，不评估电路性能。',32,muted)
    elif i==4:
        rect(d,(88,263,1832,877),'#061018')
        txt(d,133,300,'PowerShell    /    真实命令与输出节选    /    加速回放',30,muted)
        for j,line in enumerate((SRC/'run.txt').read_text('utf8').splitlines()):
            txt(d,135,382+j*60,('> ' if not j else '')+line,30,mint if j in (0,5,6) else ink,False,True)
    elif i in (5,6):
        fit(im,img('A','sch').crop((70,552,858,953)),(88,283,1178,845))
        rows([('单节锂电工作区间','3.3 – 4.2 V'),('旧版    NE555','最低 4.5 V'),('新版    TLC555C','2 – 15 V')] if i==5 else [('电源去耦','100 nF  +  10 µF'),('定时网络','100 kΩ  ×  2   /   4.7 µF'),('标称振荡频率','1.44 / (300 kΩ × 4.7 µF)')],1220,329,157)
        txt(d,92,862,'资料来源    Texas Instruments    /    NE555、TLC555 数据手册',28,muted)
    elif i==8:
        a=read('A')
        for j,(title,number) in enumerate([('原理图引脚','60'),('PCB 焊盘',str(a['pads'])),('本地错误',str(a['errors'])),('本地警告',str(a['warnings']))]):
            x=88+j*441
            rect(d,(x,270,x+419,531))
            txt(d,x+39,312,title,34,muted)
            txt(d,x+35,378,number,98,gold if j==3 else mint,True)
        rows([('D007    空脚','复核 USB-C 未使用引脚与封装中的无网络焊盘'),('D010    槽孔','结合钻孔文件复查四个固定槽的方向和铜环宽度')],98,586,132)
    elif i in (11,12):
        a=read('E')
        for j,(key,q) in enumerate(a['planes'].items()):
            y=285+j*94
            color=mint if q['net']=='GND' else gold
            txt(d,94,y+9,key.split('.')[0],30,ink,False,True)
            rect(d,(355,y,355+int(5.55*q['coverage_pct']),y+50),color,8)
            txt(d,370,y+10,q['net'],27,bg,True)
            txt(d,961,y+9,str(q['coverage_pct'])+'%',30,color,True)
        rows([('案例 E    /    6 层','地平面与电池电源交替'),('Gerber 铜区','异网过孔中心命中  0'),('面积统计','区域面积占板框的比例')] if i==11 else [('客户端实际规则','双层板能力模板'),('已补充检查','线宽、孔径、孔距、铜区'),('待完成','多层工艺签核与实物测试')],1190,327,161)
    return im

def encode(i,voice,caption):
    path=TMP/f'{i:02}.mp4'
    info=sp.run([FF,'-i',str(voice)],capture_output=True).stderr.decode(errors='replace')
    a,b,c=re.search(r'Duration: (\d+):(\d+):([\d.]+)',info).groups()
    frames=math.ceil((3600*int(a)+60*int(b)+float(c)+.85)*F)
    im=base(i)
    proc=sp.Popen([FF,'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r',str(F),'-i','-','-i',str(voice),'-af','adelay=260:all=1,apad','-t',str(frames/F),'-c:v','libx264','-threads','5','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k',str(path)],stdin=sp.PIPE)
    for j in range(frames):
        t=j/frames
        cur=im.copy()
        d=ImageDraw.Draw(cur)
        if i in (1,9,13):
            # 按真实输入逐字显示，保留足够的完整阅读时间。
            limit=min(1,t/.4)
            k={1:'A',9:'B',13:'C'}[i]
            s=(ROOT/'cases'/k/'wish.md').read_text('utf8').strip()
            y=452
            count=round(limit*len(s))
            for line in s.splitlines():
                for piece in wrap(line,33):
                    if count<len(piece):
                        x=146+round(d.textlength(piece[:max(0,count)],font=font(48,True)))
                        d.rectangle((x,y-2,1812,y+60),panel)
                        if count>=0:d.rectangle((x,y,x+3,y+49),mint)
                    count-=len(piece)
                    y+=80
            if i==13 and t<.44:d.rectangle((120,645,1805,840),panel)
        elif i==3:
            for z in range(6):
                if t<.08*z:d.rectangle((86,270+87*z,1834,350+87*z),bg)
        elif i==2:
            x,y=[(125,329),(650,329),(125,583),(650,583)][min(3,int(t*4))]
            d.rounded_rectangle((x-22,y-28,x+472,y+217),12,outline='#02967F',width=6)
        elif i==6:
            d.rounded_rectangle((914,446,1147,779),10,outline='#008762',width=4)
        elif i==4 and t<.85:
            n=int(t/.85*8)
            d.rectangle((129,371+n*60,1818,872),'#061018')
            txt(d,135,380+n*60,'_',31,mint,True)
        elif i in (0,7,10):
            if i==10:cx,cy=(782,503) if t<.42 else (669,699)
            elif i==0:cx,cy=917,465
            else:cx,cy=[(226,379),(530,392),(699,570)][min(2,int(t*3))]
            r=39+int(9*math.sin(t*math.pi*8))
            d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=mint,width=5)
        elif i==11:
            y=285+94*min(5,int(t*6))
            d.rounded_rectangle((82,y-12,1110,y+65),12,outline=ink,width=2)
        lines=list(wrap(caption,37))
        if len(lines)==2:
            idx=min((i+1 for i,c in enumerate(caption) if c in "，。？" and max(i+1,len(caption)-i-1)<=39),key=lambda i:abs(len(caption)/2-i),default=len(caption)//2)
            lines=[caption[:idx],caption[idx:]]
        for m,line in enumerate(lines):
            txt(d,960,970+(m-(len(lines)-1)/2)*56,line,40,ink,True,False,'mm')
        d.rectangle((0,1070,int(W*(i+t)/15),1080),mint)
        if j<8:
            cur=Image.blend(Image.new('RGB',cur.size,bg),cur,.35+.65*j/8)
        if j==int(frames*.91):cur.resize((480,270)).save(TMP/f'{i:02}.png')
        proc.stdin.write(cur.tobytes())
    proc.stdin.close()
    if proc.wait():raise RuntimeError(path)
    print(i,frames,flush=True)
    return path

if __name__=='__main__':
    clips=[]
    for i,t in enumerate((SRC/'narration.txt').read_text('utf8').splitlines()):
        path=TMP/f'{i:02}.mp4'
        if not path.exists() or str(i) in sys.argv[2:]:
            encode(i,SRC/f'{i+1:02}.mp3',t)
        clips.append("file '"+path.name+"'")
    (TMP/'list.txt').write_text('\n'.join(clips),'utf8')
    sp.run([FF,'-loglevel','error','-y','-f','concat','-safe','0','-i',str(TMP/'list.txt'),'-c:v','copy','-af','loudnorm=I=-16:TP=-1.5:LRA=8','-ar','48000','-c:a','aac','-b:a','160k','-movflags','+faststart',str(TMP/'demo.mp4')],check=True)
    contact=Image.new('RGB',(1440,1350))
    for i in range(15):contact.paste(Image.open(TMP/f'{i:02}.png'),(i%3*480,i//3*270))
    contact.save(TMP/'contact.png')
