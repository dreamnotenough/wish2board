"""核对集成板、应用板与嘉立创导出文件。--deep 需要 Node.js 和本地 EDA 脚本。"""
from pathlib import Path
import json,hashlib,csv,zipfile,sys,tempfile,collections
from check_labs import verify_hex
import openpyxl
root=Path(__file__).resolve().parents[1]
series=[f'S{i:02}' for i in range(1,19)]
courses=[f'L{i}' for i in range(1,13)]
advanced=['AF','B21','B22','B23','B41','B42','B43','B61','B62','B63']
def folder(k):
    return root/('series' if k in series else 'integrated' if k in courses else 'advanced')/k
def read(f):return json.loads(f.read_text('utf-8-sig'))
def require(v,msg):
    if not v:raise ValueError(msg)
def digest(d):
    h=hashlib.sha256()
    for pattern in ('*.eprj3','pcb/*.epcb2','sch/**/*.esch2'):
        f,=(d/'out').glob(pattern)
        h.update(f.read_bytes().replace(b'\r\n',b'\n'))
    return h.hexdigest()
def validate(k,fw=True):
    d=folder(k);rev=d/'review'
    meta=read(rev/'client.json')
    require(meta['source']==digest(d),k+' 工程变动，需要重新导出')
    require(meta['pcb']['passed'] is True and meta['schematic']==[],k+' 客户端规则未通过')
    a=read(d/'design.json')
    ids={p['id'] for p in a['parts']}
    require(len(ids)==len(a['parts']),k+' 重复位号')
    for f in ('front.jpg','tilt.jpg','pcb.jpg','schematic.png'):
        require((rev/f).stat().st_size>10000,k+' 渲染异常 '+f)
    require((rev/'front.jpg').read_bytes()!=(rev/'tilt.jpg').read_bytes(),k+' 缺旋转图')
    with zipfile.ZipFile(rev/'gerber.zip') as z:
        require(z.testzip() is None,k+' 压缩损坏')
        require(len([n for n in z.namelist() if 'Gerber_InnerLayer' in n])==a['board']['layers']-2,k+' 层数异常')
    for name,col in [('bom',3),('cpl',0)]:
        book=openpyxl.load_workbook(rev/(name+'.xlsx'),read_only=True)
        refs=[s.strip() for row in list(book.active.values)[1:] if row[col] for s in row[col].split(',')]
        book.close()
        require(collections.Counter(refs)==collections.Counter(ids),(k,name,ids^set(refs)))
    if fw:verify_hex(d.parent/'firmware'/(k+'.hex'))
def deep(k,tmp):
    from resolve_pcb import inspect,NC
    from direction import test
    from model_audit import scan
    from assembly_review import check_assembly
    d=folder(k);f=d/'out/pcb/PCB1.epcb2';a=read(d/'design.json')
    chip=next(p['value'] for p in a['parts'] if p['id']=='U1')
    if chip in ('STM32F103CBT6','STM32F101C8T6','STM32F103C6T6','STM32F103C6T6A','STM32F101CBT6'):
        NC[chip]=NC['STM32F103C8T6']
    NC.update({
        'PCF8591T':({'11','15'},'内部振荡方式，未用振荡输出及数模输出'),
        'SHT30-DIS-B':({'3','6'},'未用告警，复位脚内部上拉'),
        'DS3231SN':({'1','3','4'},'未用时钟、方波和复位输出'),
        'NAU7802SGI':({'11','12'},'内置时钟，固件轮询转换完成标志'),
        'PCF8574T':({'13'},'键盘轮询，未用中断输出')})
    for part in a['parts']:
        name=part.get('ic','')
        if name.startswith('SHT30-DIS-B'):NC[name]=NC['SHT30-DIS-B']
        if name.startswith('DS3231SN'):NC[name]=NC['DS3231SN']
    z=d/'review/gerber.zip'
    rows,nc=inspect(k,tmp,z,d)
    items,length,vias=scan(f)
    require(items==scan(next(d.glob('out/sch/**/*.esch2')))[0],k+' 元件字典不一致')
    missing=[r for r,(n,v) in items.items() if n!='TEST_POINT' and not all(v)]
    geo=read(tmp/(k+'.json'))['value']
    with zipfile.ZipFile(z) as archive:
        g=check_assembly(d/'out',f,a,geo['pads'],geo['viaList'],archive)
    angles=test(k,d)
    summary=[k,chip,a['board']['layers'],len(items),g['pairs'],g['minimum_mm'],' / '.join(g['nearest']),length,vias,len(angles),len(nc),len(rows),' '.join(missing) or '无']
    print(*summary,flush=True)
    return [summary],rows,nc,angles
def main():
    keys=[k for k in sys.argv[1:] if not k.startswith('--')]
    data=[[],[],[],[]]
    with tempfile.TemporaryDirectory() as td:
        for k in keys or series+courses:
            validate(k,'--no-hex' not in sys.argv)
            if '--deep' in sys.argv:
                for group,rows in zip(data,deep(k,Path(td))):group.extend(rows)
    if not keys and '--deep' in sys.argv:
        for rows,name,header in zip(data,['stm40','stm40-slots','stm40-nc','stm40-angles'],['板号 主控 层数 器件数 配对数 最小间距mm 最近位号 线长mm 过孔数 参考方向数 未接焊盘数 原始提示数 无模型位号','板号 规则 脚号或数量 判定 钻宽mm 槽长mm 顶层焊环mm 底层焊环mm 原始提示','板号 位号 焊盘 型号 判定依据','板号 位号 器件 参考编号 放置角度 模型补偿角 引脚数 最大径向角差']):
            with (root/'docs/fab'/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
                w=csv.writer(f,lineterminator='\n');w.writerow(header.split());w.writerows(rows)
    print('检查通过',len(keys) or 30)
if __name__=='__main__':main()
