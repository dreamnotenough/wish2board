"""逐位号核对推荐库的原理图、PCB 和三维绑定表。"""
import csv
import math
import re
import sys
from model_audit import scan
from stm40 import root, courses, series, advanced, folder, read, require


def inventory():
    yield ['工程', '位号', '器件', '模型名', '模型编号', '变换参数']
    for k in courses + series + advanced:
        d = folder(k)
        pcb, = (d/'out/pcb').glob('*.epcb2')
        sch, = (d/'out/sch').rglob('*.esch2')
        items = scan(pcb)[0]
        symbols = scan(sch)[0]
        parts = {p['id']: p for p in read(d/'design.json')['parts']}
        require(set(parts) == set(items) == set(symbols), k+' 位号集合有差异')
        for ref, (name, fields) in items.items():
            key = k+' '+ref
            require(symbols[ref] == (name, fields), key+' 原理图与封装模型不同')
            uid, title, transform = fields
            require(all(fields) and re.fullmatch('[0-9a-f]{32}', uid), key+' 缺模型或编号异常')
            v = list(map(float, transform.split(',')))
            require(len(v) == 9 and all(map(math.isfinite, v)) and min(v[:2]) > 0, key+' 变换异常')
            yield [k, ref, str(parts[ref]['value']), title, uid, transform]


if __name__ == '__main__':
    target = root/'docs/fab/assembly40.csv'
    rows = list(inventory())
    if '--write' in sys.argv:
        with target.open('w', encoding='utf-8-sig', newline='') as f:
            csv.writer(f, lineterminator='\n').writerows(rows)
    with target.open(encoding='utf-8-sig', newline='') as f:
        require(rows == list(csv.reader(f)), '三维绑定明细有变化，请复核后再用 --write 更新')
    print(len(rows)-1, '个位号，', len({t[4] for t in rows[1:]}), '种模型。需另在客户端检查实际显示。')
