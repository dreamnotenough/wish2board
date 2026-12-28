"""有采购料号的原生工程改版。只从同一工程已使用的物料中匹配候选。"""
import json
from decimal import Decimal
from pathlib import Path
import re

import boardreview
import nativepatch
from nativepatch import ensure
from stockchange import FIELDS


REF = re.compile(r'[RC][0-9]+')
MATERIAL = FIELDS | {'Voltage Rating', 'Rated Voltage', 'Capacitor Type'}
SCALE = {'R': {'': 1, 'R': 1, 'k': 1000, 'K': 1000, 'M': 1000000},
         'C': {'pF': '1e-12', 'nF': '1e-9', 'uF': '1e-6'}}


def nominal(ref, text):
    """按完整单位比较，区分 MΩ 与 mΩ，避免误把毫欧当成兆欧。"""
    text = text.strip().replace('µ', 'u').replace('μ', 'u').replace('Ω', 'Ω')
    if ref.startswith('R'):
        text = text.removesuffix('Ω').rstrip()
    m = re.fullmatch(r'([0-9]{1,9}(?:\.[0-9]{1,9})?)\s*([A-Za-z]*)', text)
    units = SCALE[ref[0]]
    ensure(m and m[2] in units, ref+' 请填写明确阻容值，如 1kΩ、220R 或 100nF')
    x = Decimal(m[1]) * Decimal(units[m[2]])
    ensure(x > 0, ref+' 短接及零值器件请单独复核')
    return x


def is_stock(source, changes_text):
    if '@' in changes_text:
        return True
    targets = {term.partition('=')[0].strip().upper()
               for term in re.split('[,，;；\n]+', changes_text) if term.strip()}
    parts = boardreview.inspect(source, False)['parts']
    return any(k in parts and parts[k][1] != '通用阻容' for k in targets)


def _display(name, val):
    return name in (None, '', '={Value}', val)


def _check(sch, pcb, ref, donor):
    ensure(REF.fullmatch(donor) and donor[0] == ref[0], '请选择同类阻容的已有位号')
    for drawing in (sch, pcb):
        ensure(ref in drawing.refs and donor in drawing.refs, '位号必须同时出现在图板上')
        a, b = drawing.refs[ref], drawing.refs[donor]
        ensure(not drawing.components[a][1].get('locked'), ref+' 已锁定')
        old, new = drawing.info(ref), drawing.info(donor)
        ensure(old['footprint'] and old['footprint'] == new['footprint'], ref+' 封装不同')
        ensure(old['code'] and new['code'] and old['code'] != new['code']
               and old['value'] and new['value'], ref+' 需有不同的采购料号和完整标称值')
        ensure(nominal(ref, old['value']) != nominal(ref, new['value']), ref+' 标称值没有变化')
        fields, other = drawing.attributes[a], drawing.attributes[b]
        ensure(fields.keys() & MATERIAL == other.keys() & MATERIAL, ref+' 采购字段结构不同')
        ensure(not any(k.startswith(a+'-') for k in drawing.attributes), ref+' 含独立引脚属性')
        for part, info in [(a, old), (b, new)]:
            ensure(info['device'] and info['device'] in drawing.devices, ref+' 缺少关联设备')
            attrs = drawing.components[part][1].get('attrs') or {}
            ensure(_display(drawing.attr(part, 'Name'), info['value']) and
                   _display(attrs.get('Name'), info['value']), ref+' 存在自定义名称，请人工复核')
            if attrs.get('DeviceName'):
                ensure(json.loads(attrs['DeviceName']).get('uuid') == info['device'], ref+' 设备标识冲突')
            ensure(not (attrs.keys() & MATERIAL), ref+' 含额外采购覆盖项')
        for k in fields.keys() & MATERIAL:
            if drawing.attr(a, k) != drawing.attr(b, k):
                ensure(not fields[k][1].get('locked'), ref+' 采购属性已锁定')
        if drawing.attr(a, 'Name') == old['value']:
            ensure(not fields['Name'][1].get('locked'), ref+' 显示属性已锁定')
    for r in (ref, donor):
        first, second = sch.info(r), pcb.info(r)
        ensure(all(first[k] == second[k] for k in ('device','code','value','footprint')),
               r+' 图板属性不一致')
        pads = pcb.pads[pcb.refs[r]]
        ensure(set(pads) == {'1','2'} and all(pads.values()) and pads['1'] != pads['2'],
               r+' 须有两个分别连接到不同网络的焊盘')
        ensure(sch.attr(sch.refs[r], 'Add into BOM') != 'no', r+' 不在物料表中')
    sig = sch.pin_signature(ref)
    ensure([p[0] for p in sig] == ['1','2'] and sig == sch.pin_signature(donor),
           ref+' 符号引脚位置或编号不同')
    ensure(sch.attr(sch.refs[ref], 'Name') and sch.attr(sch.refs[donor], 'Name'),
           ref+' 原理图缺少名称')


