"""离线核对已入库的许愿台 A、B 图板，并在内存演示一次越权改网。"""
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'scratch/review-demo'


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def put(table, key, value, label):
    require(key not in table, f'{label}重复，{key}')
    table[key] = value


def records(data):
    doc = uid = None
    for n, line in enumerate(data.splitlines(), 1):
        if not line:
            continue
        head, _, raw = line.partition(b'||')
        if raw == b'|' and json.loads(head)['type'] == 'ATTR':
            continue
        require(raw.startswith(b'{'), f'无法解析第 {n} 行')
        h = json.loads(head)
        obj = json.loads(raw.rstrip(b'|'))
        if h['type'] == 'DOCHEAD':
            doc, uid = obj['docType'], obj['uuid']
        yield doc, uid, h['type'], h.get('id'), obj


def drawing(data, kind):
    rows = list(records(data))
    devices, components, attrs = {}, {}, defaultdict(dict)
    require(sum(doc == kind and tag == 'DOCHEAD' for doc, _, tag, _, _ in rows) == 1,
            '仅支持案例 A、B 的单页单板记录')
    for doc, uid, tag, key, obj in rows:
        if doc == 'DEVICE' and tag == 'META':
            put(devices, uid, obj['attributes'], '器件库记录')
        if doc != kind:
            continue
        if tag == 'COMPONENT':
            put(components, key, obj, '元件记录')
        if tag == 'ATTR' and obj['key'] in (
                'Designator', 'Device', 'Symbol', 'Footprint', 'NET', 'NO_CONNECT',
                'Name', 'Value', 'Manufacturer Part', 'Supplier Part'):
            put(attrs[obj['parentId']], obj['key'], obj.get('value'), '属性')
    refs, parts = {}, {}
    for key, component in components.items():
        labels = attrs[key]
        ref = labels.get('Designator')
        if not ref:
            require(kind == 'SCH_PAGE', 'PCB 器件缺少位号')
            continue
        put(refs, ref, key, '位号')
        dev = devices[labels['Device']]
        for field in ('Value', 'Manufacturer Part', 'Supplier Part', 'Footprint', 'Symbol'):
            require(not labels.get(field) or labels[field] == dev.get(field), f'{ref} 的 {field} 属性冲突')
        require(not labels.get('Name') or labels['Name'] == dev.get('Name'), f'{ref} 名称冲突')
        if dev.get('Value'):
            require(dev['Value'] == dev.get('Name'), f'{ref} 标称值与名称冲突')
        parts[ref] = dict(value=dev.get('Value') or dev.get('Manufacturer Part') or dev['Name'],
                          footprint=json.loads(dev['FootprintName'])['name'],
                          code=dev.get('Supplier Part'), fp=dev['Footprint'], symbol=dev['Symbol'])
    return rows, components, attrs, refs, parts


