"""从当前工程恢复位号、采购信息和引脚映射。所有检查在本地完成。"""
from collections import defaultdict
from pathlib import Path
import csv
import hashlib
import json
import os
import re
import subprocess
import zipfile

from nativepatch import ensure
import pinrules

MAX_BYTES = 128 * 1024 * 1024


def documents(path):
    """解析目录或单文件包。压缩包仅读取内部文档流。"""
    path = Path(path)
    if path.is_file() and path.suffix.lower() == '.epro2':
        with zipfile.ZipFile(path) as archive:
            streams = [x for x in archive.infolist() if x.filename.lower().endswith('.epru')]
            ensure(len(streams) == 1 and streams[0].file_size <= MAX_BYTES, '需要一个不超过 128 MB 的工程文档流')
            yield archive.read(streams[0])
        return
    if path.is_file() and path.suffix.lower() == '.eprj3':
        path = path.parent
    ensure(path.is_dir() and len(list(path.glob('*.eprj3'))) == 1, '请选择工程目录、.eprj3 或 .epro2')
    paths = sorted(path.glob('sch/**/*.esch2')) + sorted(path.glob('pcb/*.epcb2'))
    ensure(paths and sum(f.stat().st_size for f in paths) <= MAX_BYTES, '原生图纸缺失或合计超过 128 MB')
    for f in paths:
        ensure(f.resolve().is_relative_to(path.resolve()), '图纸路径越界')
        yield f.read_bytes()


class Drawing:
    def __init__(self, data, target):
        self.lines = data.splitlines(keepends=True)
        self.devices = {}
        self.packages = {}
        self.pad_data = defaultdict(list)
        self.pad_positions = defaultdict(lambda: defaultdict(list))
        self.components = {}
        self.attributes = defaultdict(dict)
        self.pads = defaultdict(dict)
        self.symbols = defaultdict(dict)
        self.nets = set()
        self.nc = set()
        self.issues = []
        self.refs = {}
        self.count = 0
        self.tracks = 0
        self.vias = 0
        doc = uid = None
        for i, line in enumerate(self.lines):
            head, _, body = line.partition(b'||')
            if not body.startswith(b'{'):
                continue
            try:
                hdr = json.loads(head)
                item = json.loads(body.rstrip(b'|\r\n'))
            except ValueError:
                self.issues.append(f'记录损坏，第 {i+1} 行')
                continue
            tag, key = hdr.get('type'), hdr.get('id')
            if tag == 'DOCHEAD':
                doc, uid = item.get('docType'), item.get('uuid')
                if doc == target:
                    self.count += 1
            if doc == 'DEVICE' and tag == 'META':
                self.devices[uid] = item
            if doc == 'FOOTPRINT':
                if tag == 'META':
                    self.packages[uid] = item.get('title') or ''
                elif tag == 'PAD':
                    self.pad_data[uid].append(item)
                    self.pad_positions[uid][str(item.get('num'))].append((item.get('centerX'), item.get('centerY')))
            if doc == 'SYMBOL':
                if tag == 'PIN':
                    self.symbols[uid][key] = dict(x=item.get('x'), y=item.get('y'), rotation=item.get('rotation'))
                elif tag == 'ATTR' and item.get('key') in ('Pin Number','Pin Name','Pin Type'):
                    pin = self.symbols[uid].get(item.get('parentId'))
                    if pin is not None:
                        pin[item['key']] = item.get('value')
            if doc != target:
                continue
            if tag == 'COMPONENT':
                self.components[key] = (i, item)
            elif tag == 'ATTR':
                parent, field, value = item.get('parentId'), item.get('key'), item.get('value')
                self.attributes[parent][field] = (i, item)
                if field == 'NET' and value:
                    self.nets.add(value)
                if field == 'NO_CONNECT' and value == 'yes':
                    self.nc.add(parent)
            elif tag == 'PAD_NET':
                parts = json.loads(key) if isinstance(key,str) else key
                self.pads[parts[1]][str(parts[2])] = item.get('padNet') or ''
                if item.get('padNet'):
                    self.nets.add(item['padNet'])
            elif tag == 'LINE' and item.get('netName'):
                self.tracks += 1
            elif tag == 'VIA':
                self.vias += 1
        for part in self.components:
            ref = self.attr(part, 'Designator')
            if not ref or ref.endswith('?') or ref.startswith('$'):
                continue
            if ref in self.refs:
                self.issues.append(ref+' 位号重复')
            self.refs[ref] = part

    def attr(self, part, key):
        return self.attributes.get(part,{}).get(key,(None,{}))[1].get('value')

    def info(self, ref):
        part = self.refs[ref]
        dev = self.attr(part, 'Device')
        if not dev:
            name = self.components[part][1].get('attrs',{}).get('DeviceName')
            dev = json.loads(name)['uuid'] if name else None
        item = self.devices.get(dev,{})
        attrs = item.get('attributes',{})
        return dict(device=dev, title=item.get('title',''), value=self.attr(part,'Value') or attrs.get('Value'),
                    code=self.attr(part,'Supplier Part') or attrs.get('Supplier Part'),
                    footprint=self.attr(part,'Footprint') or attrs.get('Footprint'),
                    symbol=self.attr(part,'Symbol') or attrs.get('Symbol'))

    def pin_signature(self, ref):
        pins = self.symbols.get(self.info(ref)['symbol'],{})
        return sorted((v.get('Pin Number'),v['x'],v['y'],v['rotation']) for v in pins.values())

    def empty_pins(self):
        out = set()
        for ref,part in self.refs.items():
            for key,pin in self.symbols.get(self.info(ref)['symbol'],{}).items():
                if part+'-'+key in self.nc:
                    out.add((ref,str(pin.get('Pin Number'))))
        return out


