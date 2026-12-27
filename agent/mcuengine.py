"""从 STM32 受检电路库选型，生成可独立使用的工程、固件及测试计划。"""
from pathlib import Path
from collections import Counter
from datetime import datetime
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
GROUPS = {
    'F21':'competition','P41':'competition','K41':'competition',
    **{f'L{i}': 'integrated' for i in range(1,13)},
    **{f'S{i:02}': 'series' for i in range(1,19)},
    **{k: 'advanced' for k in ['AF']+[f'B{i}{j}' for i in (2,4,6) for j in (1,2,3)]}
}


def _read(path):
    return path.read_text(encoding='utf-8-sig')


def _json(path):
    return json.loads(_read(path))


def _write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf8')


def _check(ok, message):
    if not ok:
        raise ValueError(message)


def _entry(k):
    board = _json(ROOT/GROUPS[k]/k/'design.json')
    parts = {p['id']:p['value'] for p in board['parts']}
    devices = [v for key,v in parts.items() if key.startswith('U') and key not in ('U1','U2')]
    description = '、'.join(devices) or '外接传感器与显示器'
    if k in ('F21','P41','K41'):
        description={'F21':'信号 · ADC 双档低通与差分','K41':'控制 · 在位联锁、照度闭环 PWM','P41':'电源 · 电流、功耗与累计能量'}[k]+' · '+description
    if k.startswith('L'):
        description += ' · OLED 显示'
    return dict(id=k, name=board['name'].removeprefix(k+' ').removesuffix(' 集成版'),
                chip=parts['U1'], layers=board['board']['layers'], description=description,
                count=len(parts), size_mm=[round(board['board'][a]*0.0254,2) for a in ('width','height')])


def catalog():
    return [_entry(k) for k in GROUPS]


def recommend(query, layers=0, chip=''):
    """按明确板号、用途词和芯片排序。层数、型号为硬约束，未命中时不填充无关结果。"""
    q = query.upper().strip()
    for word, val in [('温湿度','温度 湿度'),('电子秤','称重'),('台秤','称重'),('光照','照度'),
                      ('浇花','花盆'),('万用表','电压 电阻'),('液位','水位'),('双路温度','双点温差'),
                      ('RS232','MAX3232'),('显示屏','OLED'),('串行通信','串口')]:
        q = q.replace(word,val)
    terms = set(re.findall('[A-Z]+[A-Z0-9]*',q))
    pairs = set(re.findall(r'(?=([一-鿿]{2}))',q))
    ranked = []
    for item in catalog():
        if layers and int(layers)!=item['layers'] or chip and chip.upper()!=item['chip'].upper():
            continue
        title = item['name'].upper()
        text = title+' '+item['description'].upper()+' '+item['chip']
        score = 500*(item['id'] in terms)+50*(title in q)
        score += sum(10 if t in title else 3 for t in pairs|terms if t in text)
        if score or not q:
            ranked.append((score,item))
    return [item for _,item in sorted(ranked,key=lambda t:-t[0])]


def _validate_hex(path):
    lines = _read(path).splitlines()
    _check(lines and lines[-1]==':00000001FF','固件缺少结束标志')
    base, flash = 0, {}
    for line in lines:
        buf = bytes.fromhex(line[1:])
        _check(line.startswith(':') and len(buf)==buf[0]+5 and sum(buf)%256==0,'固件校验和失败')
        if buf[3]==4:
            base = int.from_bytes(buf[4:-1],'big')<<16
        elif buf[3]==0:
            offset = base+int.from_bytes(buf[1:3],'big')
            for i,v in enumerate(buf[4:-1],offset):
                _check(0x8000000<=i<0x8010000 and i not in flash,'固件闪存范围或地址异常')
                flash[i] = v
    vectors = bytes(flash[0x8000000+i] for i in range(8))
    _check(0x20000000<int.from_bytes(vectors[:4],'little')<=0x20005000 and
           int.from_bytes(vectors[4:],'little')-1 in flash,'启动向量异常')


