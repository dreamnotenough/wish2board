"""核对每个位号的三维绑定，统计板上有网络名的直线段和过孔。"""
import csv, json, math
from pathlib import Path
from device_values import records
from attach_models import CATALOG, FIELDS

root = Path(__file__).resolve().parents[1]


def scan(path):
    doc = ''
    dev, refs, ids, result = {}, {}, {}, {}
    length = vias = 0
    for h,b,_ in records(path):
        tag = h.get('type')
        if tag == 'DOCHEAD':
            doc, uid = b['docType'], b['uuid']
        if doc == 'DEVICE' and tag == 'META':
            dev[uid] = b
        if doc not in ('PCB','SCH_PAGE'):
            continue
        if tag == 'COMPONENT' and b.get('attrs',{}).get('DeviceName'):
            ids[h['id']] = json.loads(b['attrs']['DeviceName'])['uuid']
        if tag == 'ATTR':
            if b['key'] == 'Designator':
                refs[b['parentId']] = b['value']
            if b['key'] == 'Device':
                ids[b['parentId']] = b['value']
        if doc == 'PCB' and tag == 'LINE' and b.get('netName'):
            length += math.hypot(b['endX']-b['startX'],b['endY']-b['startY'])*.0254
        if doc == 'PCB' and tag == 'VIA':
            vias += 1
    for i,ref in refs.items():
        item = dev[ids[i]]
        name = item['title']
        if name in ('Power-5V','Ground-GND','Drawing-Symbol_A4'):
            continue
        if ref in result:
            raise ValueError((path,ref))
        result[ref] = (name,tuple(item['attributes'].get(k) for k in FIELDS))
    return result,round(length,2),vias


def main():
    rows = []
    boards = json.loads((root/'advanced/assembly.json').read_text('utf8'))
    for k,gap in boards.items():
        folder = root/('advanced' if (root/'advanced'/k).is_dir() else 'cases')/k/'out'
        pcb, = folder.glob('pcb/*.epcb2')
        sch, = folder.glob('sch/**/*.esch2')
        items,mm,vias = scan(pcb)
        refs = scan(sch)[0]
        if len(items)!=gap['count'] or items!=refs:
            raise ValueError((k,len(items),gap['count'],set(items)^set(refs),[i for i in items if items[i]!=refs.get(i)][:3]))
        pads = 0
        for ref,(part,attr) in items.items():
            if part=='TEST_POINT':
                pads += 1
                continue
            if part not in CATALOG and all(attr):
                continue
            m = CATALOG[part]
            if attr!=(m['uuid'],m['model'],m['transform']) or not all(attr):
                raise ValueError((k,ref,part))
        rows.append((k,len(items)-pads,pads,mm,vias,gap['minimum_mm'],' / '.join(gap['nearest'])))
    with (root/'docs/fab/models.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['板号','三维绑定','裸铜测试点','有网络名线段合计 mm','过孔','最小包络间距 mm','最近器件'])
        w.writerows(rows)
    print(len(rows),sum(x[1] for x in rows),sum(x[2] for x in rows))


if __name__=='__main__':
    main()
