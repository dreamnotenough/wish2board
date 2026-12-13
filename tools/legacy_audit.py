"""只采信新导出记录，汇总扩展板的可复查数据。"""
import base64,io,zipfile,shutil,re,sys,math
from pathlib import Path
import openpyxl
from timer_audit import read,write,need,regions,area,inside
from device_values import records

RISKS={
'Q':'复核晶振负载、电源去耦、复位和下载接口。尚未进行下载及起振测试。',
'P':'尚未进行电机堵转、驱动温升和电源纹波测试。先复核供电去耦和大电流路径。',
'T':'FREQ 脚尚无定频电阻，补偿网络和电感额定电流待复核。不得按稳压电源投产。',
'R':'VBUS 与 5V 网络未连通，两个采样点同接 OUT，当前不能测跨电阻压降。不得投产。',
'L':'USB-C 接口 CC1 和 CC2 悬空，缺少下拉，不能保证双头线供电。不得投产。',
'M':'USB-C 接口 CC1 和 CC2 悬空，缺少下拉，不能保证双头线供电。不得投产。'}

def audit(root):
    k=root.name;out=root/'out';design=read(root/'design.json')
    exp=read(root/'export.json')
    v=exp['value'];rev=v['review']
    need(exp['ok'] and rev['saved'] and rev['passed'] and rev['results']==[True]*2 and rev['count']==2,'客户端检查异常')
    for f in out.rglob('*.bak*'):
        f.rename(root/f.name)
    meta=records(out/'pcb/PCB1.epcb2')
    board=meta[max(i for i,(h,t,_) in enumerate(meta) if h.get('type')=='DOCHEAD' and t.get('docType')=='PCB'):]
    obj=lambda typ:[t for h,t,_ in board if h.get('type')==typ]
    via=obj('VIA')
    dims=[design['board'][x] for x in ['width','height']]
    need(next(t for t in obj('POLY') if t['layerId']==11)['path'][3:5]==dims,'板框尺寸异常')
    need(len(obj('POURED'))==2 and all(t['pourFill'] for t in obj('POURED')),'地平面缺失')
    blobs={};m=out/'manufacture';m.mkdir(exist_ok=True)
    for key,ext in [('gerber','zip'),('bom','xlsx'),('cpl','xlsx')]:
        raw=base64.b64decode(v[key]['b64'],validate=True)
        need(len(raw)==v[key]['size'] and zipfile.ZipFile(io.BytesIO(raw)).testzip() is None,'制造文件损坏')
        (m/f'wishboard-{k}_{key}.{ext}').write_bytes(raw)
        blobs[key]=raw
    def rows(key):
        return list(openpyxl.load_workbook(io.BytesIO(blobs[key]),read_only=True).active.values)[1:]
    bom={ref.strip():r for r in rows('bom') if r[3] for ref in r[3].split(',')}
    cpl={r[0]:r for r in rows('cpl') if r[0]}
    refs={p['id']:p for p in design['parts']}
    need(set(refs)==set(bom)==set(cpl),'位号不一致')
    for ref,p in refs.items():
        if ref[0] in 'RC':need(bom[ref][5]==p['value'],ref+' 数值不一致')
    z=zipfile.ZipFile(io.BytesIO(blobs['gerber']))
    planes={}
    for layer in ['TopLayer.GTL','BottomLayer.GBL']:
        polys=regions(z.read('Gerber_'+layer).decode())
        pct=100*sum(area(g) for g in polys)/(math.prod(dims)*.0254**2)
        hits=[p for p in via if p['netName']!='GND' and any(inside((p['centerX']*.0254,p['centerY']*.0254),g) for g in polys)]
        need(not hits and 20<pct<=100,f'{layer} {pct} 命中 {len(hits)}')
        planes[layer]=dict(net='GND',coverage_pct=round(pct,2),foreign_via_hits=len(hits))
    for doc,dst in [('sch','sch.png'),('pcb','pcb.png')]:
        paths=read(root/f'screen-{doc}.json')
        need(paths['ok'],'截图失败')
        shot=out/'shots'/Path(paths['value']['files'][0]['file']).name
        need(shot.stat().st_size>10000,'截图不完整')
        shutil.copy2(shot,out/dst)
    proof=(root/'netcheck.txt').read_text('utf8')
    need('netcheck: OK' in proof,'网表异常')
    def local(g):
        text=(root/f'{g}mil.txt').read_text('utf8')
        score,errors,warnings=map(int,re.search(r'drc score (\d+)/100 \((\d+) error\(s\), (\d+) warning',text).groups())
        return dict(clearance_mil=g,errors=errors,warnings=warnings,score=score)
    a=local(4);b=local(6)
    need(a['errors']==0,'四密耳检查失败')
    for src,dst in [('netcheck.txt','netcheck.txt'),('export.json','export.json'),('4mil.txt','drc.json'),('6mil.txt','drc-6mil.txt')]:
        shutil.copy2(root/src,out/dst)
    client=dict(passed=True,count=0,rule_set=rev['rule'],errors=[])
    write(out/'drc-client.json',client)
    notes=[RISKS[k],f"本地 4 mil 间距检查有 {a['warnings']} 条警告。6 mil 间距有 {b['errors']} 条错误，见 drc-6mil.txt。仅作工程探索。"]
    note=dict(case=k,board_name=design['name'],status='prototype',board_mil=dims,board=dims,layers=2,components=len(refs),
              pads=len(obj('PAD_NET')),tracks=sum(bool(t.get('netName')) for t in obj('LINE')),vias=len(via),pours=2,fills=len(obj('FILL')),
              netcheck=proof.strip().splitlines()[-1],planes=planes,drc_local=a,local_drc=a,drc_6mil=b,drc_client=client,drc=client,
              notes=notes,**{key+'_bytes':len(raw) for key,raw in blobs.items()})
    write(out/'finish-note.json',note)
    (out/'使用前请读.md').write_text('# '+k+' 扩展示例\n\n'+'\n\n'.join(notes)+'\n',encoding='utf8')
    print(k,planes,notes)
    return note

if __name__=='__main__':
    for arg in sys.argv[1:]:audit(Path(arg))
