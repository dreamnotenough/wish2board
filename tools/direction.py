"""与系统库实测焊盘比较引脚排列方向。剔除中心偏移，允许不同焊盘伸出长度。"""
import json,math,tempfile,subprocess,csv
from pathlib import Path
from model_audit import scan,root,CATALOG
from concurrent.futures import ThreadPoolExecutor

library=json.loads((root/'tools/pin_reference.json').read_text('utf8'))
def test(k,folder=None):
    d=folder or next((root/x/k for x in ('advanced','cases','labs','series') if (root/x/k).is_dir()))
    f,=d.glob('out/pcb/*.epcb2')
    items=scan(f)[0]
    placement=json.loads((d/'design.json').read_text('utf-8-sig'))['pcb']['place']
    with tempfile.TemporaryDirectory() as temp:
        out=Path(temp)/'pads.json'
        subprocess.run(['node',root/'tools/epcb_pads.js','--epcb',f,'--out',out],capture_output=True,check=True)
        pads=json.loads(out.read_text())['value']['pads']
    rows=[]
    for ref,(part,a) in items.items():
        if part not in CATALOG or CATALOG[part]['code'] not in library:continue
        m=CATALOG[part]
        reference={str(n):complex(x,y) for n,x,y in library[m['code']]}
        angle=placement[ref][2]+m['rotation']
        rot=1j**(angle/90)
        actual={p['num']:complex(p['x'],p['y']) for p in pads if p['ref']==ref and not p['num'].startswith('MP')}
        if not actual.keys()<=reference.keys():
            raise ValueError((k,ref,part,list(actual),list(reference)))
        ids=sorted(actual)
        x=[actual[n] for n in ids]
        y=[reference[n]*rot for n in ids]
        def center(v):return [i-sum(v)/len(v) for i in v]
        x,y=center(x),center(y)
        deviations=[abs(math.degrees(math.atan2((i/j).imag,(i/j).real))) for i,j in zip(x,y) if abs(j)>2 and abs(i)>2]
        rows.append([k,ref,part,m['code'],placement[ref][2],m['rotation'],len(x),round(max(deviations),2)])
    return rows
if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool:
        rows=sum(pool.map(test,json.loads((root/'advanced/assembly.json').read_text())),[])
    print(len(rows),sorted(rows,key=lambda x:-x[-1])[:3])
    with (root/'docs/fab/direction.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow('板号 位号 器件 系统库参考 放置角度 模型补偿角 引脚数 最大径向角差'.split());w.writerows(rows)
