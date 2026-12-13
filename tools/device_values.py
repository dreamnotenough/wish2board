"""为独立的阻容、LED 设备回填数值，同时保留库元件和网络连接。"""
import json
from pathlib import Path
import sys


def records(p):
    rows=[]
    for raw in p.read_text(encoding='utf8').splitlines():
        head,_,body=raw.partition('||')
        if not body.startswith('{'):
            rows.append(({}, {}, raw))
            continue
        rows.append((json.loads(head),json.loads(body.rstrip('|')),raw))
    return rows


def edit(p, values, timer=False):
    rows=records(p)
    refs={}; devices={};meta={};sheet=False
    for h,b,_ in rows:
        typ=h.get('type')
        if typ=='DOCHEAD':
            doc=b['docType']; uid=b['uuid']
        if typ=='META' and doc=='DEVICE':
            meta[uid]=b
        if doc=='PCB' and typ=='COMPONENT' and b.get('attrs',{}).get('DeviceName'):
            devices[h['id']]=json.loads(b['attrs']['DeviceName'])['uuid']
        if doc in ('SCH_PAGE','PCB') and typ=='ATTR':
            if b['key']=='Designator':refs[b['parentId']]=b['value']
            elif b['key']=='Device':devices[b['parentId']]=b['value']
    changed=set(); touched=set(); written={}
    for key,ref in refs.items():
        if ref not in values:continue
        uid=devices[key]; item=meta[uid]
        if item['title'] not in ('RES','CAP','LED','XTAL_2P','HDR_4P','HDR_2P'):continue
        val=values[ref]
        if written.setdefault(uid,val)!=val:raise ValueError(f'{ref} 共享了不同数值的设备')
        item['attributes'].update(Name=val,Value=val)
        changed.add(id(item));touched.add(key)
    # 同一条物理连通的线只在最长的横段上保留一个标签。
    drop=set(); merge={}
    if timer and p.suffix=='.esch2':
        owner={}; links={}; lengths={}; labels={}
        def root(k):
            while k in links:k=links[k]
            return k
        for h,b,_ in rows:
            if h.get('type')=='DOCHEAD':sheet=b['docType']=='SCH_PAGE'
            if not sheet:continue
            if h.get('type')=='LINE':
                k=b['lineGroup']
                lengths[k]=max(lengths.get(k,0),abs(b['endX']-b['startX']))
                for end in ('start','end'):
                    point=(b[end+'X'],b[end+'Y'])
                    prev=owner.setdefault(point,k)
                    if root(k)!=root(prev):links[root(k)]=root(prev)
            if h.get('type')=='ATTR' and b.get('key')=='NET':labels[b['parentId']]=b
        best={}
        for k,item in labels.items():
            group=(root(k),item['value'])
            prev=best.setdefault(group,k)
            if lengths.get(k,0)>lengths.get(prev,0):best[group]=k
        merge={k:best[root(k),v['value']] for k,v in labels.items() if k not in best.values()}
        drop={id(labels[k]) for k in merge}
    result=[]
    for h,b,raw in rows:
        if id(b) in drop:continue
        if h.get('type')=='DOCHEAD':sheet=b['docType']=='SCH_PAGE'
        if sheet and h.get('type')=='WIRE' and h['id'] in merge:continue
        if sheet and h.get('type')=='LINE' and b.get('lineGroup') in merge:
            b['lineGroup']=merge[b['lineGroup']]
            changed.add(id(b))
        if h.get('type')=='ATTR':
            key=b.get('parentId')
            if key in touched and b['key'] in ('Name','Value'):
                b['value']=values[refs[key]]
                if sheet and b['key']=='Name':b.update(valueVisible=True,fontSize=9)
                changed.add(id(b))
            if key in touched and sheet and b['key']=='Designator':
                b['fontSize']=9
                changed.add(id(b))
            if timer and sheet and b['key']=='NET':
                b['valueVisible']=b['value'] in ('OUT','THRS','CC1','CC2','DP','DM')
                if b['value']=='THRS' and b['x']>540:b['valueVisible']=False
                changed.add(id(b))
        if id(b) in changed:
            raw=raw.partition('||')[0]+'||'+json.dumps(b,ensure_ascii=False,separators=(',',':'))+'|'
        result.append(raw)
    print(p.name,len(touched),sorted(refs[k] for k in touched))
    return '\n'.join(result)+'\n', {refs[k] for k in touched}


def apply(root):
    d=json.loads((root/'design.json').read_text(encoding='utf8'))
    values={p['id']:p.get('value') for p in d['parts'] if p.get('value')}
    timer=values.get('U3')=='TLC555CDR' and 'U2' in values and values['U2']=='TP4056'
    files=[next((root/'out').rglob('*.'+ext)) for ext in ('esch2','epcb2')]
    updates=[edit(p,values,timer) for p in files]
    if updates[0][1]!=updates[1][1]:raise ValueError('原理图和 PCB 的位号不一致')
    if timer and len(updates[0][1])!=15:raise ValueError('阻容和发光二极管数量异常')
    for p,(s,_) in zip(files,updates):p.write_text(s,encoding='utf8')


if __name__=='__main__':
    for arg in sys.argv[1:]:apply(Path(arg))
