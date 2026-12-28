"""只对图板一致、接插件引出的独立无源通道求解。按网络和器件连接识别，不按板号猜测。"""
import math
import re
from collections import defaultdict
from itertools import product

from nativepatch import ensure, number

E24 = (10,11,12,13,15,16,18,20,22,24,27,30,33,36,39,43,47,51,56,62,68,75,82,91)
OPTIONS = {
    'R': [f'{v*dec:g}k' for dec in (.1,1) for v in E24],
    'C': [f'{v*dec:g}nF' for dec in (.01,.1,1,10) for v in (10,15,22,33,47,68)] + ['1000nF'],
}
KINDS = {'RC':'低通','CR':'高通','RR':'分压'}
GROUND = {'GND','AGND','DGND','PGND','0V'}


def channels(review, values):
    """逐脚恢复连接，要求输出仅连接两个无源件和一个连接器引脚。"""
    if review['errors'] or (review['pages'],review['boards']) != (1,1):
        return []
    endpoints = defaultdict(list)
    wires = defaultdict(list)
    seen = set()
    for ref, pin, _, net in review['pins']:
        key = (ref, str(pin))
        if not pin or not net or key in seen:
            return []
        seen.add(key)
        endpoints[net].append(ref)
        wires[ref].append(net)

    def port(ref):
        return bool(re.fullmatch(r'(?:J|P|CN)\d+',ref))

    def other(ref, net):
        pair = wires[ref]
        if len(pair)==2 and len(set(pair))==2 and net in pair:
            return next(x for x in pair if x!=net)
        return None

    found = []
    for net, refs in sorted(endpoints.items()):
        if net in GROUND or len(refs)!=3 or len(set(refs))!=3:
            continue
        passive = [r for r in refs if r in values and re.fullmatch('[RC][0-9]+',r)]
        if len(passive)!=2 or sum(map(port,refs))!=1:
            continue
        legs = [r for r in passive if other(r,net) in GROUND]
        if len(legs)!=1:
            continue
        shunt = legs[0]
        series = next(r for r in passive if r!=shunt)
        src = other(series,net)
        if not src or len(endpoints[src])!=2 or sum(map(port,endpoints[src]))!=1:
            continue
        ground = other(shunt,net)
        connectors = [r for r in refs+endpoints[src] if port(r)]
        if any(ground not in wires[r] for r in connectors):
            continue
        kind = KINDS.get(series[0]+shunt[0])
        if not kind:
            continue
        try:
            for r in passive:
                number(r,values[r])
        except ValueError:
            continue
        found.append(dict(id=series+'-'+shunt,kind=kind,src=src,out=net,ground=ground,
                          refs=[series,shunt],values=[values[series],values[shunt]]))
    return found


def solve_one(ch, request, locks):
    refs = ch['refs']
    values = ch['values']
    before = [number(r,v) for r,v in zip(refs,values)]
    divider = ch['kind']=='分压'
    try:
        target = float(request['target'])
        vin = float(request['vin']) if divider else None
        tolerance = float(request.get('tolerance',5))
    except (ValueError,KeyError,TypeError):
        raise ValueError('请填入目标频率，或分压输入和目标输出电压')
    ensure(0 < tolerance <= 5, '允许偏差范围为大于 0 至 5%')
    if divider:
        ensure(0 < target < vin <= 5,'分压采样要求 0 < 目标电压 < 输入 ≤ 5 V')
    else:
        ensure(2 <= target <= 100000,'截止频率范围为 2 Hz 至 100 kHz')
    def actual(a,b):
        return vin*b/(a+b) if divider else 1/(2*math.pi*a*b)
    def options(r,v,x):
        yield v,x
        if r not in locks:
            for value in OPTIONS[r[0]]:
                n = number(r,value)
                if not math.isclose(x,n,rel_tol=1e-10):
                    yield value,n
    groups = [options(r,v,x) for r,v,x in zip(refs,values,before)]
    best = None
    for parts in product(*groups):
        selected = [item[1] for item in parts]
        y = actual(*selected)
        error = abs(y/target-1)*100
        if error>tolerance+1e-10:
            continue
        changes = {r:p[0] for r,v,p in zip(refs,values,parts) if p[0]!=v}
        score = (len(changes), round(error,10), sum(abs(math.log(a/b)) for a,b in zip(selected,before)))
        if best is None or score<best[0]:
            best = score,changes,y,error,selected
    ensure(best is not None, ch['out']+' 在当前锁定和偏差约束下无解，请复核范围或锁定位号')
    _,changes,y,error,selected = best
    result = dict(ch, target=target, unit='V' if divider else 'Hz', vin=vin,
                  tolerance_pct=tolerance, before=actual(*before), after=y,
                  error_pct=error, changes=changes, locked=sorted(set(locks).intersection(refs)))
    if divider:
        result.update(current_mA=1000*vin/sum(selected),output_ohm=math.prod(selected)/sum(selected))
    return result


def solve(review, values, requests, locks):
    available = {c['id']:c for c in channels(review,values)}
    ensure(isinstance(requests,list) and 1<=len(requests)<=32,'每次需选择 1 至 32 个独立通道')
    rows, changes, seen = [],{},set()
    for req in requests:
        ensure(isinstance(req,dict) and isinstance(req.get('id'),str) and req['id'] in available,
               '所选通道已变化或不是独立无源通道，请重新检查工程')
        ch = available[req['id']]
        ensure(not seen.intersection(ch['refs']),'请勿重复填写同一通道')
        seen.update(ch['refs'])
        row = solve_one(ch,req,locks)
        rows.append(row)
        changes.update(row['changes'])
    ensure(changes,'已选通道都满足要求，无需改版')
    return changes, rows


def verify(rows, review, values):
    """重新从输出工程得到串并关系和元件值，复算每个目标。"""
    readback = {c['id']:c for c in channels(review,values)}
    for row in rows:
        ch = readback.get(row['id'])
        ensure(ch and all(ch[k]==row[k] for k in ('kind','src','out','ground','refs')),
               '改版后通道连接与原图不一致')
        a,b = (number(r,values[r]) for r in ch['refs'])
        y = row['vin']*b/(a+b) if row['kind']=='分压' else 1/(2*math.pi*a*b)
        for ref, original in zip(row['refs'],row['values']):
            expected = row['changes'].get(ref,original)
            ensure(math.isclose(number(ref,values[ref]),number(ref,expected),rel_tol=1e-10),
                   ref+' 改版后元件值与选型不一致')
        ensure(math.isclose(y,row['after'],rel_tol=1e-9),'改版后参数回读与目标不一致')
        row['readback'] = y
    return rows
