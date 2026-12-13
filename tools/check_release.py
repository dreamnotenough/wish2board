"""用仓库自身数据验证三十个工程和视频，不要求本机安装 EDA。"""
import base64,csv,hashlib,io,json,sys,zipfile
from pathlib import Path
import openpyxl
from html.parser import HTMLParser

ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text('utf-8-sig'))
def check(ok,message):
    if not ok:raise ValueError(message)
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
    check(len(holes)==36 and sum(h['孔型']=='金属化槽' for h in holes)==36,'连接器孔明细不完整')
    with (ROOT/'docs/fab/placement.csv').open(encoding='utf-8-sig') as f:
        ph=[r for r in csv.DictReader(f) if r['料号']=='C160352']
    check(len(ph)==88,'贴片连接器数量异常')
    for k,row in rows.items():
        case=ROOT/'cases'/k
        out=case/'out'
        note=read(out/'finish-note.json')
        design=read(case/'design.json')
        fab=read(ROOT/'docs/fab'/(k+'.json'))
        check(fab['short_slots']==0 and len(fab['mounts'])==sum(h['工程']==k for h in holes) and not fab['issues'] and fab['case']==k and fab['marked']==len(fab['nc']),k+' 工艺复核异常')
        check(fab['assembly']['minimum_mm']>0 and len(fab['mechanical'])==2*sum(r['板号']==k for r in ph),k+' 装配复核失败')
        check(fab['sha256']==hashlib.sha256(next(out.rglob('*.epcb2')).read_bytes()).hexdigest(),k+' PCB 已改变，需重新复核')
        for rel,sig in fab['files'].items():
            check(hashlib.sha256((out/rel).read_bytes()).hexdigest()==sig,k+' 复核数据不同步 '+rel)
        if k in ('D','E'):
            check('Multiple Layers Board' in fab['client_rule'],k+' 未采用多层模板')
        refs={p['id'] for p in design['parts']}
        check(len(refs)==note['components']==int(row['components']),k+' 位号数量不符')
        check(note['layers']==design['board']['layers']==int(row['layers']),k+' 层数不符')
        check(note['board_mil']==[design['board'][x] for x in ('width','height')],k+' 尺寸不符')
        check('netcheck: OK' in (out/'netcheck.txt').read_text('utf8'),k+' 网表未通过')
        check(len(list(out.glob('*.eprj3')))==1 and len(list(out.rglob('*.epcb2')))==1 and len(list(out.rglob('*.esch2')))==1,k+' 工程文档不完整')
        raw=read(out/'export.json')['value']
        check(raw['review']['passed'] and raw['review']['count']==note['layers'],k+' 客户端记录异常')
        for name in ('gerber','bom','cpl'):
            p=next((out/'manufacture').glob('*_'+name+'.*'))
            buf=p.read_bytes()
            check(buf==base64.b64decode(raw[name]['b64']) and len(buf)==int(row[name+'_bytes']),k+' 制造文件不同步')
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
    for f in (ROOT/'README.md',demo/'upload-copy.md'):
        check('#嘉立创EDAAI生态热身赛' in f.read_text('utf-8-sig'),'活动话题缺失')
    print('工程与视频文件检查通过，不代表实板验证通过。')
if __name__=='__main__':main()
