"""在原生单页工程内按已存在的同封装阻容替换采购器件。"""
from pathlib import Path
import hashlib
import json
import re
import shutil
import tempfile
from boardreview import Drawing, inspect, read_pair
from nativepatch import ensure, files, export_native

# 只允许替换元器件身份和采购字段，原位置、锁、走线、连接和自定义属性均按原记录保留。
FIELDS = {'Device','Symbol','Manufacturer','Manufacturer Part','Supplier','Supplier Part',
          'LCSC Part Name','Supplier Footprint','JLCPCB Part Class','Datasheet','Type',
          'Value','Tolerance','Power(Watts)','Voltage-Supply(Max)','Temperature Coefficient',
          'Operating Temperature','Description','Voltage Rated','Dielectric Material','Capacitance'}


def validate(sch,pcb,ref,donor):
    ensure(re.fullmatch('[RC][0-9]+',ref) and re.fullmatch(ref[0]+'[0-9]+', donor),
           '仅支持同类阻容之间借用料号，如 R6=@R4')
    for drawing in (sch,pcb):
        ensure(ref in drawing.refs and donor in drawing.refs,'位号未同时出现在两张图上')
        target = drawing.refs[ref]
        ensure(not drawing.components[target][1].get('locked'),ref+' 已锁定')
        first,second = drawing.info(ref),drawing.info(donor)
        ensure(first['footprint'] and first['footprint']==second['footprint'],ref+' 封装不同')
        ensure(first['value'] and second['value'] and first['code'] and second['code']
               and first['code']!=second['code'],'需要两种有完整料号与数值的器件')
        ensure(not drawing.issues,'工程记录异常或位号重复')
    for key in ('device','code','value','footprint'):
        for r in (ref,donor):
            ensure(sch.info(r)[key]==pcb.info(r)[key],f'{r} 图板器件信息不一致')
    signature=sch.pin_signature(ref)
    ensure(len(signature)==2 and signature==sch.pin_signature(donor),'符号引脚编号或位置不同')
    ensure(all(pcb.pads[pcb.refs[ref]].get(n) for n in ('1','2')),'目标阻容连接不完整')
    ensure(sch.attr(sch.refs[ref],'Name')==sch.attr(sch.refs[donor],'Name')=='={Value}',
           '仅支持名称随标称值更新的器件')
    ensure(not any(k.startswith(sch.refs[ref]+'-') for k in sch.attributes),'有独立引脚属性，请人工复核')


def prepare(source,changes,locks):
    sheets,boards=read_pair(source)
    ensure(len(sheets)==len(boards)==1 and sheets[0].count==boards[0].count==1,'换料需要单页单板工程')
    sch,pcb=sheets[0],boards[0]
    before,after={},{}
    for ref, expr in changes.items():
        ensure(expr.startswith('@'),'同一版请统一使用借用料号语法')
        donor=expr[1:]
        ensure(donor not in changes,'供料位号须保持原值')
        ensure(ref not in locks,ref+' 已锁定')
        validate(sch,pcb,ref,donor)
        before[ref]=sch.info(ref)
        after[ref]=sch.info(donor)
    return before,after


def replace(data,kind,changes):
    doc=Drawing(data,kind)
    lines=doc.lines.copy()
    def change(i,field,value):
        head,_,raw=lines[i].partition(b'||')
        body=raw.rstrip(b'|\r\n')
        obj=json.loads(body)
        if obj.get(field)==value:
            return
        ensure(not obj.get('locked'),'目标器件存在单独锁定的属性')
        obj[field]=value
        lines[i]=head+b'||'+json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode()+raw[len(body):]
    for ref,expr in changes.items():
        target,other = doc.refs[ref],doc.refs[expr[1:]]
        attrs,source = doc.attributes[target],doc.attributes[other]
        ensure(attrs.keys() & FIELDS == source.keys() & FIELDS, ref+' 采购字段结构不同')
        for k in FIELDS & attrs.keys():
            change(attrs[k][0],'value',source[k][1].get('value'))
        i,part=doc.components[target]
        donor=doc.components[other][1]
        if kind=='SCH_PAGE':
            change(i,'partId',donor['partId'])
        old=part.get('attrs',{})
        new=donor.get('attrs',{})
        if old.get('DeviceName') or new.get('DeviceName'):
            ensure(old.get('DeviceName') and new.get('DeviceName'),'设备标识格式不同')
            change(i,'attrs',{**old,'DeviceName':new['DeviceName']})
    return b''.join(lines)


def patch(source,dest,changes,locks):
    source,dest=Path(source).resolve(),Path(dest).resolve()
    ensure(not dest.exists() and not dest.is_relative_to(source),'换料请使用独立输出目录')
    paths=files(source)
    original=[f.read_bytes() for f in paths]
    before,after=prepare(source,changes,locks)
    initial=inspect(source)
    ensure(not initial['errors'],'原图存在待核项，换料停止。'+'、'.join(initial['errors'][:3]))
    updated=[original[0],replace(original[1],'PCB',changes),replace(original[2],'SCH_PAGE',changes)]
    dest.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent,ignore_cleanup_errors=True) as tmp:
        out=Path(tmp)/'native'
        for path,body in zip(paths,updated):
            dst=out/path.relative_to(source)
            dst.parent.mkdir(parents=True,exist_ok=True)
            dst.write_bytes(body)
        result=inspect(out)
        ensure(not result['errors'] and initial['pins']==result['pins'],'换料前后连接或引脚不一致')
        for r,part in after.items():
            ensure(result['parts'][r]==[part['value'],part['code']],r+' 换料后回读失败')
        old=Path(tmp)/'original'
        for path,body in zip(paths,original):
            dst=old/path.relative_to(source)
            dst.parent.mkdir(parents=True,exist_ok=True)
            dst.write_bytes(body)
        baseline=export_native(old,Path(tmp)/'before.js',{},capture=True)
        review=export_native(out,Path(tmp)/'export.js',{r:a['value'] for r,a in after.items()},
                             codes={r:a['code'] for r,a in after.items()},baseline=baseline)
        review['previous_warnings']=len(baseline)
        ensure([p.read_bytes() for p in paths]==original,'源文件在换料过程中变化')
        ensure([p.read_bytes() for p in files(out)]==updated,'导出后图纸意外变化')
        def hashes(blocks):
            return [hashlib.sha256(x).hexdigest() for x in blocks]
        review.update(old_parts=before,new_parts=after,locks=locks,donors=changes,
                      verified_pins=len(result['pins']),geometry_locked=True,networks_locked=True,
                      original_sha256=hashes(original),revised_sha256=hashes(updated),
                      before={k:v['value'] for k,v in before.items()},after={k:v['value'] for k,v in after.items()})
        (out/'patch.json').write_text(json.dumps(review,ensure_ascii=False,indent=2),'utf8')
        staged=Path(tmp)/'verified'
        shutil.copytree(out,staged)
        staged.rename(dest)
        return review
