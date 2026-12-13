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

def export(root):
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
