"""将通用阻容值补丁应用到原生工程副本；所有几何和网络均强制锁定。"""
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import shutil
import tempfile
import zipfile

import openpyxl

ROOT = Path(__file__).resolve().parents[1]


def ensure(ok, why):
    if not ok:
        raise ValueError(why)


def files(source):
    root = Path(source).resolve(strict=True)
    out = []
    for pattern in ('*.eprj3', 'pcb/*.epcb2', 'sch/**/*.esch2'):
        found = list(root.glob(pattern))
        ensure(len(found) == 1 and found[0].resolve().is_relative_to(root),
               '请选择仅含一张 PCB 和一页原理图的完整工程目录')
        out.append(found[0])
    return out


def parse(data):
    lines = data.splitlines(keepends=True)
    devices, labels, links, overrides, frozen, nets = {}, {}, {}, [], set(), set()
    doc = uid = None
    for i, line in enumerate(lines):
        head, _, raw = line.partition(b'||')
        if not raw.startswith(b'{'):
            continue
        h = json.loads(head)
        b = json.loads(raw.rstrip(b'|\r\n'))
        tag = h['type']
        if tag == 'DOCHEAD':
            doc, uid = b['docType'], b['uuid']
        if tag == 'META' and doc == 'DEVICE':
            ensure(uid not in devices, '设备元数据重复')
            devices[uid] = (i, b)
        if doc not in ('PCB', 'SCH_PAGE'):
            continue
        if b.get('netName'):
            nets.add(b['netName'])
        if tag == 'COMPONENT':
            if b.get('locked'):
                frozen.add(h['id'])
            if b.get('attrs', {}).get('DeviceName'):
                links[h['id']] = json.loads(b['attrs']['DeviceName'])['uuid']
        if tag == 'ATTR':
            key, part = b['key'], b['parentId']
            if key == 'Designator':
                labels[part] = b['value']
            if key == 'Device':
                links[part] = b['value']
            if key in ('Name', 'Value'):
                overrides.append((i, b))
    eligible = {}
    for part, ref in labels.items():
        if not re.fullmatch('[RC][0-9]+', ref or '') or part in frozen:
            continue
        dev = links[part]
        row, meta = devices[dev]
        attr = meta['attributes']
        if (meta['title'] != {'R': 'RES', 'C': 'CAP'}[ref[0]] or
                not attr.get('Value') or attr.get('Value') != attr.get('Name') or
                attr.get('Supplier Part') or attr.get('Manufacturer Part') or
                list(links.values()).count(dev) != 1):
            continue
        ensure(list(labels.values()).count(ref) == 1, ref+' 位号重复')
        eligible[ref] = (attr['Value'], row, meta, part)
    return lines, eligible, overrides, nets


def inventory(source):
    _, pcb, sch = files(source)
    a, b = [parse(p.read_bytes())[1] for p in (pcb, sch)]
    return {k: v[0] for k, v in a.items() if k in b and b[k][0] == v[0]}


def number(ref, value):
    units = {'R': {'R': 1, 'k': 1000, 'M': 1000000},
             'C': {'pF': 1e-12, 'nF': 1e-9, 'uF': 1e-6}}[ref[0]]
    m = re.fullmatch(r'([0-9]{1,7}(?:\.[0-9]{1,6})?)([A-Za-z]+)', value)
    ensure(m and m[2] in units, ref+' 单位不正确，请使用 10k、100R、100nF 或 4.7uF 等形式')
    x = float(m[1])*units[m[2]]
    ensure((1 <= x <= 1e7) if ref[0] == 'R' else (1e-12 <= x <= 10.001e-6),
           ref+' 超出通用阻容改值范围')
    return x


def rewrite(data, changes, undo):
    lines, items, overrides, nets = parse(data)

    def save(i, record):
        head, _, raw = lines[i].partition(b'||')
        suffix = raw[len(raw.rstrip(b'|\r\n')):]
        lines[i] = head + b'||' + json.dumps(record, ensure_ascii=False, separators=(',', ':')).encode() + suffix

    for ref, value in changes.items():
        old, i, meta, part = items[ref]
        ensure(old == undo[ref], ref+' 原值不一致')
        meta['attributes'].update(Name=value, Value=value)
        save(i, meta)
        for j, b in overrides:
            if b['parentId'] == part and b.get('value') is not None:
                ensure(b['value'] == old and not b.get('locked'), ref+' 存在单独覆盖值或属性锁')
                b['value'] = value
                save(j, b)
    return b''.join(lines), nets


