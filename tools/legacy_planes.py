"""在新目录重建历史双层案例的地平面并重新导出，原文件只读。"""
from pathlib import Path
import hashlib,json,shutil,subprocess,sys
from device_values import records,apply
from timer_audit import SK,need,read,write
from timer_prepare import encode

ROOT=Path(__file__).resolve().parents[1]

def stage(root):
    case=ROOT/'cases'/root.name
    src=case/'out'
    dst=root/'out'
    dst.mkdir(parents=True)
    for folder in ['pcb','sch']:
        shutil.copytree(src/folder,dst/folder)
    for backup in dst.rglob('*.bak*'):
        backup.rename(root/backup.name)
    shutil.copy2(next(src.glob('*.eprj3')),dst)
    shutil.copy2(case/'design.json',root)
    apply(root)
    pour(root)

def pour(root):
    pcb=root/'out/pcb/PCB1.epcb2'
    rows=records(pcb)
    active=False
    lines=[]
    ticket=max(h.get('ticket',0) for h,_,_ in rows)
    for h,b,raw in rows:
        t=h.get('type')
        if t=='DOCHEAD':
            active=b['docType']=='PCB'
        if active and (t in ('POUR','POURED') or (t=='FILL' and b.get('netName')=='GND' and b.get('layerId') in (1,2))):
            continue
        lines.append(raw)
    need(active,'工程结构不匹配')
    board=read(root/'design.json')['board']
    need(board['layers']==2,'仅适用于双层样例')
    w,h=board['width']-15,board['height']-15
    for layer in (1,2):
        b=dict(partitionId='',groupId=0,netName='GND',layerId=layer,width=0.2,name=f'GND L{layer}',order=1,
               path=[[15,15,'L',w,15,w,h,15,h,15,15]],pourType=dict(pourType='SOLID',fineness=8),
               keepIsland=False,locked=False,zIndex=-1)
        header=dict(type='POUR',ticket=ticket+layer,id=hashlib.sha256(encode(b).encode()).hexdigest()[:16])
        lines.append(encode(header)+'||'+encode(b)+'|')
    pcb.write_text('\n'.join(lines)+'\n',encoding='utf8')

def export(root,unchanged_sch=None,full=False,update=False):
    dst=root/'out'
    def node(log,script,*args):
        r=subprocess.run(['node',str(SK/script),*map(str,args)],capture_output=True,encoding='utf8',timeout=900)
        (root/log).write_text(r.stdout,encoding='utf8')
        need(r.returncode==0,r.stderr[-500:]+r.stdout[-300:])
        return r.stdout
    js='const review=await (async()=>{\n'+(ROOT/'tools/native_planes.js').read_text('utf8')+'''
    })(); if(!review.passed||!review.saved||review.results.includes(false))return {review};
    const files=await (async()=>{
    '''+(ROOT/'agent/tools/export.js').read_text('utf8')+'\n})();return {...files,review};'
    if unchanged_sch or full:
        js=js.replace('return {...files,review};',"""
const current=await eda.dmt_SelectControl.getCurrentDocumentInfo();
const tab=await eda.dmt_EditorControl.openDocument(current.uuid);
await eda.pcb_Document.zoomToBoardOutline();
await new Promise(r=>setTimeout(r,1200));
const picture=await eda.dmt_EditorControl.getCurrentRenderedAreaImage(tab);
const bytes=new Uint8Array(await picture.arrayBuffer());
let binary='';
for(let i=0;i<bytes.length;i+=32768) binary+=String.fromCharCode.apply(null,bytes.subarray(i,i+32768));
return {...files,review,picture:btoa(binary)};""")
    if full:
        js=js.replace('return {...files,review,picture:btoa(binary)};',"""
const [sheet]=await eda.dmt_Schematic.getAllSchematicPagesInfo();
await eda.dmt_EditorControl.openDocument(sheet.uuid);
await new Promise(r=>setTimeout(r,1350));
const schRules=await eda.sch_Drc.check(true,false,true);
const rendered=await eda.sch_ManufactureData.getPngFile(sheet.name||'P1');
const schBytes=new Uint8Array(await rendered.arrayBuffer());
let schBinary='';
for(let i=0;i<schBytes.length;i+=32768) schBinary+=String.fromCharCode.apply(null,schBytes.subarray(i,i+32768));
await eda.dmt_EditorControl.openDocument(current.uuid);
return {...files,review,schRules,schPicture:btoa(schBinary),picture:btoa(binary)};""")
    if update:
        js="""const [source]=await eda.dmt_Schematic.getAllSchematicsInfo();
if(!await eda.pcb_Document.importChanges(source.uuid,true)) throw new Error("原理图变更未导入");
await new Promise(r=>setTimeout(r,1600));
await eda.pcb_Document.save();
""" + js
    (root/'make.js').write_text(js,encoding='utf8')
    node('export.json','eda.js','run','--dir',dst,'--file',root/'make.js','--pcb','--save')
    report=read(root/'export.json')['value']['review']
    need(report['passed'] and report['saved'] and report['count']==read(root/'design.json')['board']['layers'] and report['results']==[True]*report['count'],str(report['details'])[:400])
    node('netcheck.txt','netcheck.js','--dir',dst,'--design',root/'design.json')
    for gap in (6,4):
        r=subprocess.run(['node',str(SK/'drc.js'),'--dir',str(dst),'--clearance',str(gap)],
                         stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8',timeout=120)
        (root/f'{gap}mil.txt').write_text(r.stdout,encoding='utf8')
        need('drc score' in r.stdout,'本地 DRC 未执行')
        if gap==4:need('(0 error(s)' in r.stdout,r.stdout[:300])
    if unchanged_sch or full:
        import base64
        shots=dst/'shots';shots.mkdir(exist_ok=True)
        raw=read(root/'export.json')
        if full:
            sch=base64.b64decode(raw['value'].pop('schPicture'))
            need(sch.startswith(b'\x89PNG') and len(sch)>10000,'原理图截图失败')
            (shots/'P1.png').write_bytes(sch)
            errors=raw['value']['schRules']
            need(isinstance(errors,list) and all(isinstance(e,dict) and e.get('type')=='warn' for e in errors),str(errors)[:300])
        else:
            before=next((unchanged_sch/'sch').rglob('*.esch2'))
            after=next((dst/'sch').rglob('*.esch2'))
            need(before.read_bytes()==after.read_bytes(),'原理图已变动，需要重拍')
            shutil.copy2(unchanged_sch/'sch.png',shots/'P1.png')
        img=base64.b64decode(raw['value'].pop('picture'))
        need(img.startswith(b'\x89PNG') and len(img)>10000,'截图失败')
        (shots/'pcb.png').write_bytes(img)
        write(root/'export.json',raw)
        for name,file in [('sch','P1.png'),('pcb','pcb.png')]:
            write(root/f'screen-{name}.json',dict(ok=True,value=dict(files=[dict(file=file)])))
        return
    for doc in ('pcb','sch'):
        node('screen-'+doc+'.json','eda.js','screenshot','--dir',dst,'--out',dst/'shots','--doc',doc)

if __name__=='__main__':
    for arg in sys.argv[2:]:
        print(arg,flush=True)
        try:
            action = {'stage':stage, 'export':export}[sys.argv[1]]
            action(Path(arg).resolve())
        except Exception as exc:
            print('未通过',arg,str(exc)[:450],flush=True)
            sys.exit(1)
