"""在独立目录重建定时板。完成网表、铺铜和制造数据检查后才替换输出。"""
import json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]/'tools'
sys.path.insert(0,str(TOOLS))
from timer_prepare import prepare
from timer_audit import SK, audit, read, write, need


def generate(path, out, name, gates):
    steps = {}
    env = os.environ.copy()
    env.setdefault('LCEDA_PRO_CLI','D:/lceda-pro/lceda-pro.exe')
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        root = Path(tmp)/name.removeprefix('wishboard-')
        root.mkdir()
        shutil.copy2(path, root/'design.json')
        d = read(path)
        for k in ('tracks','vias'):
            d['pcb'].pop(k,None)
        # 原生构建器使用已有的两针原理图符号，随后同步装入本项目的 PH 封装。
        j=next(p for p in d['parts'] if p['id']=='J2')
        need(j['ic']=='B2B-PH-SM4-TB(LF)(SN)','请采用当前版本的电池接口')
        j.update(ic='XH2.54-2PIN-直针',value='XH2.54-2P')
        write(root/'input.json',d)

        def execute(step, filename, script, *args):
            start = time.monotonic()
            r = subprocess.run(['node',str(SK/script),*map(str,args)],env=env,
                               capture_output=True,encoding='utf8',timeout=900)
            steps[step] = dict(code=r.returncode,sec=round(time.monotonic()-start,2))
            log = r.stdout + r.stderr if step=='build' else r.stdout
            (root/filename).write_text(log,encoding='utf8')
            need(not r.returncode,step+' '+(r.stdout+r.stderr)[-1000:])
            return log

        log = execute('build','build.log','build.js','--design',root/'input.json','--dir',
                      root/'base','--force','--allow-drc','--allow-lint')
        need('sch drc (client): 0 fatal / 0 error' in log,log[-800:])
        steps['build']['gates'] = gates(log)
        prepare(root)
        dst = root/'out'
        js = 'const review=await (async()=>{\n'+(TOOLS/'native_planes.js').read_text('utf8')+'''
        })(); if(!review.passed||!review.saved||review.results.includes(false))return {review};
        const files=await (async()=>{
        '''+(TOOLS.parent/'agent/tools/export.js').read_text('utf8')+'\n})();return {...files,review};'
        (root/'make.js').write_text(js,encoding='utf8')
        execute('export','export.json','eda.js','run','--dir',dst,'--file',root/'make.js','--pcb','--save')
        need(read(root/'export.json').get('value',{}).get('review',{}).get('passed'), '客户端检查失败')
        for doc in ('pcb','sch'):
            execute('shot_'+doc,'screen-'+doc+'.json','eda.js','screenshot','--dir',dst,'--out',dst/'shots','--doc',doc)
        note,sizes = audit(root)
        steps['export']['files'] = sizes
        shutil.copy2(root/'build.log',dst/'build.log')
        # Windows 下客户端可能短暂持有刚导出的工程目录句柄。
        staged = Path(tmp)/"verified"
        shutil.copytree(dst,staged)
        backup = out.with_name('out-backup-'+str(time.time_ns()))
        if out.exists():
            out.rename(backup)
        try:
            staged.rename(out)
        except OSError:
            if backup.exists():
                backup.rename(out)
            raise
        return summarize(note,steps,out)


def summarize(note,steps,out):
    import re
    findings = [dict(level=level,code=code,msg=msg) for level,code,msg in re.findall(
        r'^(warn|error) (D[0-9]+): (.+)',(out/'drc.json').read_text('utf8'),re.M)]
    need(len(findings)==note['warnings']+note['errors'],'本地检查明细不完整')
    note['drc_local']['findings'] = findings
    steps['drc_local'] = note['drc_local']
    steps['drc_client'] = dict(passed=note['drc_client']['passed'],cfg=note['drc_client']['rule_set'])
    steps['pour'] = dict(planes=[dict(layer=k,net=v['net'],filled=True) for k,v in note['planes'].items()])
    return dict(status='ok',audit=note,steps=steps)
