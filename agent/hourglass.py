"""从灯距、驱动电流和时长生成四层 12 灯无源沙漏显示板。"""
import csv
import json
import os
import shutil
import subprocess
import time
import zipfile
from pathlib import Path
from device_values import apply,records
from nativepatch import ensure,export_native
from signalboard import E24
ROOT=Path(__file__).resolve().parents[1]
PINS=('IO1','IO2','IO3','IO4')
LAYERS=dict(zip(PINS,(1,15,16,2)))
EDGES=[(a,b) for a in PINS for b in PINS if a!=b]

def compose(d):
    spacing=float(d.get('pitch',11))
    current=float(d.get('ma',3))
    seconds=float(d.get('seconds',30))
    ensure(10<=spacing<=16 and 1<=current<=6 and 3<=seconds<=3600,'灯距 10 至 16 mm，峰值电流 1 至 6 mA，计时 3 至 3600 秒')
    # 保留电压、正向压降与电阻负偏差的余量。驱动器只允许一对输出有效。
    minimum=(3.465-1.8)*1000/(.95*current)
    res=min(n*m for m in (10,100) for n in E24 if n*m>=minimum)
    nominal=1300/res
    step=round(spacing/.0254)
    cx=step+330
    width=2*cx
    dy=max(243,round(step*.66))
    height=780+5*dy
    parts=[];sch={};pcb={};wires=[];ports=[];tracks=[];vias=[]
    taps={n:{} for n in PINS}
    def wire(net,a,b,terminal=None):
        wires.append(dict(net=net,points=[a,b],label=False))
        if terminal:ports.append(dict(net=net,at=terminal,kind='BI'))
    def trace(n,layer,*pts):
        tracks.append(dict(net=n,layer=layer,width=10,points=pts))
    roots={}
    for m in range(2):
        ref='J'+str(m+1)
        n1,n2=PINS[2*m:2*m+2]
        parts.append(dict(id=ref,ic='XH2.54-2PIN-直针',value='XH2.54-2P',pins={'1':n1,'2':n2}))
        px=cx+(-222 if m==0 else 222)
        pcb[ref]=[px,216,0]
        roots[n1]=px-49;roots[n2]=px+49
        sx=200+410*m
        sch[ref]=[sx,910,180]
        for n,y in [(n1,905),(n2,915)]:
            a=[sx+20,y]
            b=[sx+130,910+(25 if n==n2 else -25)]
            wires.append(dict(net=n,points=[a,[sx+65,y],[sx+65,b[1]],b],label=False))
            ports.append(dict(net=n,at=b,kind='BI'))
    idx=0
    layout=[]
    for row,total in enumerate((3,2,1,1,2,3)):
        for col in range(total):
            top,low=EDGES[idx];idx+=1
            mid=f'A{idx}';r=f'R{idx}';led=f'D{idx}'
            parts.extend([dict(id=r,symbol='RES',footprint='R0603',value=f'{res}R',pins={'1':top,'2':mid}),
                          dict(id=led,symbol='LED',footprint='LED0603',value='LED-R',polarity={'1':'+','2':'-'},pins={'1':mid,'2':low})])
            x=round(cx+(col-(total-1)/2)*step)
            y=height-190-row*dy
            layout.append([idx,x,y,top,low])
            pcb[r]=[x-129,y,0];pcb[led]=[x,y,180]
            l=x-214;h=x+92
            trace(top,1,[l,y],[x-158.66,y])
            trace(mid,1,[x-99.34,y],[x-31.1,y])
            trace(low,1,[x+31.1,y],[h,y])
            for net,t in [(top,l),(low,h)]:
                layer=LAYERS[net]
                if layer!=1:vias.append(dict(net=net,at=[t,y],drill=12,diameter=26))
                trace(net,layer,[t,y],[t,y+73])
                taps[net].setdefault(y+73,[]).append(t)
            sx=210+430*((idx-1)//6);sy=790-100*((idx-1)%6)
            sch[r]=[sx,sy,0];sch[led]=[sx+110,sy,0]
            wire(top,[sx-100,sy],[sx-20,sy],[sx-100,sy])
            wire(mid,[sx+20,sy],[sx+90,sy])
            wire(low,[sx+130,sy],[sx+210,sy],[sx+210,sy])
    for n,rows in taps.items():
        layer=LAYERS[n];px=roots[n]
        points=[[px,216],[px,384],[px-40,424],[89,424],[49,464]]
        for y,xs in sorted(rows.items()):
            points.append([49,y])
            trace(n,layer,[49,y],*[[x,y] for x in sorted(xs)])
        trace(n,layer,*points)
    design=dict(name='沙漏灯显示板',sheet='Schematic1',sheetNames=['P1'],frame={'titleBlock':True},
                board=dict(width=width,height=height,layers=4),parts=parts,
                sch=dict(place=sch,wires=wires,ports=ports),
                pcb=dict(place=pcb,mode='routed',tracks=tracks,vias=vias))
    summary=f'四层 · 12 颗红灯 · {width*.0254:.2f} × {height*.0254:.2f} mm · 每灯 {res} Ω · 标称瞬时 {nominal:.2f} mA · {seconds:g} 秒 · 需外接四路 3.3 V 三态 GPIO'
    return dict(ok=True,design=design,summary=summary,leds=layout,seconds=seconds,
                items=[[p['id'],p['value'],str(p['pins'])] for p in parts])

def generate(folder,plan,progress):
    design=plan['design']
    source=folder/'design.json'
    source.write_text(json.dumps(design,ensure_ascii=False,indent=2),'utf8')
    out=folder/'out'
    def run(script,*args):
        p=subprocess.run(['node',str(Path(os.environ['EASYEDA_SKILL'])/script),'--dir',str(out),*args],capture_output=True,encoding='utf8',timeout=600,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        s=p.stdout+p.stderr
        (folder/(script+'.log')).write_text(s,'utf8')
        ensure(p.returncode==0,s[-850:])
        return s
    progress('绘制十二条限流支路和四线接口，检查原理图')
    log=run('build.js','--design',str(source),'--allow-lint','--allow-drc')
    ensure('sch drc (client): 0 fatal / 0 error' in log and 'netcheck: OK' in log,'图纸或网表未通过')
    progress('按灯距放置二极管，为四条扫描线分配铜层')
    apply(folder)
    finish_labels(out,design)
    from multilayer_rules import apply_rules
    pcb=next(out.glob('pcb/*.epcb2'))
    apply_rules(pcb,json.loads((ROOT/'cases/D/out/export.json').read_text('utf8'))['value']['review']['expected'])
    proof=run('netcheck.js','--design',str(source))
    ensure('netcheck: OK' in proof,'四层网络未通过')
    (out/'netcheck.txt').write_text(proof,'utf8')
    check=run('drc.js','--clearance','6')
    (out/'drc.txt').write_text(check,'utf8')
    ensure('(0 error(s)' in check,'独立布线检查未通过')
    progress('复核多层板规则，回读阻值和实际制造层')
    result=export_native(out,folder/'export.js',{p['id']:p['value'] for p in design['parts'] if p['id'][0]=='R'})
    ensure(result['parts']==26,'物料表数量异常')
    run('eda.js','screenshot','--out',str(out/'shots'),'--doc','pcb')
    shutil.copy2(out/'shots/pcb.png',out/'pcb.png')
    result['warnings']=[r for r in check.splitlines() if r.startswith('warn ')]
    package_files(out,plan)
    return result


def finish_labels(out,design):
    from signalboard import tidy_sheet
    import hashlib
    tidy_sheet(out,design)
    p=next(out.glob('pcb/*.epcb2'))
    source=records(p)
    lines=[]
    ticket=max(h.get('ticket',0) for h,_,_ in source)
    for h,b,raw in source:
        if h.get('type')=='ATTR' and b.get('key')=='Designator' and b.get('value') in design['pcb']['place']:
            ref=b['value']
            x,y,_=design['pcb']['place'][ref]
            if ref[0] in 'RD':
                b.update(x=x-39,y=y+43 if ref[0]=='R' else y-86,angle=0,fontSize=34)
                raw=raw.partition('||')[0]+'||'+json.dumps(b,ensure_ascii=False,separators=(',',':'))+'|'
        lines.append(raw)
    for name,x,y in [('IO1  IO2',-222,49),('IO3  IO4',222,49)]:
        ticket+=1
        body=dict(partitionId='',groupId=0,layerId=3,x=design['board']['width']//2+x-109,y=y,text=name,fontFamily='default',fontSize=35,
                  strokeWidth=6,bold=0,italic=0,origin='LEFT_BOTTOM',angle=0,reverse=False,expansion=0,mirror=False,locked=False,zIndex=-1,specialColor=None)
        header=dict(type='STRING',ticket=ticket,id=hashlib.sha256(name.encode()).hexdigest()[:16])
        lines.append(json.dumps(header,separators=(',',':'))+'||'+json.dumps(body,separators=(',',':'))+'|')
    p.write_text('\n'.join(lines)+'\n','utf8')


def package_files(out,plan):
    with zipfile.ZipFile(out/'manufacture/gerber.zip') as z:
        for ext in ['.GTL','.G1','.G2','.GBL','.GKO','.DRL']:
            ensure(any(n.upper().endswith(ext) and z.getinfo(n).file_size>100 for n in z.namelist()),'缺少制造图层 '+ext)
    with (out/'led_map.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['灯号','X/mm','Y/mm','输出高','输出低','其余两脚'])
        for i,x,y,a,b in plan['leds']:
            w.writerow([f'D{i}',round(x*.0254,3),round(y*.0254,3),a,b,'高阻'])
    pairs=','.join('{'+a[-1]+','+b[-1]+'}' for a,b in EDGES)
    ms=round(plan['seconds']*1000)
    c='''/* 只提供扫描逻辑。外部主控须自行实现三态引脚回调，序号为 1 至 4。
   每 1 ms 调用一次。先释放上一对输出，留出消隐时间后再使能新一对。
   3.3 V GPIO，所有输入无上下拉，高阻为 -1，低为 0，高为 1。
   由同一定时中断连续调用，不可重入。暂停或到点可冻结 elapsed_ms，扫描继续。
   停止刷新前先调用 wb_blank。翻转时，调用方复位 elapsed_ms 并改变 reverse。 */
#include <stdint.h>
typedef void (*wb_pin)(uint8_t line, int state);
static const uint8_t lines[12][2]={PAIRS};
void wb_blank(wb_pin set) {
    for (uint8_t i=1;i<=4;i++) set(i,-1);
}
void wb_sand(uint32_t elapsed_ms, uint8_t reverse, wb_pin set, void (*blank_delay)(void)) {
    static const uint8_t release_order[6]={5,3,4,1,0,2};
    static const uint8_t fill_order[6]={10,9,11,7,8,6};
    uint32_t n=elapsed_ms>=DURATIONu ? 6u : elapsed_ms*6u/DURATIONu;
    static uint8_t next_slot=0;
    uint8_t slot=next_slot;
    next_slot=(uint8_t)((slot+1u)%6u);
    uint8_t lamp=slot<n ? fill_order[slot] : release_order[slot];
    if (reverse) lamp=11-lamp;
    wb_blank(set);
    blank_delay();
    set(lines[lamp][1],0);
    set(lines[lamp][0],1);
}
'''.replace('PAIRS',pairs).replace('DURATION',str(ms))
    (out/'hourglass.c').write_text(c,'utf8')
    (out/'驱动说明.md').write_text('# 四线扫描沙漏灯\n\n'+plan['summary']+'''

J1 脚 1、2 分别为 IO1、IO2，J2 脚 1、2 为 IO3、IO4。仅接同一台外部主控的四个独立三态 GPIO。本板无主控、电源输入或姿态传感器，切勿把接口当电源。四个铜层分别承载 IO1、IO2、IO3、IO4 主干，各灯串独立电阻。

驱动假设为 3.3 V ±5%，红灯正向压降标称 2.0 V、最低 1.8 V，电阻容差 5%。按最大供电和最小压降、电阻选值，板上一次仅允许一高一低，其余脚高阻。IO 额定电流、LED 反向耐压、最低亮度、漏光和串扰须按实际器件复核。六路分时扫描的平均电流约为峰值的六分之一，实际亮度须实测。封装 1 脚是发光二极管阳极，贴片前必须对照具体物料。

由同一个定时中断每毫秒调用一次 hourglass.c 的 wb_sand，外部程序实现引脚与消隐延时回调。计时暂停或到点时可以固定 elapsed_ms，仍要连续调用以维持六灯扫描。停止刷新时先禁止后续调用，再用 wb_blank 释放全部引脚，避免单灯持续导通。此函数只服务一块灯板，不可重入。

翻转由外部输入触发，不会自行检测姿态。上电先高阻，限流验证 D1 到 D12 逐灯点亮和其余灯熄灭，再测试六步计时、翻转和断电。代码需要移植到具体外部控制器，不能直接烧录。
''','utf8')