def prove(original, updated, changes, before):
    # 逆向只还原获准字段。对所有记录校验，保留走线、标注、用户属性及未知记录。
    reverted, _ = rewrite(updated, before, changes)
    old, new = original.splitlines(), reverted.splitlines()
    ensure(len(old) == len(new), '记录数量改变')
    for a, b in zip(old, new):
        if a != b:
            x, _, u = a.partition(b'||')
            y, _, v = b.partition(b'||')
            ensure(x == y and json.loads(u.rstrip(b'|')) == json.loads(v.rstrip(b'|')), '检测到非授权字段变化')

def export_native(dest, script, changes, codes=None, baseline=None, capture=False):
    def wrap(path):
        return 'await (async()=>{\n'+(ROOT/path).read_text('utf8')+'\n})()'

    js = 'const drc='+wrap('examples/01-blink555/drc_client.js')+';const files='+wrap('agent/tools/export.js')+''';
const pages=await eda.dmt_Schematic.getAllSchematicPagesInfo();
if(pages.length!==1)throw Error('原理图页数错误');
const tab=await eda.dmt_EditorControl.openDocument(pages[0].uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab);
const rules=await eda.sch_Drc.check(true,false,true);
const img=await eda.sch_ManufactureData.getPngFile(pages[0].name);
const bytes=new Uint8Array(await img.arrayBuffer());let bin='';
for(let i=0;i<bytes.length;i+=32768)bin+=String.fromCharCode.apply(null,bytes.subarray(i,i+32768));
return {drc,rules,png:btoa(bin),...files};
'''
    script.write_text(js, encoding='utf8')
    skill = Path(os.environ.get('EASYEDA_SKILL', 'D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts'))
    if skill.name != 'scripts':
        skill /= 'scripts'
    env = os.environ.copy()
    env.setdefault('LCEDA_PRO_CLI', 'D:/lceda-pro/lceda-pro.exe')
    proc = subprocess.run(['node', str(skill/'eda.js'), 'run', '--dir', str(dest), '--pcb', '--file', str(script)],
                          env=env, encoding='utf8', capture_output=True, timeout=240,
                          creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    ensure(proc.returncode == 0, '嘉立创导出失败 '+proc.stderr[-450:]+proc.stdout[:240])
    raw = json.loads(proc.stdout)
    ensure(raw.get('ok') is True, '客户端未成功返回')
    value = raw['value']
    rules = value['rules']
    ensure(isinstance(rules,list), '原理图规则检查未返回明细')
    normalized = sorted(json.dumps(r,sort_keys=True,ensure_ascii=False) for r in rules)
    if capture:
        ensure(all(r.get('type')=='warn' for r in rules), '源工程原理图有错误，请先处理')
    else:
        ensure(normalized == (baseline or []), '原理图检查结果变化，停止制造导出。'+str(rules)[:200])
    ensure(value['drc']['passed'] is True,
           '规则未通过 '+str([value['drc'], value['rules']])[:600])
    folder = dest/'manufacture'
    folder.mkdir()
    for name, ext in [('gerber', 'zip'), ('bom', 'xlsx'), ('cpl', 'xlsx')]:
        data = base64.b64decode(value[name]['b64'], validate=True)
        ensure(len(data) == value[name]['size'], name+' 文件长度异常')
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            ensure(z.namelist() and z.testzip() is None, name+' 文件校验失败')
        (folder/(name+'.'+ext)).write_bytes(data)
    (dest/'sch.png').write_bytes(base64.b64decode(value['png'], validate=True))
    rows = list(openpyxl.load_workbook(io.BytesIO((folder/'bom.xlsx').read_bytes()), read_only=True).active.values)
    bom = {ref.strip(): row[5] for row in rows[1:] if row[3] for ref in row[3].split(',')}
    for ref, val in changes.items():
        ensure(bom.get(ref) == val, ref+' 导出物料表数值不一致')
    if codes:
        materials = {ref.strip():row[8] for row in rows[1:] if row[3] for ref in row[3].split(',')}
        for ref,code in codes.items():
            ensure(materials.get(ref)==code,ref+' 导出料号与换料目标不一致')
    if capture:
        return normalized
    return {'pcb': value['drc'], 'schematic': value['rules'], 'parts': len(bom)}


def timing_parts(src,values):
    from boardreview import read_pair
    sheets,boards=read_pair(src)
    ensure(len(sheets)==len(boards)==1 and sheets[0].count==boards[0].count==1,'自动调频需要单页单板')
    pcb=boards[0]
    timers=[pcb.pads[k] for r,k in pcb.refs.items() if pcb.info(r)['title'].upper() in ('TLC555CDR','TLC555CD','NE555DR','NE555P')]
    ensure(len(timers)==1,'自动调频需要唯一且可识别的 555 定时器')
    p=timers[0]
    ensure(all(p.get(str(i)) for i in [1,2,3,4,6,7,8]) and p['2']==p['6'] and p['4']==p['8']
           and len({p[k] for k in '13678'})==5,'无法确认标准无稳态连接')
    def find(kind,a,b):
        refs=[r for r,k in pcb.refs.items() if r.startswith(kind) and set(pcb.pads[k].values())=={p[a],p[b]}]
        ensure(len(refs)==1 and refs[0] in values,'定时阻容不唯一或不支持改值')
        return refs[0]
    upper,lower,cap=find('R','8','7'),find('R','7','6'),find('C','6','1')
    for r,k in pcb.refs.items():
        if pcb.pads[k] is p or r in (upper,lower,cap) or r.startswith('TP'):
            continue
        ensure(not set(pcb.pads[k].values()) & {p['6'],p['7']},'发现额外的定时支路，请手动核对')
    return upper,lower,cap


def patch(source, dest, changes, locks):
    source, dest = Path(source).resolve(), Path(dest).resolve()
    ensure(not dest.exists() and not dest.is_relative_to(source), '新版须另存到原工程外尚不存在的目录')
    ensure(changes, '未指定改动')
    paths = files(source)
    original = [p.read_bytes() for p in paths]
    values = inventory(source)
    for k, v in changes.items():
        ensure(k in values, k+' 不是可改值的独立通用阻容')
        ensure(k not in locks, k+' 已锁定')
        number(k, v)
        ensure(v != values[k], k+' 未改变')
    before = {k: values[k] for k in changes}
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent, ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)/'native'
        root.mkdir()
        updated = [original[0]]
        for data in original[1:]:
            new, _ = rewrite(data, changes, before)
            prove(data, new, changes, before)
            updated.append(new)
        for p, content in zip(paths, updated):
            target = root/p.relative_to(source)
            target.parent.mkdir(exist_ok=True, parents=True)
            target.write_bytes(content)
        result = export_native(root, Path(tmp)/'export.js', changes)
        def digest(data):
            return [hashlib.sha256(block).hexdigest() for block in data]
        ensure([p.read_bytes() for p in paths] == original, '原工程有并发修改，请重新打开')
        for p, content in zip(paths, updated):
            (root/p.relative_to(source)).write_bytes(content)
        ensure(inventory(root) == {**values, **changes}, '回读参数与改版要求不一致')
        result.update(before=before, after=changes, locks=locks, geometry_locked=True,
                      networks_locked=True, original_sha256=digest(original), revised_sha256=digest(updated),
                      note='仅更新阻容标称值，打样前复核料号、耐压、功耗、容差和受影响功能。')
        try:
            upper,lower,cap=timing_parts(source,values)
        except ValueError:
            pass
        else:
            def frequency(v):
                return round(1.44/((number(upper,v[upper])+2*number(lower,v[lower]))*number(cap,v[cap])),6)
            result.update(before_hz=frequency(values), after_hz=frequency({**values, **changes}))
        (root/'patch.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf8')
        staged = Path(tmp)/'verified'
        shutil.copytree(root, staged)
        staged.rename(dest)
        return result