def read_pair(path):
    sheets, boards = [], []
    for data in documents(path):
        for kind,lst in [('SCH_PAGE',sheets),('PCB',boards)]:
            if kind.encode() in data:
                drawing = Drawing(data,kind)
                if drawing.count:
                    lst.append(drawing)
    return sheets,boards


def compare(sheets,boards):
    issues, names, refs = [],set(),set()
    for page in sheets:
        issues.extend(page.issues)
        issues.extend(r+' 跨页重号' for r in sorted(refs & page.refs.keys()))
        refs.update(page.refs)
        names.update(page.nets)
    for pcb in boards:
        issues.extend(pcb.issues)
        names.update(pcb.nets)
        for page in sheets:
            for ref in sorted(page.refs.keys() & pcb.refs.keys()):
                a,b = page.info(ref),pcb.info(ref)
                for k,label in [('code','采购料号'),('footprint','封装'),('value','标称值')]:
                    if a[k] and b[k] and a[k]!=b[k]:
                        if k=='footprint' and page.pad_data.get(a[k]) and page.pad_data[a[k]]==pcb.pad_data.get(b[k]):
                            issues.append(f'{ref} 封装标识不同，焊盘记录相同，需核对库版本和其余图形')
                        else:
                            issues.append(f'{ref} {label}不一致，{a[k]} / {b[k]}')
    by_name = defaultdict(set)
    for net in names:
        by_name[net.casefold()].add(net)
    for values in by_name.values():
        if len(values)>1:
            issues.append('网络仅大小写不同，'+' / '.join(sorted(values)))
    for name in sorted(names):
        if 'UART' in name and name.replace('UART','URAT') in names:
            issues.append('疑似网络拼写差异，'+name+' / '+name.replace('UART','URAT'))
    return list(dict.fromkeys(issues))


