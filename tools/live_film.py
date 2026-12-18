"""从本机录制的专业版窗口、三款助手的答复和原版完整视频生成参赛片。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import subprocess, tempfile, wave, os
import imageio_ffmpeg

demo = Path(__file__).resolve().parents[1] / 'docs/demo'
assets = demo / 'live'
ff = imageio_ffmpeg.get_ffmpeg_exe()
fontdir = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts'
def draw(im, x, y, line, size, color='#edf7fc', bold=False, anchor='lm'):
    font = ImageFont.truetype(str(fontdir/('msyhbd.ttc' if bold else 'msyh.ttc')), size)
    ImageDraw.Draw(im).text((x,y),line,fill=color,font=font,anchor=anchor)

mint = '#7ef5d8'
gold = '#ffd086'
heads = ['原理图','PCB 布线','三维预览','同题复测','复测追踪']
sides = [
    ('07','CAN 物理层','U5  收发器','R22  120 Ω','仅在总线端点装配'),
    ('4 层','B42 采样板','55 个器件','42 个网络','顶层追踪 CAN 线对'),
    ('3D','55 个器件已绑定','查看接口朝向','核对外壳尺寸','外形示意，待实物复核')]
captions = [('打开嘉立创专业版。','看这张四层板的原理图，左下角就是通信电路。'),
('切到电路板，找到右下角的收发器。','顺着这两根线，就能找到总线插座。'),
('转到三维视图，先看插座朝向。','再看芯片的第一脚，跟焊盘对不对得上。'),
('再换三个智能助手做同一组题。','周期两百五十毫秒，换算过来就是四赫兹。'),
('第三个助手漏了灯的驱动模块。','说清楚模块怎么分工，再试一遍，三题都对了。')]
def card(i):
    im=Image.new('RGBA',(1920,1080),'#081822')
    g=ImageDraw.Draw(im)
    draw(im,60,63,'WISHBOARD    /    '+('嘉立创 EDA 专业版    ·    B42 实录' if i<3 else '三款助手    /    需求解析'),32,mint,True)
    draw(im,1850,63,heads[i],36,anchor='rm')
    g.line((60,117,1860,117),fill='#254552',width=2)
    if i<3:
        g.rectangle((60,150,1403,951),fill=(0,0,0,0))
        for y,t,size,c in zip([307,417,590,675,849],sides[i],[83,39,35,35,30],[gold,'white',mint,mint,'white']):
            draw(im,1460,y,t,size,c,True)
    else:
        draw(im,76,206,'周期 250 毫秒，对应多少赫兹？' if i==3 else '格式合格，也可能漏掉一个模块',57,bold=True)
        if i==3:
            for j,(host,label,shot) in enumerate([('DeepSeek Harness','DeepSeek-V4.1-Flash Max','deep'),('TRAE CN','Seed-Code','seed')]):
                y=420+j*289
                draw(im,78,y-49,host,42,mint,True)
                draw(im,78,y+22,label,33)
                draw(im,78,y+91,'首轮  3 / 3',36,gold,True)
                im.paste(Image.open(assets/(shot+'.png')).resize((1090,234)),(755,y-105))
            draw(im,78,891,'三款均答对频率    /    1 ÷ 0.25 秒 = 4 Hz',39,gold)
        else:
            draw(im,78,333,'WorkBuddy    /    GLM-5.3-Flash',42,mint,True)
            draw(im,78,456,'首轮    0 / 3',53,gold,True)
            draw(im,78,541,'三题都缺少 led-driver',38)
            draw(im,78,682,'补充约定后    3 / 3',53,mint,True)
            draw(im,78,773,'定时与灯驱动需要分别声明',38)
            im.paste(Image.open(assets/'glm.png').resize((964,385)),(866,406))
            draw(im,866,347,'丙题复测答复  /  局部',31)
            draw(im,78,910,'评分只覆盖本组三题的字段与模块，不验证硬件功能。',33,mint)
    return im

def run(*args):
    subprocess.run([ff,'-y','-loglevel','error',*map(str,args)],check=True)

def produce(work):
    opts=['-c:v','libx264','-crf','16','-preset','veryfast','-threads','6','-pix_fmt','yuv420p','-r','50','-c:a','aac','-ar','48000','-ac','1']
    spans=[]
    for i in range(5):
        wav=assets/f'{i+1:02}.wav'
        with wave.open(str(wav)) as fp:
            dur=round((fp.getnframes()/fp.getframerate()+.55)*50)/50
        spans.append(round(dur*1000))
        bg=card(i)
        for j in range(2):
            pic=bg.copy()
            draw(pic,960,1011,captions[i][j],43,anchor='mm')
            pic.save(work/f'cap{j}.png')
        inputs=['-i',work/'cap0.png','-i',work/'cap1.png','-i',wav]
        split=dur*[.32,.49,.48,.46,.46][i]
        if i<3:
            inputs+=['-i',assets/f'screen{i+1}.mp4']
            filt=f'[3:v]setpts=PTS*{dur/8.6},fps=50,scale=1344:802,pad=1920:1080:60:150:color=black,tpad=stop_mode=clone:stop_duration=1[v];'
        else:
            filt='color=c=black:s=1920x1080:r=50[v];'
        filt+=f"[v][0:v]overlay=enable='lt(t,{split})'[b];[b][1:v]overlay=enable='gte(t,{split})',fade=in:d=0.16,fade=out:st={dur-.18}:d=0.18[out]"
        run(*inputs,'-filter_complex',filt,'-map','[out]','-map','2:a','-af','loudnorm=I=-16:TP=-1.5:LRA=8,adelay=170:all=1,apad','-t',dur,*opts,work/f'{i}.mp4')
        print(i,dur,flush=True)
    for i,(head,stat,caption) in enumerate([
        ('案例 A　/　呼吸灯','1 Hz  ·  4.7 μF','做呼吸灯的同学，想把节奏调快怎么办？'),
        ('目标改为 2 Hz','偏差约 9.1%  >  8%','在工作台改一下频率，再看定时电容。'),
        ('预算降到 1 元','低于筛选阈值','预算太低，程序会告诉你为什么做不了。')]):
        im=Image.new('RGB',(1920,1080),'#081822')
        im.paste(Image.open(assets/f'bench{i}.png').resize((1350,882)),(46,50))
        draw(im,1450,215,'工作台试算',39,mint,True)
        draw(im,1450,343,head,41,'white',True)
        draw(im,1450,438,stat,38,gold,True)
        draw(im,1450,675,['参数检查通过','频率超出容差','拒绝生成'][i],39,mint)
        draw(im,1450,764,'预览图为原始案例',30)
        draw(im,960,1003,caption,43,anchor='mm')
        im.save(work/f'trial{i}.png')
    run('-i',work/'trial0.png','-i',work/'trial1.png','-i',work/'trial2.png','-i',assets/'06.wav',
        '-filter_complex',"color=c=black:s=1920x1080:r=50[v];[v][0:v]overlay[a];[a][1:v]overlay=enable='gte(t,3.3)'[b];[b][2:v]overlay=enable='gte(t,7.3)',fade=in:d=0.14,fade=out:st=11.5:d=0.18[out]",
        '-map','[out]','-map','3:a','-af','loudnorm=I=-16:TP=-1.5:LRA=8,adelay=170:all=1,apad','-t','11.68',*opts,work/'c.mp4')
    base=demo/'wishboard-full.mp4'
    import review_film as rf
    rf.P=work
    for k in (4,6,7,8,10,11):
        rf.clip(k,False)
    for name,start,end in [('d',0,47.96),('e',58.64,105.68),('f',123.68,134.2),('g',145.04,167.04),('h',176.2,234.56)]:
        run('-ss',start,'-i',base,'-map','0:v','-map','0:a','-map_chapters','-1','-t',round(end-start,2),*opts,work/f'{name}.mp4')
    lead=sum(spans[:3])+11680
    extra=sum(spans)+11680
    marks=[(0,'嘉立创专业版实录'),(spans[0],'总线布线'),(sum(spans[:2]),'三维预览'),(sum(spans[:3]),'工作台变更与拒绝生成')]
    marks += [(lead+x,title) for x,title in [(0,'装配间距'),(26680,'打开工程'),(47960,'原理图与输入范围'),(66760,'接线与孔径'),(105680,'电流检测与总线布线'),(123680,'叠层与增量改版'),(155800,'本地模型'),(167040,'三款助手同题复测'),(167040+spans[3],'漏项与复测')]]
    marks += [(extra+x,title) for x,title in [(167040,'工程总览'),(176200,'制造文件与长槽'),(200520,'上电前检查'),(224120,'本地部署'),(244760,'结束')]]
    meta=';FFMETADATA1\n'
    for (x,title),(y,_) in zip(marks,marks[1:]):
        meta+=f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={x}\nEND={y}\ntitle={title}\n'
    (work/'marks.txt').write_bytes(meta.encode())
    (work/'list.txt').write_bytes(''.join(f"file '{k}.mp4'\n" for k in '0 1 2 c d long4 e long6 long7 f long8 g 3 4 long10 h long11'.split()).encode())
    run('-f','concat','-safe','0','-i',work/'list.txt','-i',work/'marks.txt','-map','0:v','-map','0:a','-map_chapters','1','-c','copy','-movflags','faststart',work/'base.mp4')
    (work/'base.txt').write_bytes(meta.encode())

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        produce(Path(tmp))
        from motion import finish
        finish(Path(tmp))