def schematic(data):
    """按本例正交旋转还原引脚端点，只接受有明确网络名或悬空标记的引脚。"""
    rows, components, attrs, refs, parts = drawing(data, 'SCH_PAGE')
    pins, numbers, wires = defaultdict(dict), {}, defaultdict(set)
    for doc, uid, tag, key, obj in rows:
        if doc == 'SYMBOL' and tag == 'PIN':
            put(pins[uid], key, (obj['x'], obj['y']), '符号引脚')
        if doc == 'SYMBOL' and tag == 'ATTR' and obj['key'] == 'Pin Number':
            put(numbers, (uid, obj['parentId']), str(obj['value']), '符号脚号')
        if doc == 'SCH_PAGE' and tag == 'LINE':
            net = attrs[obj['lineGroup']]['NET']
            require(net, '原理图导线缺少网络名')
            for side in ('start', 'end'):
                wires[obj[side + 'X'], obj[side + 'Y']].add(net)
    nets = {}
    for ref, key in refs.items():
        inst = components[key]
        symbol = parts[ref]['symbol']
        angle = inst['rotation']
        require(not inst.get('isMirror') and angle in (0, 90, 180, 270) and pins[symbol],
                f'{ref} 符号变换不受支持')
        for pin, (x, y) in pins[symbol].items():
            for _ in range(int(angle // 90)):
                x, y = -y, x
            target = wires[inst['x'] + x, inst['y'] + y]
            blank = attrs[key + '-' + pin].get('NO_CONNECT') == 'yes'
            label = ref + '.' + numbers[symbol, pin]
            require(len(target) + int(blank) == 1, f'{label} 端点未接、短接或空脚标记冲突')
            put(nets, label, '' if blank else next(iter(target)), '原理图引脚')
    return parts, nets


def board(data):
    rows, components, _, refs, parts = drawing(data, 'PCB')
    names = {key: ref for ref, key in refs.items()}
    pads, nets, outlines = defaultdict(dict), {}, []
    for doc, uid, tag, key, obj in rows:
        if doc == 'FOOTPRINT' and tag == 'PAD':
            put(pads[uid], key, obj, '封装焊盘')
        if doc == 'PCB' and tag == 'POLY' and obj.get('polyType') == 'BOARD_OUTLINE':
            outlines.append(obj['path'])
        if doc == 'PCB' and tag == 'PAD_NET':
            record, owner, number, pad = json.loads(key)
            ref = names[owner]
            label = f'{ref}.{number}'
            require(record == tag and isinstance(obj['padNet'], str), f'{label} 焊盘记录无效')
            put(nets, label, (obj['padNet'], pad), '焊盘网络')
    for ref, key in refs.items():
        item = components[key]
        part = parts[ref]
        part['position'] = [item[k] for k in ('x', 'y', 'angle', 'layerId')]
        geometry = pads[part['fp']]
        require(geometry, f'{ref} 封装无焊盘')
        physical = set()
        for pad, obj in geometry.items():
            label = f"{ref}.{obj['num']}"
            # J2 固定片仅存在于封装，不属于电气 PAD_NET。
            if label in ('J2.MP1', 'J2.MP2'):
                continue
            require(label in nets and nets[label][1] == pad, f'{label} 缺少焊盘网络或封装焊盘错配')
            physical.add(label)
        require({l for l in nets if l.startswith(ref + '.')} == physical, f'{ref} 多出未知焊盘')
        part['geometry'] = sha256(json.dumps(geometry, sort_keys=True).encode()).hexdigest()
    require(len(outlines) == 1, '板框缺失或不唯一')
    return parts, {k: v[0] for k, v in nets.items()}, outlines[0]


def snapshot(case):
    path = ROOT / 'cases' / case / 'out'
    pcb_file, = (path / 'pcb').glob('*.epcb2')
    sch_file, = (path / 'sch').rglob('*.esch2')
    pcb, sch = pcb_file.read_bytes(), sch_file.read_bytes()
    parts, nets, outline = board(pcb)
    symbols, wires = schematic(sch)
    require(parts.keys() == symbols.keys(), f'{case} 原理图与 PCB 位号集合不符')
    for ref, part in parts.items():
        require(all(part[k] == v for k, v in symbols[ref].items()), f'{case} {ref} 图板器件属性不符')
        # 两次生成的库对象编号可以不同，跨工程比较实际封装焊盘和关键物料属性。
        del part['fp'], part['symbol']
    return dict(parts=parts, nets=nets, wires=wires, outline=outline,
                sha256={'pcb': sha256(pcb).hexdigest(), 'sch': sha256(sch).hexdigest()})


def differences(before, after, field):
    errors = []
    for name in sorted(before.keys() | after.keys()):
        old, new = before.get(name, '缺失'), after.get(name, '缺失')
        if old != new:
            errors.append(f'{name} {field}，{old or "空脚"} → {new or "空脚"}')
    return errors


def compare(a, b):
    issues = []
    for case, data, count in [('A', a, 68), ('B', b, 69)]:
        if len(data['nets']) != count or list(data['nets'].values()).count('') != 8:
            issues.append(f'{case} 焊盘网络数量或空脚数量不符')
        issues.extend(differences(data['wires'], data['nets'], case + ' 图板网络不符'))
    if a['outline'] != b['outline']:
        issues.append('板框发生变化')
    if len(a['parts']) != 20 or set(b['parts']) != set(a['parts']) | {'TP1'} or 'TP1' in a['parts']:
        issues.append('仅允许在 20 个原器件上新增 TP1')
    if a['parts'].get('C5', {}).get('value') != '4.7uF':
        issues.append('A 的 C5 应为 4.7uF')
    for label, expected_net in [('C5.1', 'THRS'), ('C5.2', 'GND'), ('R8.1', 'VBAT')]:
        if a['nets'].get(label) != expected_net:
            issues.append(f'原板 {label} 应接 {expected_net}')
    for ref in sorted(a['parts'].keys() & b['parts'].keys()):
        expected = a['parts'][ref].copy()
        if ref == 'C5':
            expected['value'] = '10uF'
        for k, label in [('position', '坐标、角度或所在层'), ('value', '标称值或型号'),
                         ('footprint', '封装'), ('code', '料号'), ('geometry', '封装焊盘几何')]:
            if expected[k] != b['parts'][ref][k]:
                issues.append(f'{ref} {label}不符合约束')
    tp = b['parts'].get('TP1', {})
    if (tp.get('position'), tp.get('value'), tp.get('footprint')) != ([1110, 320, 0, 1], 'TEST_POINT', 'TP0.5'):
        issues.append('TP1 的位置、型号或封装不符')
    issues.extend(differences({**a['nets'], 'TP1.1': 'OUT'}, b['nets'], '焊盘网络超出授权'))
    return issues


def generate():
    a, b = snapshot('A'), snapshot('B')
    errors = compare(a, b)
    require(not errors, '；'.join(errors))
    require(b['nets']['R8.1'] == 'VBAT', 'R8.1 原网络不符，停止模拟')
    simulated = deepcopy(b)
    simulated['nets']['R8.1'] = 'GND'
    refused = compare(a, simulated)
    require(any('R8.1 焊盘网络超出授权' in e for e in refused), '反例未被拦截')
    return {'A': a, 'B': b, '实际差异': ['C5 从 4.7 µF 改为 10 µF', '新增 TP1.1，接至 OUT'],
            '模拟拒绝': refused}


def page(report):
    a, b = report['A'], report['B']
    def row(key):
        ref = key.split('.')[0]
        old = a['nets'].get(key, '—')
        new = b['nets'][key]
        status = '新增' if key not in a['nets'] else '空脚' if not new else '保持'
        return (f'<tr><th scope="row">{escape(key)}</th><td>{escape(old or "空脚")}</td>'
                f'<td>{escape(new or "空脚")}</td><td>{status}</td>'
                f'<td>{escape(b["parts"][ref]["value"])}</td></tr>')
    checks = ''.join(row(k) for k in sorted(b['nets']))
    refused = ''.join(f'<li>{escape(s)}</li>' for s in report['模拟拒绝'])
    hashes = ''.join(f'<p>{case} · {kind}<br><code>{digest}</code></p>'
                     for case in ('A', 'B') for kind, digest in report[case]['sha256'].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>许愿台 · 定时灯改版核对</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f5f6ef;color:#102c33;font:16px/1.7 "Microsoft YaHei",sans-serif}}
header{{background:#081f2a;color:#f5f6ef}}main,header div{{width:min(92%,880px);margin:auto;padding:28px 0}}
h1,h2,h3,p{{margin:0 0 10px}}h1{{font-size:clamp(24px,4vw,40px);line-height:1.28}}h2{{font-size:22px}}
header p:first-child{{color:#7ae4cd;font-weight:700}}header p:last-child{{color:#c3d9da}}
section{{margin:0 0 26px}}.alert{{background:#fff0d9;border-left:4px solid #d68930;padding:16px 20px;color:#552d0a}}
ol,ul{{margin:8px 0;padding-left:22px}}code{{overflow-wrap:anywhere;white-space:normal}}
summary{{font-weight:700;cursor:pointer}}.scroll{{overflow:auto;max-height:64vh}}table{{width:100%;border-collapse:collapse;text-align:left;font-size:15px}}
thead{{position:sticky;top:0;background:#194549;color:white}}th,td{{padding:8px 9px;white-space:nowrap;border-bottom:1px solid #ccd7d3}}
tbody tr:nth-child(2n){{background:#e8efea}}tbody tr:hover{{background:#cce8df}}.ok{{color:#096051}}
@media(max-width:540px){{th,td{{padding:6px 4px;font-size:13px}}.alert{{padding:12px}}}}
</style></head><body>
<header><div><p>许愿台　/　A 原板 → B 改版</p><h1>多了一个测试点，原来的网络动了吗？</h1>
<p>只读对照两份入库工程的原理图与 PCB。下方的改网反例仅在内存中模拟。</p></div></header>
<main><section><h2 class="ok">实际核对通过 · 原有 68 条焊盘映射保持一致</h2>
<p>原板含 20 个元件、60 条非空网络映射和 8 个空脚。改版共 21 个元件、69 条映射。原器件的 PCB 坐标、角度、所在层和板框未变。</p>
<ol><li>C5 从 4.7 µF 改为 10 µF，保留 THRS 与 GND 两端。</li>
<li>新增 TP1.1 接至 OUT，位置为 (1110, 320) mil，顶层，角度 0°。</li></ol></section>
<section class="alert"><h2>模拟拦截 · 假设 R8 的 1 脚被误接到地</h2>
<p>只修改内存中的一条焊盘记录。焊盘总数仍是 69，逐脚核对发现两处冲突。</p><ul>{refused}</ul>
<p>本例没有向工程写入改动，也未调用 EDA 执行回滚。</p></section>
<section><h2>逐脚查看 A 与 B 的对应关系</h2>
<p>原理图端点与 PCB 网络逐脚一致。空脚须有明确的未连接标记。J2 两个机械固定片不计入电气映射。</p>
<div class="scroll" tabindex="0" role="region" aria-label="前后网络对照，可滚动">
<table><thead><tr><th>位号.脚</th><th>A 网络</th><th>B 网络</th><th>状态</th><th>B 值或型号</th></tr></thead>
<tbody>{checks}</tbody></table></div></section>
<section><h2>如何复查</h2><p>在源码根目录使用 Python 3.11 或更高版本运行 <code>python tools/review_demo.py</code>，无需模型、EDA 或第三方包。</p>
<p>仅检查本例的板框、元件属性和网络映射等约束。未验证实际铜箔连通性、制造规则、焊接和上电性能。</p>
<details><summary>原始图板文件的 SHA-256</summary>{hashes}</details></section>
</main></body></html>"""


def main():
    try:
        report = generate()
        html = page(report)
        require(OUT.resolve() == ROOT.resolve() / 'scratch/review-demo', '报告路径异常')
        OUT.mkdir(parents=True, exist_ok=True)
        for name, text in [('index.html', html), ('review.json', json.dumps(report, ensure_ascii=False, indent=2))]:
            target = OUT / name
            require(not target.is_symlink() and (not target.exists() or target.stat().st_nlink == 1), '报告文件路径异常')
            target.write_text(text + '\n', encoding='utf8', newline='\n')
    except (ValueError, KeyError, TypeError, OSError, AttributeError) as exc:
        print('本次未通过，请勿沿用先前的报告。', exc, file=sys.stderr)
        return 1
    print('实际核对通过。A 的 68 条映射保留，B 共 69 条。C5 改为 10 µF，新增 TP1.1 接 OUT。')
    print('模拟拒绝。' + '；'.join(report['模拟拒绝']))
    print('报告目录', OUT)
    return 0


if __name__ == '__main__':
    sys.exit(main())