def _candidate(sch, pcb, ref, expr, changes):
    if expr.startswith('@'):
        donor = expr[1:].upper()
        ensure(donor not in changes, '供料位号须保持原值')
        _check(sch, pcb, ref, donor)
        return donor
    goal = nominal(ref, expr)
    ensure(goal != nominal(ref, sch.info(ref)['value']), ref+' 标称值没有变化')
    matches, reasons = {}, []
    for donor in sorted(sch.refs):
        if not REF.fullmatch(donor) or donor[0] != ref[0] or donor in changes:
            continue
        item = sch.info(donor)
        if not item['code'] or not item['value']:
            continue
        try:
            if nominal(donor, item['value']) != goal:
                continue
        except ValueError:
            continue
        try:
            _check(sch, pcb, ref, donor)
        except ValueError as exc:
            reasons.append(str(exc))
            continue
        matches.setdefault(item['code'], donor)
    ensure(matches, f'{ref} 未找到符合 {expr} 的同封装板上物料。'+
           (reasons[0] if reasons else '请检查数值、单位或供料位号'))
    ensure(len(matches) == 1, f'{ref} 有多种符合的料号，请指定 '+
           ' 或 '.join('@'+v for v in matches.values()))
    return next(iter(matches.values()))


def prepare(source, changes, locks):
    ensure(changes, '没有指定换料项')
    sheets, boards = boardreview.read_pair(source)
    ensure(len(sheets) == len(boards) == 1 and sheets[0].count == boards[0].count == 1,
           '换料需要单页单板工程')
    sch, pcb = sheets[0], boards[0]
    issues = boardreview.compare(sheets, boards)
    ensure(not issues, '换料前请先核对图板。'+'、'.join(issues[:3]))
    ensure(set(locks) <= sch.refs.keys() & pcb.refs.keys(), '有锁定位号不在图板内')
    before, after = {}, {}
    for ref, expr in changes.items():
        ensure(REF.fullmatch(ref) and ref in sch.refs and ref in pcb.refs, ref+' 不在原图或板上')
        ensure(ref not in locks, ref+' 已锁定')
        ensure(sch.info(ref)['value'] and sch.info(ref)['code'], ref+' 无料号，请将通用阻容改值单独处理')
        donor = _candidate(sch, pcb, ref, expr.strip(), changes)
        before[ref] = sch.info(ref)
        after[ref] = dict(sch.info(donor), donor=donor,
                          nets=sorted(pcb.pads[pcb.refs[ref]].values()))
    return before, after


def _rewrite(data, kind, after):
    drawing = boardreview.Drawing(data, kind)
    lines = drawing.lines.copy()
    allowed = {}

    def update(index, field, value):
        head, _, raw = lines[index].partition(b'||')
        body = raw.rstrip(b'|\r\n')
        obj = json.loads(body)
        if obj.get(field) == value:
            return
        ensure(not obj.get('locked'), '目标器件或属性已锁定')
        allowed.setdefault(index, {})[field] = value
        obj[field] = value
        lines[index] = head+b'||'+json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode()+raw[len(body):]

    for ref, item in after.items():
        a, b = drawing.refs[ref], drawing.refs[item['donor']]
        attrs = drawing.attributes[a]
        old = drawing.info(ref)['value']
        for key in MATERIAL & attrs.keys():
            update(attrs[key][0], 'value', drawing.attr(b, key))
        if drawing.attr(a, 'Name') == old:
            update(attrs['Name'][0], 'value', item['value'])
        i, part = drawing.components[a]
        donor = drawing.components[b][1]
        if kind == 'SCH_PAGE':
            update(i, 'partId', donor['partId'])
        current = dict(part.get('attrs') or {})
        replacement = donor.get('attrs') or {}
        if current.get('Name') == old:
            current['Name'] = item['value']
        if current.get('DeviceName') or replacement.get('DeviceName'):
            ensure(current.get('DeviceName') and replacement.get('DeviceName'), ref+' 设备标识结构不同')
            current['DeviceName'] = replacement['DeviceName']
        if current:
            update(i, 'attrs', current)
    updated = b''.join(lines)
    _verify(data, updated, allowed)
    return updated


def _verify(data, updated, allowed):
    """逐条核对原记录，检查几何、走线、约束、位号和未授权属性均不变。"""
    original, revised = data.splitlines(keepends=True), updated.splitlines(keepends=True)
    ensure(len(original) == len(revised), '图纸记录数量改变')
    for i, (a, b) in enumerate(zip(original, revised)):
        if i not in allowed:
            ensure(a == b, f'第 {i+1} 行出现非授权变化')
            continue
        head, _, raw = a.partition(b'||')
        head2, _, raw2 = b.partition(b'||')
        expected = json.loads(raw.rstrip(b'|\r\n'))
        expected.update(allowed[i])
        ensure(head == head2 and expected == json.loads(raw2.rstrip(b'|\r\n')),
               f'第 {i+1} 行出现非授权属性变化')


def patch(source, dest, changes, locks):
    source = Path(source).resolve()
    paths = nativepatch.files(source)
    original = [f.read_bytes() for f in paths]
    before, after = prepare(source, changes, locks)
    updated = [original[0], _rewrite(original[1], 'PCB', after),
               _rewrite(original[2], 'SCH_PAGE', after)]
    result = dict(old_parts=before, new_parts=after, locks=locks,
                  donors={k:'@'+v['donor'] for k,v in after.items()},
                  before={k:v['value'] for k,v in before.items()},
                  after={k:v['value'] for k,v in after.items()},
                  note='使用同一板内已有物料。打样前请核对功耗、容差、耐压、介质、温度范围和适用等级。')
    return nativepatch.publish(source, dest, paths, original, updated, result)
