"""按独立的原厂资料检查指定封装的符号、焊盘和静态总线地址。"""
from collections import defaultdict
import math
import re

RULES = {}


def register(part, package, names, source, page, directions='', bus=None):
    # 每项按物理脚号从 1 排列。竖线分隔同一端子的常见名称。
    terms = names.split()
    assert not directions or len(directions) == len(terms)
    RULES[part] = (package, terms, source, page, directions, bus)


def ti(slug):
    return 'https://www.ti.com/lit/ds/symlink/' + slug + '.pdf'


register('AO3400A', 'SOT-23-3', 'G S D',
         'https://www.aosmd.com/sites/default/files/res/datasheets/AO3400A.pdf', '第 1 页顶视图')
register('TXU0304PW', 'TSSOP-14', 'VCCA A1 A2 A3 A4Y NC GND OE NC B4 B3Y B2Y B1Y VCCB',
         ti('txu0304'), '第 4 页表 6-1，PW', '-IIIO--I-IOOO-')
register('TLC555CDR', 'SOIC-8', 'GND TRIG OUT RESET CONT|CTRL THRES|THRS DISCH VDD',
         ti('tlc555'), '第 3 页表 4-1', '-IOIIIO-')
register('NE555', 'SOP-8|SOIC-8', 'GND TRIG OUT RESET CONT|CTRL THRES|THRS DISCH VCC',
         ti('ne555'), '第 3 页表 4-1', '-IOIIIO-')
register('TMP75AIDR', 'SOIC-8', 'SDA SCL ALERT GND A2 A1 A0 V+|VS',
         ti('tmp75'), '第 3、11 页', '-IO-III-', (1, 2, 8, 4, 0x48, (5, 6, 7)))
register('INA219AIDR', 'SOIC-8', 'A1 A0 SDA SCL VS GND IN-|INM IN+|INP',
         ti('ina219'), '第 3 页 SOIC 列及第 14 页', 'II-I--II', (3, 4, 5, 6, 0x40, (1, 2)))
register('ADS1115IDGSR', 'MSOP-10|VSSOP-10', 'ADDR ALERT/RDY|RDY GND AIN0|A0 AIN1|A1 AIN2|A2 AIN3|A3 VDD SDA SCL',
         ti('ads1115'), '第 3、20 页', 'IO-IIII---', (9, 10, 8, 3, 0x48, (1,)))
register('TCA9534PWR', 'TSSOP-16', 'A0 A1 A2 P0 P1 P2 P3 GND P4 P5 P6 P7 INT SCL SDA VCC',
         ti('tca9534'), '第 4、19 页', 'III---------OI--', (15, 14, 16, 8, 0x20, (3, 2, 1)))
register('DAC7571IDBVR', 'SOT-23-6', 'VOUT GND VDD SDA SCL A0',
         ti('dac7571'), '第 2、16 页', 'O---II', (4, 5, 3, 2, 0x4C, (6,)))
register('DS3231SN#', 'SOIC-16', '32KHZ VCC INT#/SQW|INT/SQW RST#|RST NC NC NC NC NC NC NC NC GND VBAT SDA SCL',
         'https://www.analog.com/media/en/technical-documentation/data-sheets/ds3231.pdf',
         '第 1、9、17 页', bus=(15, 16, 2, 13, 0x68, ()))
register('SN65HVD230DR', 'SOIC-8', 'D GND VCC R VREF CANL CANH RS',
         ti('sn65hvd230'), '第 5 页', 'I--OO--I')
register('MAX3232IPWR', 'TSSOP-16',
         'C1+|C1P V+|VP C1-|C1N C2+|C2P C2-|C2N V-|VN DOUT2|TX2 RIN2|RX2 ROUT2|RO2 DIN2|DI2 DIN1|DI1 ROUT1|RO1 RIN1|RX1 DOUT1|TX1 GND VCC',
         ti('max3232'), '第 3 页表 5-1', '------OIOIIOIO--')
register('AP2112K-3.3TRG1', 'SOT-25-5|SOT-23-5|SOT25', 'VIN GND EN NC VOUT|OUT',
         'https://www.diodes.com/assets/Datasheets/AP2112.pdf', '第 2 页 SOT25 列', '--I-O')

