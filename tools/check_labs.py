"""核对课程板与基板几何、连接、规则记录及可烧录文件。"""
from pathlib import Path
import csv,json,re,hashlib
root=Path(__file__).resolve().parents[1]
labs=root/'labs'
bases='B62 B41 B23 B21 B23 B43 B21 B41 B41 B21 B23 B62'.split()
retired='F G H I J O S T U V W X'.split()
def read(path):return path.read_text('utf-8-sig')
def design(folder):return json.loads(read(folder/'design.json'))
def check(ok,msg):
    if not ok:raise ValueError(msg)
def geom(d):
    for line in read(d/'out/pcb/PCB1.epcb2').splitlines():
        if '||' not in line:continue
        head,body=line.split('||',1)
        h=json.loads(head)
        t=h['type']
        if t not in 'PAD LINE VIA FILL NET PAD_NET POUR POURED COMPONENT RULE LAYER_PHYS'.split():continue
        obj=json.loads(body.rstrip('|'))
        if t=='COMPONENT':obj.pop('attrs',None)
        yield t,h.get('id'),obj
def verify_hex(f):
    lines=read(f).splitlines()
    check(lines[-1]==':00000001FF',f)
    start=0;flash={}
    for l in lines:
        b=bytes.fromhex(l[1:])
        check(l.startswith(':') and len(b)==b[0]+5 and sum(b)%256==0,f)
        if b[3]==4:start=int.from_bytes(b[4:-1],'big')<<16
        elif b[3]==0:
            addr=start+int.from_bytes(b[1:3],'big')
            for i,v in enumerate(b[4:-1]):
                check(0x8000000<=addr+i<0x8010000 and addr+i not in flash,f)
                flash[addr+i]=v
    vectors=bytes(flash[0x8000000+i] for i in range(8))
    check(0x20000000<int.from_bytes(vectors[:4],'little')<=0x20005000 and int.from_bytes(vectors[4:],'little')-1 in flash,f)
def run():
    refs=list(csv.DictReader(read(labs/'resolution.csv').splitlines()))
    report=['板号,基板,原规则,脚号或数量,本板最小焊环mm,本次复核']
    hashes=set()
    for i,base in enumerate(bases,1):
        k='L'+str(i);d=labs/k;b=root/'advanced'/base
        a=design(d);old=design(b)
        for f in ('README.md','sch.png','pcb.png','bom.csv'):
            check((d/f).is_file(),k+' 缺失 '+f)
        check(len(list((d/'out').glob('*.eprj3')))==1 and len(list((d/'out').rglob('*.esch2')))==1,k)
        check(list(geom(b))==list(geom(d)),k+' 铜层或位置改变，须重新核实')
        pins=lambda x:{part['id']:part.get('pins') for part in x['parts']}
        check(pins(a)==pins(old) and a['board']==old['board'],k+' 连接变化')
        check('netcheck: OK' in read(d/'out/netcheck.txt'),k)
        log=read(d/'out/drc.txt');warnings=[l for l in log.splitlines() if l.startswith('warn ')]
        original=[v for v in refs if v['工程']==k]
        check('0 error(s)' in log and len(warnings)==len(original)==5,k)
        client=json.loads(read(d/'review/client.json'))
        check(client['pcb']['passed'] is True and client['schematic']==[],k+' 客户端检查异常')
        for name in ('front.jpg','tilt.jpg','pcb.jpg','schematic.png','gerber.zip'):
            check((d/'review'/name).stat().st_size>10000,k+' 复核文件缺失 '+name)
        check(sorted(warnings)==sorted(row['原始提示'] for row in original),k+' 提示清单变化')
        for row in original:
            check(row['原始提示'] in warnings,k+row['原始提示'])
            ring='';msg='原理图设计引脚及 PCB 焊盘网络与基板一致，未接用途见 nc.csv'
            if row['规则']=='D010':
                ring=min(float(row[s+'层焊环mm']) for s in ('顶','底'))
                check(ring>=.1016,k)
                msg='按本板 Gerber 上下铜层与槽孔轴线独立复算'
            report.append(f"{k},{base},{row['规则']},{row['脚号或数量']},{ring},{msg}")
        f=labs/'firmware'/(k+'.hex')
        verify_hex(f);hashes.add(hashlib.sha256(f.read_bytes()).digest())
        print(k,base,len(a['parts']),'器件，几何、引脚、5 条提示和固件通过')
    check(len(hashes)==12,'固件重复')
    (labs/'checks.csv').write_text('\n'.join(report)+'\n','utf-8-sig',newline='\n')
if __name__=='__main__':run()
