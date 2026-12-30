"""用仓库自身数据验证四十个工程和视频，不要求本机安装 EDA。"""
import base64,csv,hashlib,io,json,sys,zipfile
from pathlib import Path
import openpyxl
from html.parser import HTMLParser

ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text('utf-8-sig'))
def check(ok,message):
    if not ok:raise ValueError(message)
def match_hash(path,expected):
    data=path.read_bytes()
    if hashlib.sha256(data).hexdigest()==expected:
        return True
    # 早期 Windows 原理图和导出记录按 CRLF 计算，Git 归档可能使用 LF。
    if path.suffix not in ('.esch2','.json'):
        return False
    lf=data.replace(b'\r\n',b'\n')
    return any(hashlib.sha256(buf).hexdigest()==expected for buf in (lf,lf.replace(b'\n',b'\r\n')))
class Links(HTMLParser):
    def handle_starttag(self,tag,attrs):
        for key,val in attrs:
            if key in ('src','href') and not val.startswith(('#','http')):
                check((ROOT/val).is_file(),val+' 路径不存在')
def main():
    Links().feed((ROOT/'index.html').read_text('utf8'))
    with (ROOT/'datasets/cases.csv').open(encoding='utf8') as f:
        rows={r['case']:r for r in csv.DictReader(f)}
    check(set(rows)==set(list("ABDEKNLMPRQFGHIJOSUVWXYZT") + ["AA","AB","AC","AD","AE"]),'案例索引不完整')
    with (ROOT/'docs/fab/connectors.csv').open(encoding='utf-8-sig') as f:
        holes=list(csv.DictReader(f))
    from collections import Counter
    dimensions = Counter((h['装配选型'],h['孔型'],h['成品孔径或槽宽 mm'],h['全长 mm']) for h in holes)
    expected = {(part,'金属化槽','0.6',length):18 for part in ('TYPE-C-31-M-12','C165948') for length in ('1.4','1.7')}
    expected.update({('C492403','金属化圆孔','1.1','1.1'):24,('C5188452','金属化圆孔','1.3','1.3'):18})
    check(dimensions==expected and min(float(h['双面最小焊环下界 mm']) for h in holes)>=0.25,'连接器孔尺寸或焊环下界异常')
    with (ROOT/'docs/fab/placement.csv').open(encoding='utf-8-sig') as f:
        ph=[r for r in csv.DictReader(f) if r['料号']=='C160352']
    check(len(ph)==85,'贴片连接器数量异常')
    assembly=read(ROOT/'advanced/assembly.json')
    with (ROOT/'docs/fab/boards.csv').open(encoding='utf-8-sig') as f:
        boards={r['板号']:r for r in csv.DictReader(f)}
    check(set(boards)==set(assembly)==set(rows)|{'AF','B21','B22','B23','B41','B42','B43','B61','B62','B63'},'工程索引不完整')
    manifest=read(ROOT/'docs/fab/release-sha256.json')
    for k,row in boards.items():
        case=ROOT/('cases' if k in rows else 'advanced')/k
        out=case/'out'
        note=read(out/'finish-note.json')
        design=read(case/'design.json')
        for rel in ('*.eprj3','sch/**/*.esch2','pcb/*.epcb2','manufacture/*_gerber.zip','manufacture/*_bom.xlsx','manufacture/*_cpl.xlsx'):
            path,=out.glob(rel)
            check(match_hash(path,manifest[path.relative_to(ROOT).as_posix()]),k+' 交付文件散列不一致 '+path.name)
        record=assembly[k]
        check(record['minimum_mm']==float(row['最小间距 mm'])>0 and record['pairs']==record['count']*(record['count']-1)//2,k+' 装配记录异常')
        drc=read(out/'drc-client.json')
        check(drc['passed'] and drc['count']==0 and not drc['errors'] and int(row['6 mil 错误'])==0,k+' 检查记录异常')
        check(note['layers']==design['board']['layers']==int(row['层数']),k+' 层数异常')
        if note['layers']>2:
            check('Multiple Layers Board' in drc.get('rule_set', drc.get('rule', '')),k+' 未采用多层模板')
        if k in ('A','B','D','E','K','L','M','N','O','R','S','T','U','V','W','X','Y','Z'):
            fab=read(ROOT/'docs/fab'/(k+'.json'))
            check(fab['short_slots']==0 and len(fab['mounts'])==sum(h['工程']==k for h in holes) and not fab['issues'] and fab['case']==k and fab['marked']==len(fab['nc']),k+' 工艺复核异常')
            check(fab['assembly']['minimum_mm']>0 and len(fab['mechanical'])==2*sum(r['板号']==k for r in ph),k+' 装配复核失败')
            check(fab['sha256']==hashlib.sha256(next(out.rglob('*.epcb2')).read_bytes()).hexdigest(),k+' PCB 已改变，需重新复核')
            for rel,sig in fab['files'].items():
                check(match_hash(out/rel,sig),k+' 复核数据不同步 '+rel)
        refs={p['id'] for p in design['parts']}
        check(len(refs)==note['components']==int(row['器件数'])==record['count'],k+' 位号数量不符')
        if 'board_mil' in note:check(note['board_mil']==[design['board'][x] for x in ('width','height')],k+' 尺寸不符')
        check('netcheck: OK' in (out/'netcheck.txt').read_text('utf8'),k+' 网表未通过')
        check(len(list(out.glob('*.eprj3')))==1 and len(list(out.rglob('*.epcb2')))==1 and len(list(out.rglob('*.esch2')))==1,k+' 工程文档不完整')
        raw=read(out/'export.json')['value']
        check(raw['review']['passed'] and raw['review']['count']==note['layers'],k+' 客户端记录异常')
        for name in ('gerber','bom','cpl'):
            p=next((out/'manufacture').glob('*_'+name+'.*'))
            buf=p.read_bytes()
            check(buf==base64.b64decode(raw[name]['b64']) and len(buf)==int(raw[name]['size']),k+' 制造文件不同步')
            with zipfile.ZipFile(io.BytesIO(buf)) as z:check(z.testzip() is None,k+' 文件损坏')
            if name=='gerber':continue
            book=openpyxl.load_workbook(io.BytesIO(buf),read_only=True)
            i=3 if name=='bom' else 0
            actual=[s.strip() for r in list(book.active.values)[1:] if r[i] for s in r[i].split(',')]
            check(len(actual)==len(refs) and set(actual)==refs,k+' 物料或坐标表缺失位号')
            book.close()
        print(k,'工程、网表、制造文件一致')
    demo=ROOT/'docs/demo'
    check(hashlib.sha256((demo/'wish2board-demo.mp4').read_bytes()).hexdigest()==read(demo/'qc-report.json')['sha256'],'视频校验失败')
    check(hashlib.sha256((demo/'wishboard-live.mp4').read_bytes()).hexdigest()==manifest['docs/demo/wishboard-live.mp4'],'实录版视频校验失败')
    site=ROOT/'docs/watch'
    check(hashlib.sha256((site/'review.mp4').read_bytes()).hexdigest()=='bb5bd4af2780dc63d8950b360b6d57b97820b47c1a449bc90fd418586367b370','参赛片数据与验收记录不符')
    check((site/'review.srt').read_text('utf8').count('-->')==60,'参赛字幕条数异常')
    check((site/'index.html').read_text('utf8').count('data-time=')==15,'章节数异常')
    import subprocess
    for script,flag in [('check_parts.py','--self-test'),('build_timer_lab.py','--check')]:
        subprocess.run([sys.executable,str(ROOT/'tools'/script),flag],check=True,cwd=ROOT)
    subprocess.run([sys.executable,'-m','unittest','discover','-s','tools','-p','test_review_demo.py'],check=True,cwd=ROOT)
    for f in (ROOT/'README.md',demo/'upload-copy.md',demo/'README.md',site/'index.html',site/'lab.html',ROOT/'index.html'):
        check('#嘉立创EDA AI生态热身赛' in f.read_text('utf-8-sig'),'活动话题缺失')
    print('工程与视频文件检查通过，不代表实板验证通过。')
if __name__=='__main__':main()