MCU = ('VBAT PC13|PC13-TAMPER-RTC PC14|PC14-OSC32_IN PC15|PC15-OSC32_OUT PD0|PD0-OSC_IN PD1|PD1-OSC_OUT '
       'NRST VSSA VDDA PA0|PA0-WKUP PA1 PA2 PA3 PA4 PA5 PA6 PA7 PB0 PB1 PB2 PB10 PB11 VSS|VSS_1 VDD|VDD_1 '
       'PB12 PB13 PB14 PB15 PA8 PA9 PA10 PA11 PA12 PA13 VSS|VSS_2 VDD|VDD_2 PA14 PA15 PB3 PB4 PB5 PB6 PB7 '
       'BOOT0 PB8 PB9 VSS|VSS_3 VDD|VDD_3')
for family, parts in [('STM32F103C(8-B)Tx', ('STM32F103C8T6', 'STM32F103CBT6')),
                      ('STM32F103C(4-6)Tx', ('STM32F103C6T6A',)),
                      ('STM32F101C(8-B)Tx', ('STM32F101C8T6', 'STM32F101CBT6'))]:
    for model in parts:
        register(model, 'LQFP-48', MCU,
                 'https://github.com/STMicroelectronics/STM32_open_pin_data/blob/master/mcu/'+family+'.xml',
                 'ST LQFP48 的 Position 与 Name')


def normalize(name):
    return str(name or '').upper().strip().replace('−', '-').replace('–', '-').replace('N.C.', 'NC')


def address(model, bus, nets):
    """只解码可由同一器件的电源、地和总线网络直接确定的七位地址。"""
    sda, scl, vdd, gnd, base, straps = bus
    data, clock, high, low = [nets.get(str(i), '') for i in (sda, scl, vdd, gnd)]
    if not all((data, clock, high, low)) or len({data, clock, high, low}) != 4:
        return None
    choices = [low, high]
    if model in ('ADS1115IDGSR', 'INA219AIDR'):
        choices += [data, clock]
    offset = 0
    for i in straps:
        net = nets.get(str(i))
        if net not in choices:
            return None
        offset = offset * len(choices) + choices.index(net)
    return data, clock, base + offset


