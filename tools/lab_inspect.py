"""使用每块课程板独立导出的 Gerber、原理图和 PCB 检查装配。"""
import sys,json,csv,tempfile,zipfile
from pathlib import Path
from resolve_pcb import inspect,NC,ROOT
from assembly_review import check_assembly
from model_audit import scan
from direction import test
NC['STM32F103CBT6']=NC['STM32F103C8T6']
labs=ROOT/'labs'
def audit(k,tmp):
    d=labs/k
    f=d/'out/pcb/PCB1.epcb2'
    z=d/'review/gerber.zip'
    rows,pins=inspect(k,tmp,z)
    a,length,vias=scan(f)
    assert a==scan(next(d.glob('out/sch/**/*.esch2')))[0]
    assert all(all(v) for n,v in a.values() if n!='TEST_POINT')
    geo=json.loads((tmp/(k+'.json')).read_text())['value']
    with zipfile.ZipFile(z) as archive:
        g=check_assembly(d/'out',f,json.loads((d/'design.json').read_text()),geo['pads'],geo['viaList'],archive)
    assert len(a)==g['count']
    angles=test(k)
    print(k,g['minimum_mm'],g['nearest'],len(angles),len(pins),flush=True)
    return rows,pins,angles,[[k,len(a),g['pairs'],g['minimum_mm'],' / '.join(g['nearest']),length,vias,len(angles),len(pins)]]
if __name__=='__main__':
    data=[[],[],[],[]]
    with tempfile.TemporaryDirectory() as t:
        for k in sys.argv[1:] or ['L'+str(i) for i in range(1,13)]:
            for group,result in zip(data,audit(k,Path(t))):group.extend(result)
    if not sys.argv[1:]:
        assert len(data[0])==60
        for rows,name,header in zip(data,['resolution','nc','angles','assembly'],['工程 规则 脚号或数量 判定 钻宽mm 槽长mm 顶层焊环mm 底层焊环mm 原始提示','工程 位号 焊盘 型号 判定依据','板号 位号 器件 参考编号 放置角度 模型补偿角 引脚数 最大径向角差','板号 器件数 配对数 最小间距mm 最近位号 线长mm 过孔数 引脚方向比对数 未接焊盘数']):
            with (labs/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
                w=csv.writer(f,lineterminator='\n');w.writerow(header.split());w.writerows(rows)
