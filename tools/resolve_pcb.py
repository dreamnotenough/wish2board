"""逐条核对无网络焊盘及长槽。保留原规则输出，任何缺失或未核准对象直接报错。"""
import csv, hashlib, json, re, subprocess, tempfile, zipfile
from pathlib import Path
from fab_review import holes, Point, SK, records

ROOT=Path(__file__).resolve().parents[1]
FAB=ROOT/'docs/fab'
NC={
 'TYPE-C-31-M-12':({'A6','B6','A7','B7','A8','B8'},'未使用的数据或边带脚，另核对供电与两路 CC'),
 'TP4056':({'6','7'},'未接指示灯的充电状态输出'),
 'STM32F103C8T6':(set('3 4 6 10 11 12 13 14 15 16 17 18 19 21 22 25 26 27 28 29 32 33 38 39 40 41 42 43 45 46'.split()),'未使用的端口或外部时钟输出，固件按未用脚配置'),
 'AP2112K-3.3TRG1':({'4'},'原厂 NC 引脚'),
 'TMP75AIDR':({'3'},'未用的 ALERT 开漏输出'),
 'TCA9534PWR':({'13'},'未用的 INT 开漏输出'),
 'ADS1115IDGSR':({'2'},'未用的 ALERT/RDY 开漏输出'),
 'SN65HVD230DR':({'5'},'未用的 Vref 参考输出')
}

def flash(text,x,y):
    sizes={m[1]:(float(m[2]),float(m[3])) for m in re.finditer(r'%ADD(\d+)O,([.\d]+)X([.\d]+)\*%',text)}
    ap=None
    for line in text.splitlines():
        sel=re.fullmatch(r'(?:G54)?D(\d+)\*',line)
        if sel:ap=sel[1]
        f=re.search(r'X(-?\d+)Y(-?\d+)D03',line)
        if ap in sizes and f:
            cx,cy=int(f[1])/1e5,int(f[2])/1e5
            if abs(cx-x)<.003 and abs(cy-y)<.003:return cx,cy,*sizes[ap]
    raise ValueError(('未找到铜层长圆焊盘',x,y))

def ring(z,p):
    target=Point(p['x']*.0254,p['y']*.0254)
    paths=holes(z.read('Drill_PTH_Through.DRL').decode())
    (axis,d),=[r for r in paths if target.distance(r[0].centroid)<.003]
    x,y=axis.centroid.coords[0]
    length=axis.length+d
    assert abs(d-.6)<.001 and abs(length-(1.4 if p['num'] in ['2','3'] else 1.7))<.001
    assert abs(axis.bounds[0]-axis.bounds[2])<.001 and abs(p['hole']*.0254-length)<.003
    margins=[]
    for face in ['TopLayer.GTL','BottomLayer.GBL']:
        cx,cy,w,h=flash(z.read('Gerber_'+face).decode(),x,y)
        assert h>w and abs(p['pad'][1]*.0254-w)<.003 and abs(p['pad'][2]*.0254-h)<.003
        # 长圆是中心线段与圆盘的和，端点最大距离给出最窄焊环。
        dy=max(0,abs(y-cy)+(axis.length-(h-w))/2)
        margins.append(round((w-d)/2-((x-cx)**2+dy**2)**.5-.0001,5))
    assert min(margins)>=.2
    return round(d,3),round(length,3),*margins

def inspect(k,tmp,gerber=None,folder=None):
    src=(folder or next((ROOT/x/k for x in ('advanced','cases','labs','series') if (ROOT/x/k).is_dir())))/'out'
    pcb,=src.glob('pcb/*.epcb2')
    sch,=src.glob('sch/**/*.esch2')
    design=src.parent/'design.json'
    parts={p['id']:p for p in json.loads(design.read_text('utf-8-sig'))['parts']}
    def node(*args):
        return subprocess.run(['node',*args],capture_output=True,encoding='utf8',check=True).stdout
    f=tmp/(k+'.json')
    node(ROOT/'tools/epcb_pads.js','--epcb',pcb,'--out',f)
    pads=json.loads(f.read_text('utf8'))['value']['pads']
    net=node(SK/'netcheck.js','--dir',src,'--design',design)
    assert 'netcheck: OK' in net
    raw=node(SK/'drc.js','--dir',src,'--clearance','6')
    assert '(0 error(s)' in raw
    empty=[p for p in pads if not p['net']]
    expected={(r,n) for r,item in parts.items() for n,v in item['pins'].items() if v=='NC'}
    marks=sum(h.get('type')=='ATTR' and b.get('key')=='NO_CONNECT' and b.get('value')=='yes' for h,b,_ in records(sch))
    assert marks==len(expected),(k,marks,len(expected))
    findings=[];checks=[]
    for p in empty:
        r,n=p['ref'],p['num']
        part=parts[r].get('ic',parts[r].get('value'))
        if n in ['MP1','MP2']:
            assert re.fullmatch(r'B[2346]B-PH-SM4-TB\(LF\)\(SN\)',part)
            desc='JST PH 外壳焊接固定片，无电气端子'
        else:
            assert (r,n) in expected and n in NC[part][0],(k,r,n,part)
            expected.remove((r,n))
            desc=NC[part][1]
        checks.append([k,r,n,part,desc])
    assert not expected
    with zipfile.ZipFile(gerber or next((src/'manufacture').glob('*gerber.zip'))) as z:
        for row in raw.splitlines():
            if not row.startswith('warn '):continue
            if row.startswith('warn D007:'):
                assert int(row.split()[2])==len(empty)
                findings.append([k,'D007',len(empty),'设计、无连接标记和逐脚用途一致','','','','',row])
            else:
                m=re.match(r'warn D010: pad (\w+)\.(\d+) ',row)
                assert m,(k,row)
                p,=[p for p in pads if p['ref']==m[1] and p['num']==m[2]]
                findings.append([k,'D010',m[1]+'.'+m[2],'长槽按上下铜层和实际钻孔复算',*ring(z,p),row])
    return findings,checks

def main():
    from concurrent.futures import ThreadPoolExecutor
    rows=[];pins=[]
    with tempfile.TemporaryDirectory() as tmp,ThreadPoolExecutor(3) as pool:
        keys=json.loads((ROOT/'advanced/assembly.json').read_text())
        for a,b in pool.map(lambda k:inspect(k,Path(tmp)),keys):
            rows+=a;pins+=b
    assert len(rows)==112 and len(keys)==40
    for name,head,data in [('resolution','工程 规则 脚号或数量 判定 钻宽mm 槽长mm 顶层焊环mm 底层焊环mm 原始提示',rows),('nc','工程 位号 焊盘 型号 判定依据',pins)]:
        with (FAB/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow(head.split());w.writerows(data)
    print(len(keys),len(rows),len(pins))
if __name__=='__main__':main()
