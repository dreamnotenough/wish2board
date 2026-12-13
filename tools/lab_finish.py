"""串行执行实验板的原生铺铜、DRC、制造导出和复核，任何失败均保留现场。"""
from pathlib import Path
import sys,time,traceback
from extension_copper import prepare
from legacy_planes import export
from legacy_audit import audit
from timer_audit import need

def finish(root):
    if (root/'out/finish-note.json').exists():return
    if not (root/'out').exists():
        prepare(root)
    need('(0 error(s)' in (root/'drc-local.txt').read_text('utf8'),'本地检查失败')
    need('netcheck: OK' in (root/'netcheck-local.txt').read_text('utf8'),'网表检查失败')
    if not (root/'screen-sch.json').exists():export(root)
    audit(root)

if __name__=='__main__':
    for k in sys.argv[2:]:
        root=Path(sys.argv[1]).resolve()/k
        for n in range(240):
            if (root/'build.log').is_file():break
            time.sleep(3)
        print(k,'开始复查',flush=True)
        try:finish(root)
        except Exception:traceback.print_exc()
