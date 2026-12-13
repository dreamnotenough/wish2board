"""在隔离浏览器操作本地试算页并录制，不依赖个人浏览器和已登录账户。"""
import sys,threading,subprocess as sp,time,re,math
from pathlib import Path
from PIL import Image,ImageDraw
from playwright.sync_api import sync_playwright
from demo_v2 import TMP,SRC,ROOT,FF,txt,wrap,bg,mint,F
sys.path.insert(0,str(ROOT/'agent'))
import workbench as w

server=w.ThreadingHTTPServer(('127.0.0.1',0),w.Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
def call(*args):
    sp.run([FF,'-loglevel','error','-y',*map(str,args)],check=True)

def duration(path):
    text=sp.run([FF,'-i',str(path)],stderr=sp.PIPE).stderr.decode(errors='replace')
    h,m,s=re.search(r'Duration: (\d+):(\d+):([\d.]+)',text).groups()
    return float(s)+60*int(m)+3600*int(h)

def record(browser,index,caption):
    voice=SRC/f'{index}.mp3'
    length=math.ceil((duration(voice)+1.15)*F)/F
    size=dict(width=1440,height=810)
    context=browser.new_context(viewport=size,record_video_dir=TMP/'capture',record_video_size=size)
    page=context.new_page()
    started=time.monotonic()
    page.goto('http://127.0.0.1:'+str(server.server_port))
    page.wait_for_selector('#result b')
    page.add_style_tag(content='*{scroll-behavior:smooth}')
    page.evaluate("""()=>{
      const cursor=document.createElement('div');document.body.append(cursor);
      cursor.style.cssText='position:fixed;width:26px;height:26px;border-radius:50%;border:3px solid #ffb55c;background:#ffba6388;pointer-events:none;z-index:99999;transform:translate(-50%,-50%)';
      addEventListener('mousemove',e=>{cursor.style.left=e.clientX+'px';cursor.style.top=e.clientY+'px'});
      addEventListener('mousedown',()=>cursor.animate([{scale:1.9},{scale:1}],{duration:400}));
    }""")
    page.mouse.move(510,110)
    if index==18:page.locator('#report').evaluate("a=>a.target='_self'")
    def at(t):
        page.wait_for_timeout(max(10,int(1000*(started+t-time.monotonic()))))
    def click(selector):
        bb=page.locator(selector).bounding_box()
        page.mouse.move(bb['x']+bb['width']/2,bb['y']+bb['height']/2,steps=21)
        page.wait_for_timeout(210)
        page.mouse.click(bb['x']+bb['width']/2,bb['y']+bb['height']/2)
    if index==16:
        at(2);click('#sch');page.wait_for_selector('img[src="/A/sch.png"]')
        at(5);click('#pcb')
        at(7);page.mouse.move(371,410,steps=36)
    if index==17:
        at(.9);click('#hz');page.keyboard.press('Control+a')
        page.keyboard.type('0.5',delay=240)
        at(3.2);click('#tp')
        at(4.7);click('#run')
        page.get_by_text('21 个器件',exact=False).wait_for(timeout=4000)
        assert '0.48 Hz' in page.locator('#result').inner_text()
        at(6.3);page.mouse.move(409,586,steps=22)
    if index==18:
        at(.65);click('[data-k="B"]')
        page.get_by_text('21 个器件',exact=False).wait_for(timeout=4000)
        at(2.3);click('#report')
        page.locator('h1').filter(has_text='案例 B').wait_for(timeout=5000)
        at(4.3);page.get_by_text('改版差异',exact=True).evaluate("e=>e.scrollIntoView({behavior:'smooth'})")
        at(7.3);page.get_by_text('电源与偏置核算',exact=True).evaluate("e=>e.scrollIntoView({behavior:'smooth'})")
    at(length+.85)
    video=page.video
    context.close()
    source=video.path()
    overlay=Image.new('RGB',(1920,1080),bg)
    d=ImageDraw.Draw(overlay)
    txt(d,145,27,'实际操作   /   本地试算与验收',30,mint,True)
    txt(d,1760,27,f'{index-15}   /   3',30,mint,True,True,'rt')
    mid=min((i+1 for i,c in enumerate(caption) if c in '，。' and i<len(caption)-1),key=lambda i:abs(len(caption)/2-i))
    for n,line in enumerate([caption[:mid],caption[mid:]]):
        txt(d,960,972+n*54,line,39,'white',True,False,'mm')
    overlay.save(TMP/f'live{index}.png')
    call('-loop','1','-framerate','24','-i',TMP/f'live{index}.png','-ss','0.60','-i',source,'-i',voice,
         '-filter_complex','[1:v]scale=1536:864:flags=lanczos[vid];[0:v][vid]overlay=192:72:repeatlast=1[out]',
         '-map','[out]','-map','2:a','-af','adelay=260:all=1,apad','-t',length,'-r',24,'-c:v','libx264','-threads',5,
         '-pix_fmt','yuv420p','-crf',16,'-preset','veryfast','-c:a','aac','-b:a','160k',TMP/f'{index}.mp4')
    call('-ss',6.8,'-i',TMP/f'{index}.mp4','-frames:v',1,'-vf','scale=720:405',TMP/f'{index}.png')
    print(index,length,flush=True)

if __name__=='__main__':
    with sync_playwright() as p:
        b=p.chromium.launch()
        for i,s in enumerate((SRC/'live.txt').read_text('utf-8-sig').splitlines(),16):
            if not (TMP/f'{i}.mp4').exists():record(b,i,s)
        b.close()
    server.shutdown()
    order=[*range(11),16,17,18,11,12,13,14]
    (TMP/'full.txt').write_text('\n'.join(f"file '{i:02}.mp4'" for i in order),'utf8')
    call('-f','concat','-safe',0,'-i',TMP/'full.txt','-c:v','copy','-af','loudnorm=I=-16:TP=-1.5:LRA=8','-ar',48000,'-c:a','aac','-b:a','160k','-movflags','+faststart',TMP/'full.mp4')
    print(duration(TMP/'full.mp4'))
