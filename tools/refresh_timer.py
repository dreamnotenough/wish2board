"""读取已落盘的原始检查结果，生成定时板验收页。"""
from pathlib import Path
import base64,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'agent'))
from timer_pipeline import summarize,read,write,need
from verify import _gates
import power,compose,report_html

def refresh(k):
    case=compose.ROOT/'cases'/k
    d=read(case/'design.json')
    got=read(case/'contract.json')
    c=got['contract']
    built=compose.compose(c)
    def by_id(obj):
        # 核对电气和封装字段，料号候选与显示文字分别由 BOM 检查。
        return {p['id']:(p.get('pins'),p.get('ic'),p.get('footprint'),p.get('symbol'),
                         p.get('value') if not p.get('ic') else None) for p in obj['parts']}
    result=built['design']
    need(by_id(d)==by_id(result) and d['board']==result['board'] and d['pcb']['place']==result['pcb']['place'],k+' 设计与契约不符')
    out=case/'out'
    a=read(out/'finish-note.json')
    log=(out/'build.log').read_text('utf8')
    raw=read(out/'export.json')['value']
    review=raw['review']
    need('netcheck: OK' in log and 'sch drc (client): 0 fatal / 0 error' in log,k+' 生成异常')
    need(review['passed'] and review['saved'] and review['count']==d['board']['layers'] and not a['errors'],k+' 检查未通过')
    files={}
    for key in ('gerber','bom','cpl'):
        p=next((out/'manufacture').glob('*_'+key+'.*'))
        need(p.read_bytes()==base64.b64decode(raw[key]['b64']),k+' 导出版本不一致')
        files[p.name]=p.stat().st_size
    steps=dict(build=dict(code=0,gates=_gates(log)),export=dict(code=0,files=files))
    rep=summarize(a,steps,out)
    rep.update(case=k,contract=c,power=power.check(d,c),diff=built['diff'],lock=built['lock_report'],
               model=got['model'],parse_trace=got['trace'],override=got.get('override',''))
    need(rep['power']['ok'] and rep['lock']['ok'],k+' 电源或锁定异常')
    write(case/'report.json',rep)
    write(case/'diff.json',dict(diff=rep['diff'],lock=rep['lock']))
    write(case/'power.json',rep['power'])
    print(report_html.build_html(case))

if __name__=='__main__':
    for k in 'ABDEKN':
        refresh(k)