def _firmware(d, dst, k, baud):
    advanced = GROUPS[k]=='advanced'
    src = (d if advanced else d.parent)/'firmware'
    dst.mkdir()
    name = 'terminal.hex' if advanced else k+'.hex'
    for f in src.iterdir():
        if f.is_file() and f.suffix in ('.c','.h','.ld','.ps1','.py','.md'):
            shutil.copy2(f,dst/f.name)
    if baud==9600:
        shutil.copy2(src/name,dst/name)
    else:
        _check(not advanced and baud in (4800,19200),'仅 L、S 系列可定制 4800 或 19200 波特率')
        exe = shutil.which('arm-none-eabi-gcc')
        gcc = Path(exe) if exe else next(Path('F:/EmbeddedToolchains/STM32/bundles/gnu-tools-for-stm32').glob('*/bin/arm-none-eabi-gcc.exe'),None)
        _check(gcc,'更改串口速率需在 PATH 中安装 ARM GNU 工具链，9600 可直接使用')
        f = dst/'main.c'
        text = _read(f)
        _check(text.count('REG(UART+8)=833;')==1,'串口配置与已验证版本不一致')
        f.write_text(text.replace('REG(UART+8)=833;',f'REG(UART+8)={round(8000000/baud)};'),encoding='utf8')
        flags = '-mcpu=cortex-m3 -mthumb -ffreestanding -nostdlib -Os -Wall -Wextra -Werror -fno-unwind-tables -ffunction-sections -Wl,--gc-sections'.split()
        flags.append(f'-DLAB={int(k[1:])}')
        if k.startswith('L'):
            flags.append('-DRTC_SEED="'+datetime.now().strftime('%y%m%d%H%M%S')+'"')
        with tempfile.TemporaryDirectory(dir=dst) as tmp:
            elf = Path(tmp)/'main.elf'
            for cmd in ([gcc,*flags,'-Tmemory.ld','main.c','-lgcc','-o',elf],
                        [gcc.with_name('arm-none-eabi-objcopy.exe'),'-O','ihex',elf,name]):
                result = subprocess.run(cmd,cwd=dst,timeout=60,capture_output=True,
                                        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                _check(not result.returncode,'固件编译失败 '+result.stderr.decode('utf8','replace')[-300:])
        for f in dst.glob('*.md'):
            f.write_text(f'本板 J3 主调试串口改为 {baud}、8N1。下方为基线文档，其他业务串口不变。\n\n'+_read(f),encoding='utf8')
        _check((dst/name).read_bytes().splitlines()!=(src/name).read_bytes().splitlines(),'波特率改动未反映到固件')
    _validate_hex(dst/name)
    return 'firmware/'+name


def _inspect(d, k):
    src = d/'out'
    files = [next(src.glob(x)) for x in ('*.eprj3','pcb/*.epcb2','sch/**/*.esch2')]
    digest = hashlib.sha256()
    for f in files:
        digest.update(f.read_bytes().replace(b'\r\n',b'\n'))
    _check('netcheck: OK' in _read(src/'netcheck.txt'),'原理图和 PCB 网表未通过')
    if GROUPS[k]=='advanced':
        _check(_json(src/'drc-client.json')['passed'] is True,'基板客户端复查失败')
        drc = _read(src/'drc-6mil.txt')
        if (d/'sha256.txt').exists():
            hashes = {line[66:]:line[:64] for line in _read(d/'sha256.txt').splitlines()}
            for f in files:
                data = f.read_bytes().replace(b'\r\n',b'\n')
                _check(hashes[f.relative_to(d).as_posix()] in
                       {hashlib.sha256(a).hexdigest() for a in [data,data.replace(b'\n',b'\r\n')]},
                       '工程散列与导出记录不一致')
    else:
        proof = _json(d/'review/client.json')
        _check(proof['source']==digest.hexdigest(),'基板版本与复查记录不一致')
        _check(proof['pcb']['passed'] is True and proof['schematic']==[],'基板规则检查未通过')
        drc = _read(src/'drc.txt')
    _check(re.search(r'\(0 error\(s\),',drc) and 'error ' not in drc,'独立检查器报告错误')
    return {'base_sha256':digest.hexdigest(), 'base_warnings':drc.count('warn '),
            'project':files[0].name}


def _check_fab(folder, design):
    import openpyxl
    refs = Counter(p['id'] for p in design['parts'])
    _check(len(refs)==len(design['parts']),'设计位号重复')
    for name,col in [('bom',3),('cpl',0)]:
        book = openpyxl.load_workbook(folder/(name+'.xlsx'),read_only=True)
        try:
            actual = Counter(v.strip() for row in list(book.active.values)[1:] if row[col]
                             for v in row[col].split(','))
            _check(actual==refs,name+' 位号与设计不一致')
        finally:
            book.close()
    with zipfile.ZipFile(folder/'gerber.zip') as z:
        _check(z.testzip() is None,'Gerber 包损坏')
        _check(sum('Gerber_InnerLayer' in f for f in z.namelist())+2==design['board']['layers'],
               '制造文件内层数不一致')


def _assemble(d, dst, info, options):
    k = info['id']
    advanced = GROUPS[k]=='advanced'
    src = d/'out'
    design = _json(d/'design.json')
    result = dict(info, **_inspect(d,k))
    changes, locks = options.get('changes',{}), options.get('locks',[])
    baud = int(options.get('baud') or 9600)
    if changes:
        if __package__:
            from .nativepatch import patch
        else:
            from nativepatch import patch
        result['patch'] = patch(src,dst,changes,locks)
        for p in design['parts']:
            if p['id'] in changes:
                p['value'] = changes[p['id']]
    else:
        dst.mkdir()
        for f in ('pcb','sch'):
            shutil.copytree(src/f,dst/f)
        shutil.copy2(src/result['project'],dst/result['project'])
        fab = dst/'manufacture'
        fab.mkdir()
        for asset in ('gerber.zip','bom.xlsx','cpl.xlsx'):
            f = next((src/'manufacture').glob('*_'+asset)) if advanced else d/'review'/asset
            shutil.copy2(f,fab/asset)
    _check_fab(dst/'manufacture',design)
    _write(dst/'design.json',design)
    rev = dst/('baseline' if changes else 'review')
    rev.mkdir()
    if advanced:
        for name in ('contract.json','build-check.txt'):
            if (d/name).is_file():
                shutil.copy2(d/name,dst/name)
        resolution = ROOT/'docs/fab/resolution.csv'
        if resolution.exists():
            with resolution.open(encoding='utf-8-sig',newline='') as src_csv, (rev/'resolution.csv').open('w',encoding='utf-8-sig',newline='') as dst_csv:
                csv.writer(dst_csv).writerows(row for i,row in enumerate(csv.reader(src_csv)) if not i or row[0]==k)
        for name in ['sch.png','pcb.png','drc-client.json','drc-6mil.txt','finish-note.json']:
            shutil.copy2(src/name,rev/name)
        for extra,label in [('', 'front'),('-tilt','tilt')]:
            shutil.copy2(ROOT/'docs/3d'/(k+extra+'.jpg'),rev/(label+'.jpg'))
    else:
        for name in ('front.jpg','tilt.jpg','schematic.png','pcb.jpg','client.json'):
            shutil.copy2(d/'review'/name,rev/name)
        shutil.copy2(src/'drc.txt',rev/'drc.txt')
        for file in (ROOT/'docs/fab').glob('stm40*.csv'):
            with file.open(encoding='utf-8-sig',newline='') as stream, (rev/file.name).open('w',encoding='utf-8-sig',newline='') as out:
                writer = csv.writer(out)
                for i,row in enumerate(csv.reader(stream)):
                    if not i or row[0]==k:
                        writer.writerow(row)
    shutil.copy2(src/'netcheck.txt',rev/'netcheck.txt')
    if not changes:
        shutil.copy2(rev/('sch.png' if advanced else 'schematic.png'),dst/'sch.png')
        shutil.copy2(rev/('pcb.png' if advanced else 'pcb.jpg'),dst/('pcb.png' if advanced else 'pcb.jpg'))
    if (d/'audit.json').exists():
        shutil.copy2(d/'audit.json',dst/'audit.json')
    result['firmware'] = _firmware(d,dst/'firmware',k,baud)
    with (dst/'connections.csv').open('w',encoding='utf-8-sig',newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['位号','器件','引脚','网络'])
        for p in design['parts']:
            for pin,net in p.get('pins',{}).items():
                writer.writerow([p['id'],p['value'],pin,net])
    ref = _read(d/'README.md').replace('](../firmware/','](firmware/').replace('](out/)','](./)')
    ref = ref.replace('](out/',']('+rev.name+'/').replace('](review/',']('+rev.name+'/')
    ref = ref.replace('](bom.csv)','](manufacture/bom.xlsx)').replace(f']({rev.name}/gerber.zip)','](manufacture/gerber.zip)')
    ref = ref.replace('打开 out 内','打开本目录内')
    ref = ref.replace('../../docs/fab/resolution.csv', rev.name+'/resolution.csv')
    if not advanced:
        ref = ref.replace('9600',str(baud))
    (dst/'wiring.md').write_text(('以下是基线说明，改值后请以本次 BOM 与工程为准。\n\n' if changes else '')+ref,encoding='utf8')
    result.update(baud=baud,query=str(options.get('query','')),changes=changes,locks=locks,
                  mode='原生增量改版' if changes else '受检电路配置', tested=False)
    _write(dst/'selection.json',result)
    note = ('原理图和 PCB 已同步改值，详见 patch.json。baseline 目录的截图和提示属于修改前版本，用于比对。改值后须复算负载、电流、时间常数与固件标定。'
            if changes else '沿用已导出的板型及规则记录，复查了网表记录、制造文件位号、层数与固件向量。没有重新执行客户端布线。')
    text = f"""# {k} · {info['name']}

原始需求　{result['query'] or '直接选择板号'}

选型　{info['chip']} · {info['layers']} 层 · {info['count']} 个器件 · {info['description']}

{note} 基线独立检查器有 {result['base_warnings']} 条提示，打样前逐项复核。以上选型不代表所有文字需求均已实现。

1. 设计复核。用嘉立创 EDA 专业版打开本目录内的 .eprj3。查阅 [接线与功能](wiring.md) 和 [引脚网络表](connections.csv)，对照原始需求复查量程、供电和接口电平。
2. 打样准备。用 Gerber 查看器检查 [制板压缩包](manufacture/gerber.zip) 的板框、内层、钻孔和槽孔。核对 [物料表](manufacture/bom.xlsx) 与 [贴片坐标](manufacture/cpl.xlsx) 的型号、方向、容差和在售状态。完成板厂工艺核验后手动下单。
3. 上电测试。断电测电源对地阻值，断开负载，按接线说明限流上电，确认 3.3 V 稳压正常。通过 SWD 烧录 [专用固件]({result['firmware']})，主串口 {baud}、8N1，其他业务串口按原设计。禁止适配器反送电。
4. 按板级说明施加已知输入并记录预期与实测差异。异常升温、过流或电压异常时断电。填写 [样板测试记录](test.csv)。尚未实板验证。
"""
    (dst/'README.md').write_text(text,encoding='utf8')
    with (dst/'test.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['项目','验收依据','实测值','记录人','日期','判定'])
        for title,desc in [('外观','核对极性、桥连与焊点'),('断电测量','供电无短路'),('限流上电','稳压输出符合 3.3 V 及器件容差'),
                           ('固件',k+' 写入校验与复位启动'),('串口',f'{baud}、8N1 正确收发'),
                           (info['name'],'按 wiring.md 逐项核对功能与误差')]:
            writer.writerow([title,desc,'','','','待测'])
    return result


def generate(board, dest, options):
    dest = Path(dest).resolve()
    _check(not dest.exists(),'目标目录已存在，请指定新版本目录')
    _check(board in GROUPS,'未知板号')
    info = _entry(board)
    _check(int(options.get('layers') or info['layers'])==info['layers'],'层数锁定冲突')
    _check((options.get('chip') or info['chip']).upper()==info['chip'].upper(),'主控锁定冲突')
    dest.parent.mkdir(exist_ok=True,parents=True)
    if GROUPS[board]=='competition':
        src=ROOT/'competition'/board
        proof=_json(src/'patch.json')
        _check(proof['pcb']['passed'] and not proof['schematic'],'原生检查未通过')
        _check(not options.get('changes') and int(options.get('baud',9600))==9600,'专项板参数已固定，请从原工程改版')
        _check_fab(src/'manufacture',_json(src/'design.json'))
        _validate_hex(src/'firmware'/(board+'.hex'))
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            stage=Path(tmp)/'project'
            for name,h in _json(src/'manifest.json').items():
                f=src/name
                _check(f.resolve().is_relative_to(src.resolve()),'清单路径异常')
                data=f.read_bytes()
                if f.suffix not in ['.zip','.xlsx','.png']:
                    data=data.replace(b'\r\n',b'\n')
                _check(hashlib.sha256(data).hexdigest()==h,name+' 已改变，需复查')
                (stage/name).parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(f,stage/name)
            stage.rename(dest)
        return dict(info,mode='竞赛训练板派生',tested=False,query=options.get('query',''))
    with tempfile.TemporaryDirectory(dir=dest.parent,ignore_cleanup_errors=True) as tmp:
        stage = Path(tmp)/'project'
        result = _assemble(ROOT/GROUPS[board]/board,stage,info,options)
        stage.rename(dest)
    return result
