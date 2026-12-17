"""按 B62 的 PCB 和 B42 的窗口实录生成仓库插图。"""
from film_board import Engine, ROOT, Image, ImageDraw, ImageFont
import subprocess
import imageio_ffmpeg

assets = ROOT/'docs/showcase'
assets.mkdir(exist_ok=True)
navy = '#081b24'
mint = '#80e6c8'
white = '#f4f8f5'
soft = '#a4c2c9'
gold = '#f0bf81'
im=Image.new('RGB',(1800,756),navy)
d=ImageDraw.Draw(im)
for x in range(16,1800,36):
    for y in range(16,756,36):
        d.ellipse((x,y,x+2,y+2),fill='#1a3942')
def txt(x,y,text,size,c=white,face='msyhbd.ttc'):
    d.text((x,y),text,fill=c,font=ImageFont.truetype('C:/Windows/Fonts/'+face,size),anchor='lm')
def line(points,c):
    d.line(points,fill=c,width=2)
e=Engine('B62',(2880,1620))
board=e.shot(-.88,.34,.77,0,.01,.235,.55)
assert board.getbbox()[3]<1620
board=board.crop(board.getbbox())
board.thumbnail((920,666),Image.Resampling.LANCZOS)
board.save(assets/'stack.png',optimize=True)
im.paste(board,(1258-board.width//2,365-board.height//2),board)
for j in range(3):
    y=99+j*12
    line([(78,y),(101,y-10),(125,y),(101,y+10),(78,y)],mint)
txt(154,111,'嘉立创 EDA    /    开源硬件工具',30,mint)
txt(68,259,'WishBoard',133,white,'segoeuib.ttf')
txt(77,400,'从一句需求到可编辑电路板',49)
txt(80,501,'原理图    /    PCB    /    网表复核    /    制造文件',28,soft)
line([(80,620),(618,620)],'#38505a')
txt(80,678,'40 份工程',32)
txt(306,678,'2 · 4 · 6 层',32)
txt(552,678,'MIT',32)
txt(1360,710,'B62    /    六层结构示意',26,gold)
im.save(assets/'cover.png',optimize=True)
# 使用窗口实录截取的小型循环预览，不包含账户和桌面。
args=[]
for j in range(1,4):
    args+=['-i',str(ROOT/f'docs/demo/live/screen{j}.mp4')]
graph=''.join(f'[{j}:v]trim=start=0.6:end=7.85,setpts=(PTS-STARTPTS)/2.6,scale=760:-2,setsar=1[s{j}];' for j in range(3))
graph+='[s0][s1][s2]concat=n=3:v=1:a=0,fps=9,split[v][p];[p]palettegen=stats_mode=diff[pal];[v][pal]paletteuse=dither=bayer:bayer_scale=4'
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-loglevel','error',*args,'-filter_complex',graph,'-loop','0',str(assets/'eda.gif')],check=True)