def cli(path, command):
    skill = Path(os.environ.get('EASYEDA_SKILL','D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts'))
    result = subprocess.run(['node',str(skill/command),'--dir',str(path),'--json'],
                            encoding='utf8',capture_output=True,timeout=90,
                            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    ensure(result.returncode == 0, '无法恢复引脚，请核对工程索引、图纸和 Node.js')
    return json.loads(result.stdout)


def pins(path,sch,pcb):
    raw = cli(path,'pins.js')
    nets = {ref:pcb.pads[k] for ref,k in pcb.refs.items()}
    missing = sch.empty_pins()
    rows,errors,seen = [],[],set()
    for item in raw:
        r,pin,name,net = item['ref'],str(item['pin']),item['name'],item['net'] or ''
        if r not in sch.refs:
            continue
        seen.add((r,pin))
        pad = nets.get(r,{}).get(pin)
        if pad is None and r not in nets and sch.attr(sch.refs[r],'Convert to PCB')=='no':
            continue
        if not net and not pad and (r,pin) in missing:
            continue
        if not net or pad!=net:
            errors.append(f'{r}.{pin} 原理图 {net or "空"} / 焊盘 {pad or "空"}')
            continue
        rows.append([r,pin,name,net])
    for r,mapping in nets.items():
        for pin,net in mapping.items():
            if net and (r,pin) not in seen:
                errors.append(f'{r}.{pin} 焊盘网络 {net} 缺少对应原理图引脚')
    if not rows:
        errors.append('未获得可核对的引脚')
    return rows,errors


def inspect(path,with_pins=True):
    path=Path(path)
    sheets,boards=read_pair(path)
    errors=compare(sheets,boards)
    count=sum(p.count for p in sheets)
    board_count=sum(p.count for p in boards)
    parts={}
    for sch in sheets:
        for r in sch.refs:
            info=sch.info(r)
            if re.fullmatch('[RC][0-9]+',r) and info['value']:
                parts[r]=[info['value'],info['code'] or '通用阻容']
    rows=[]
    status='仅检查图纸属性'
    manual=None
    if count==board_count==1:
        manual=pinrules.inspect_pair(sheets[0],boards[0])
        errors.extend(manual['errors'])
    if with_pins and count==board_count==1 and path.suffix.lower()!='.epro2':
        try:
            rows,issues=pins(path.parent if path.is_file() else path,sheets[0],boards[0])
            errors.extend(issues)
            status=f'引脚一致 {len(rows)}，待核对 {len(issues)}'
        except (OSError,ValueError,subprocess.SubprocessError) as exc:
            errors.append(str(exc))
    if count==0 or board_count==0:
        errors.append('未同时取得原理图与 PCB')
    if manual and (manual['matched'] or manual['pending']):
        status+=f" · 引脚表比对 {len(manual['matched'])} 件，未覆盖 {len(manual['pending'])} 件，方向未确认 {manual['unknown']} 脚"
    return dict(manual=manual,pages=count,boards=board_count,parts=parts,errors=errors,pins=rows,status=status,
                tracks=sum(p.tracks for p in boards),vias=sum(p.vias for p in boards))


def safe_cell(v):
    v=str(v or '')
    return "'"+v if v.lstrip().startswith(('=','+','-','@')) else v


def report(path, dest):
    data=inspect(path)
    dest.mkdir(parents=True,exist_ok=True)
    (dest/'review.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
    manual=data['manual']
    if manual and (manual['matched'] or manual['pending']):
        with (dest/'pin_audit.csv').open('w',encoding='utf-8-sig',newline='') as f:
            writer=csv.writer(f)
            writer.writerow(['位号','型号','封装','规则脚数','方向待定脚数','数据线 / 时钟线与七位地址','依据','原厂资料','结果'])
            for row in manual['matched']:
                writer.writerow([safe_cell(str(v)) for v in row])
            for ref,model,note in manual['pending']:
                writer.writerow([safe_cell(ref),safe_cell(model),'','','','','','',safe_cell(note)])
            for error in manual['errors']:
                writer.writerow(['','','','','','','','',safe_cell(error)])
    if not data['pins'] or data['errors']:
        return data
    lines=['/* 仅表示已核对的物理引脚号，使用前按芯片手册配置复用功能。 */','#pragma once','']
    keys=set()
    checks=['/* 编译时比对生成时的物理脚号，不能替代引脚复用或实板测试。 */',
            '#include "board_pins.h"','']
    for ref,pin,name,net in data['pins']:
        if not (re.fullmatch(r'U\d+',ref) and pin.isdigit() and re.match(r'P[A-K]\d+',name or '')):
            continue
        key='WB_'+ref+'_'+re.sub('[^A-Z0-9_]','_',net.upper())+'_PIN'
        if key in keys:
            key+='_'+pin
        if key in keys:
            continue
        keys.add(key)
        checks.extend([f'#if !defined({key}) || ({key} != {int(pin)})',f'#error "{key} physical pin mismatch"','#endif'])
        lines.append(f'#define {key} {int(pin)} /* {re.match(r"P[A-K][0-9]+",name)[0]} */')
    if keys:
        (dest/'check_pins.c').write_text('\n'.join(checks+['int wb_pin_check(void) { return 0; }'])+'\n','utf8')
        (dest/'board_pins.h').write_text('\n'.join(lines)+'\n','utf8')
    with (dest/'verified_pins.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['位号','物理脚号','引脚名称','网络'])
        for row in data['pins']:
            w.writerow([safe_cell(v) for v in row])
    return data
