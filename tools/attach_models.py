"""按系统库模型与焊盘坐标绑定三维外形。只改本地器件的三维元数据。"""
from pathlib import Path
import json
import sys

CATALOG = json.loads(Path(__file__).with_name('models.json').read_text('utf8'))
FIELDS = ('3D Model', '3D Model Title', '3D Model Transform')


def attach(path):
    raw = path.read_bytes()
    doc = ''
    result = []
    count = 0
    for line in raw.splitlines(keepends=True):
        header, _, body = line.partition(b'||')
        if body.startswith(b'{'):
            tag = json.loads(header)['type']
            if tag == 'DOCHEAD':
                doc = json.loads(body.rstrip(b'|\r\n'))['docType']
            if tag == 'META' and doc == 'DEVICE':
                obj = json.loads(body.rstrip(b'|\r\n'))
                a = obj['attributes']
                title = obj['title']
                if title in CATALOG:
                    entry = CATALOG[title]
                    if a.get(FIELDS[0]) and a[FIELDS[0]] != entry['uuid']:
                        raise ValueError(f'{path} {title} 已有不同模型，请核查')
                    edit = dict(zip(FIELDS, (entry['uuid'], entry['model'], entry['transform'])))
                    if any(a.get(k)!=v for k,v in edit.items()):
                        a.update(edit)
                        line = header + b'||' + json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode() + b'|' + line[len(line.rstrip(b'\r\n')):]
                        count += 1
                elif title not in ('TEST_POINT','Power-5V','Drawing-Symbol_A4','Ground-GND') and not a.get(FIELDS[0]):
                    raise ValueError(f'{path} 缺少模型 {title}')
        result.append(line)
    if count:
        path.write_bytes(b''.join(result))
    return count


if __name__ == '__main__':
    for folder in sys.argv[1:]:
        for pattern in ['pcb/*.epcb2','sch/**/*.esch2']:
            file, = Path(folder).glob(pattern)
            print(file,attach(file))
