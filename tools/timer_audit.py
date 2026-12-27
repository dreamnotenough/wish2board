"""从客户端实际输出检查单节锂电板；失败时不写通过记录。"""
from pathlib import Path
import base64,io,json,math,os,re,shutil,subprocess,sys,zipfile
import openpyxl
from check_inner_planes import area,regions,inside
from device_values import records

SK=Path(os.environ.get('EASYEDA_SKILL','D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3'))
if SK.name!='scripts':SK=SK/'scripts'

def need(condition,msg):
    if not condition:raise ValueError(msg)

def read(p):return json.loads(p.read_text(encoding='utf8'))

def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=1),encoding='utf8')

def audit(root,images=True):
    design=read(root/'design.json')
    out=root/'out';b=root.name
    count=design['board']['layers']
    layers={1:'GND',2:'GND',**{i:'GND' if i%2 else 'VBAT' for i in range(15,13+count)}}
    raw=read(root/'export.json')
    need(raw.get('ok') is True,'客户端未成功返回')
    v=raw['value'];c=v['review']
    need(c['passed'] is True and not c['details'],'客户端 DRC 未通过')
    need(c['saved'] and c['count']==count and c['results']==[True]*count,'铺铜重建不完整')
    meta=records(out/'pcb/PCB1.epcb2')
    board=meta[max(i for i,(h,t,_) in enumerate(meta) if h.get('type')=='DOCHEAD' and t.get('docType')=='PCB'):]
    obj=lambda typ:[t for h,t,_ in board if h.get('type')==typ]
    via=obj('VIA');tracks=[t for t in obj('LINE') if t.get('netName')]
    need({p['layerId']:p['netName'] for p in obj('POUR')}==layers,'平面分配不符')
    need(len(obj('POURED'))==count and all(p.get('pourFill') for p in obj('POURED')),'空铺铜')
    cfg=c['expected']['config']
    spacing=cfg['Spacing']['Other Spacing']['otherClearance']['form']
    widths=cfg['Physics']['Track']['copperThickness1oz']['form']
    limits=cfg['Physics']['Via Size']['viaSize']['form']
    for t in tracks:
        need(widths['strokeWidthMin']<=t['width']*.0254<=widths['strokeWidthMax'],'线宽超限')
        need(t['startX']==t['endX'] or t['startY']==t['endY'] or abs(t['startX']-t['endX'])==abs(t['startY']-t['endY']),'存在斜率不规范的线段')
    for t in via:
        for key,opt in [('holeDiameter','viaInnerdiameter'),('viaDiameter','viaOuterdiameter')]:
            need(limits[opt+'Min']<=t[key]*.0254<=limits[opt+'Max'],'过孔规格超限')
    gap=min(math.hypot(a['centerX']-p['centerX'],a['centerY']-p['centerY'])-(a['holeDiameter']+p['holeDiameter'])/2 for i,a in enumerate(via) for p in via[i+1:])*.0254
    need(gap>=spacing['hole2Hole'],'孔间距超限')
    m=out/'manufacture';m.mkdir(exist_ok=True)
    sizes={}
    blobs={}
    for k,suffix in [('gerber','zip'),('bom','xlsx'),('cpl','xlsx')]:
        blob=base64.b64decode(v[k]['b64'],validate=True)
        need(len(blob)==v[k]['size'],k+' 长度不符')
        need(zipfile.ZipFile(io.BytesIO(blob)).testzip() is None,'压缩文件损坏')
        name=f'wishboard-{b}_{k}.{suffix}'
        (m/name).write_bytes(blob);sizes[name]=len(blob);blobs[k]=blob
    def rows(key):
        return list(openpyxl.load_workbook(io.BytesIO(blobs[key]),read_only=True).active.values)[1:]
    refs={p['id']:p for p in design['parts']}
    bom={ref.strip():r for r in rows('bom') if r[3] for ref in r[3].split(',')}
    cpl={r[0]:r for r in rows('cpl') if r[0]}
    need(set(refs)==set(bom)==set(cpl),'BOM、坐标表与设计位号不一致')
    for ref,p in refs.items():
        if ref[0] in 'RC' or ref=='D3':need(bom[ref][5]==p['value'],ref+' 参数缺失')
        for s,x in zip((cpl[ref][5:7] if "JST_PH_" in str(cpl[ref][2]) else cpl[ref][3:5]),design['pcb']['place'][ref][:2]):
            need(abs(float(s.replace('mm',''))-x*.0254)<.01,ref+' 贴装中心偏差')
    need(bom['U3'][8]=='C6986' and bom['J1'][8]=='C165948','关键器件料号不符')
    z=zipfile.ZipFile(io.BytesIO(blobs['gerber']))
    info={}
    for layer,net in layers.items():
        key={1:'TopLayer.GTL',2:'BottomLayer.GBL'}.get(layer,f'InnerLayer{layer-14}.G{layer-14}')
        s=z.read('Gerber_'+key).decode()
        polys=regions(s)
        cov=100*sum(area(g) for g in polys)/(design['board']['width']*design['board']['height']*.0254**2)
        hit=[p['netName'] for p in via if p['netName']!=net and any(inside((p['centerX']*.0254,p['centerY']*.0254),g) for g in polys)]
        need(55<cov<=100 and not hit,f'{key} 铺铜异常 {cov} {hit}')
        info[key]=dict(net=net,coverage_pct=round(cov,2),foreign_via_hits=len(hit))
    drill=z.read('Drill_PTH_Through.DRL').decode()
    slots=re.findall(r'X([\d.]+)Y([\d.]+)G85X([\d.]+)Y([\d.]+)',drill)
    need('C0.60000' in drill and sum(abs(float(a)-float(x))<.001 and abs(float(y)-float(vv))>.35 for a,y,x,vv in slots)==4,'接口槽孔与预期不符')
    def run(tool,*args):
        res=subprocess.run(['node',str(SK/tool),'--dir',str(out),*args],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8')
        return res.stdout
    proof=run('netcheck.js','--design',str(root/'design.json'))
    need('netcheck: OK' in proof,proof)
    drc=run('drc.js','--clearance','6')
    need('(0 error(s)' in drc,drc[-500:])
    (out/'drc.json').write_text(drc,encoding='utf8')
    (out/'netcheck.txt').write_text(proof,encoding='utf8')
    pads,nlines,nvias,npours=map(int,re.search(r'drc (\d+) pads, (\d+) tracks, (\d+) vias, (\d+) pours',drc).groups())
    score,errors,warnings=map(int,re.search(r'score (\d+)/100 \((\d+) error\(s\), (\d+) warning',drc).groups())
    if images:
        for doc,src,dst in [('sch','P1.png','sch.png'),('pcb','pcb.png','pcb.png')]:
            shot=out/'shots'/src
            need(read(root/f'screen-{doc}.json')['ok'] and shot.stat().st_size>10000,'截图缺失')
            shutil.copy2(shot,out/dst)
    check=dict(ok=True,passed=True,count=0,rule=c['rule'],errors=[])
    write(out/'drc-client.json',check)
    write(out/'export.json',raw)
    local=dict(errors=errors,warnings=warnings,score=score,clearance_mil=6)
    notes=['仅用于带保护的单节锂电池。上电前核对电池座极性、充电倍率与散热。','D007 对应原理图空脚。D010 将槽长与焊盘短轴比较，请以两轴复核和实际钻槽文件为准。']
    if c['rule']!=c['wanted']:notes.append('客户端运行双层规则。另按多层模板复核线宽、过孔尺寸及孔间距，尚未完成原生多层规则签核。')
    note=dict(case=b,board_name=design['name'],layers=count,board_mil=[design['board'][k] for k in ('width','height')],components=len(refs),pads=pads,tracks=nlines,vias=nvias,pours=npours,
              fills=0,netcheck=proof.strip().splitlines()[-1],drc_local=local,drc_client=dict(passed=True,count=0,rule_set=c['rule']),drc=check,
              gerber_bytes=len(blobs['gerber']),bom_bytes=len(blobs['bom']),cpl_bytes=len(blobs['cpl']),planes=info,template=c['wanted'],via_gap_mm=round(gap,4),notes=notes,**local)
    if images:
        from resolve_pcb import verify_timer
        note['resolution']=verify_timer(root)
        need(note['resolution']['checked']==warnings,'提示数与复核条目数不一致')
    write(out/'finish-note.json',note)
    print(b,proof.strip().splitlines()[-1],info)
    return note,sizes


if __name__=='__main__':
    for arg in sys.argv[1:]:audit(Path(arg),False)