def inspect_pair(sch, pcb):
    errors, matched, pending, buses = [], [], [], defaultdict(list)
    total = unknown = 0
    for ref, part in sorted(sch.refs.items()):
        info = sch.info(ref)
        attrs = sch.devices.get(info['device'], {}).get('attributes', {})
        model = normalize(sch.attr(part, 'Manufacturer Part') or attrs.get('Manufacturer Part')
                          or info['title'].removeprefix('WB_') or info['value'])
        if model in ('TXU0304PWR', 'TXU0304PWR.A'):
            model = 'TXU0304PW'
        if model == 'TXU0304' and ref in pcb.refs and pcb.packages.get(pcb.info(ref)['footprint'], '').upper().split('_')[0] == 'TSSOP-14':
            model = 'TXU0304PW'
        if model not in RULES:
            if re.match(r'^(?:U|IC|Q)\d', ref) or model.startswith('TXU0304'):
                pending.append([ref, model or '型号未知', '未收录此型号或封装'])
            continue
        package, names, source, page, dirs, bus = RULES[model]
        if ref not in pcb.refs:
            errors.append(f'{ref} {model} 缺少 PCB 位号')
            continue
        footprint = pcb.info(ref)['footprint']
        title = pcb.packages.get(footprint, '').upper().split('_')[0]
        if title not in package.split('|'):
            pending.append([ref, model, f'封装 {title or "未知"}，规则适用 {package}'])
            if title and model != 'NE555':
                errors.append(f'{ref} {model} 封装 {title} 与 {package} 不匹配，请核实封装名和实物')
            continue
        before = len(errors)
        pinmap = defaultdict(list)
        for pin in sch.symbols.get(info['symbol'], {}).values():
            pinmap[str(pin.get('Pin Number'))].append(pin)
        coords = pcb.pad_positions.get(footprint, {})
        numbers = {str(i+1) for i in range(len(names))}
        for label, entries in [('符号', pinmap), ('封装', coords)]:
            for num in sorted(numbers | set(entries)):
                if num not in numbers or len(entries.get(num, [])) != 1:
                    errors.append(f'{ref} {model} {label}脚号 {num} 多余、重复或缺失')
        # 适用于以上外围单圈、逆时针编号的封装，旋转不改变绕行次序。
        if set(coords) == numbers and all(len(v) == 1 for v in coords.values()):
            points = [coords[str(i+1)][0] for i in range(len(names))]
            if all(isinstance(v, (float, int)) and math.isfinite(v) for p in points for v in p):
                x, y = [sum(axis)/len(points) for axis in zip(*points)]
                angles = [math.atan2(b-y, a-x) for a,b in points]
                steps = [(b-a) % math.tau for a,b in zip(angles, angles[1:]+angles[:1])]
                if any(not 0 < delta < math.pi for delta in steps) or not math.isclose(sum(steps), math.tau):
                    errors.append(f'{ref} {model} 焊盘编号顺序异常，请核对封装顶视图')
            else:
                errors.append(f'{ref} {model} 焊盘坐标无效')
        if not pcb.pads.get(pcb.refs[ref]):
            errors.append(f'{ref} {model} 缺少焊盘网络记录')
        untyped = 0
        for i, expected in enumerate(names, 1):
            for pin in pinmap.get(str(i), []):
                role = dirs[i-1] if dirs else '-'
                kind = normalize(pin.get('Pin Type'))
                direction = {'I':'输入', 'O':'输出', '-':''}[role]
                if normalize(pin.get('Pin Name')) not in expected.split('|'):
                    errors.append(f'{ref} {model} 第 {i} 脚应为 {expected.split("|")[0]} {direction}，图中为 {pin.get("Pin Name")}')
                if role != '-':
                    if kind in ('I','INPUT','O','OUTPUT'):
                        if role != kind[0]:
                            errors.append(f'{ref} {model} 第 {i} 脚应为{direction}，实际标注 {kind}')
                    elif kind in ('BIDIRECTIONAL', 'INOUT', 'I/O', 'BIDIR'):
                        errors.append(f'{ref} {model} 第 {i} 脚应为{direction}，实际标注为双向')
                    else:
                        untyped += 1
        nets = pcb.pads.get(pcb.refs[ref], {})
        if model == 'DS3231SN#' and any(not nets.get('13') or nets.get(str(i)) != nets['13'] for i in range(5,13)):
            errors.append(f'{ref} DS3231 的 5 至 12 脚标为 N.C.，手册第 9 页要求接地，请核对第 13 脚')
        description = ''
        if bus:
            data, clock = [nets.get(str(i)) for i in bus[:2]]
            if data and data == clock:
                errors.append(f'{ref} SDA 与 SCL 同网 {data}')
            # 只识别同一前缀下的明确反向标注，不能据此合并不同网络。
            line = re.fullmatch(r'(.*[_./-]|)SCL([0-9]*)', normalize(data))
            if line and normalize(clock) == line[1]+'SDA'+line[2]:
                errors.append(f'{ref} SDA 与 SCL 网络名反向，请核对脚号 {bus[0]}、{bus[1]}')
            decoded = address(model, bus, nets)
            description = '地址待核对'
            if decoded:
                data, clock, addr = decoded
                buses[decoded].append(ref)
                description = f'{data} / {clock} · 0x{addr:02X}'
        matched.append([ref, model, title, len(names), untyped, description, page, source,
                        '需复查' if len(errors)>before else '已比对'])
        unknown += untyped
        total += len(names)
    for (data, clock, addr), refs in buses.items():
        if len(refs)>1:
            errors.append(f'I²C 地址冲突，{data}/{clock} 上 {"、".join(refs)} 同为 0x{addr:02X}')
            for row in matched:
                if row[0] in refs:
                    row[-1]='需复查'
    return dict(matched=matched, pending=pending, errors=errors, total=total, unknown=unknown)
