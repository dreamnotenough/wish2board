"""Windows x64 打包。只复制白名单资源，不包含账号配置或外部模型。"""
import sys,os,subprocess,zipfile,hashlib
from pathlib import Path
app=Path(__file__).resolve().parents[1]
work=Path(sys.argv[1]).resolve()
work.mkdir(parents=True,exist_ok=True)
py=Path(sys.base_prefix)
sk=Path(os.environ['EASYEDA_SKILL']).resolve()
if sk.name=='scripts': sk=sk.parent
assert (sk/'LICENSE').read_text('utf8').startswith('MIT License')
bundle=work/'studio.zip'
with zipfile.ZipFile(bundle,'w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
    def tree(base,name):
        assert base.exists(),base
        for f in base.rglob('*'):
            if f.name in ('build.log','build-check.txt','_tkinter.pyd','_ctypes_test.pyd','turtle.py') or f.name.lower().startswith(('tk8','tcl8','_test')):
                continue
            if name=='Lib' and set(f.relative_to(base).parts)&{'tkinter','idlelib','turtledemo'}:continue
            if f.is_file() and '__pycache__' not in f.parts and f.suffix not in ('.pyc','.pdb','.cat') and 'site-packages' not in f.relative_to(base).parts and 'test' not in f.relative_to(base).parts:
                z.write(f,name+'/'+f.relative_to(base).as_posix())
    for f in list(py.glob('*.dll'))+[py/'python.exe',py/'LICENSE.txt']:z.write(f,f.name)
    tree(py/'Lib','Lib')
    tree(py/'DLLs','DLLs')
    for base in ['openpyxl','et_xmlfile']:
        for f in (py/'Lib/site-packages').glob(base+'*'):
            if f.is_dir():tree(f,'Lib/site-packages/'+f.name)
    for d in ['cases/A/out','competition/F21','competition/P41','competition/K41','series','integrated','advanced','agent/tools']:
        tree(app/d,'app/'+d)
    # 只携带实际生成、选型和复查用到的工具，排除实验脚本与个人构建记录。
    for module in ('attach_models check_inner_planes device_values epcb_add_copper legacy_audit legacy_planes multilayer_rules ph_upgrade resolve_pcb slot_review timer_audit timer_copper timer_layout timer_prepare').split():
        z.write(app/'tools'/(module+'.py'),'app/tools/'+module+'.py')
    for module in ('boardreview bomcost compose contract desktools hourglass library mcuengine nativepatch nativeparts packcheck pinrules retune power signalboard start_studio stockchange studio timer_pipeline verify workbench').split():
        z.write(app/'agent'/(module+'.py'),'app/agent/'+module+'.py')
    for f in ('tools/epcb_pads.js','tools/models.json','tools/native_planes.js','tools/signal_planes.js','tools/export.js','examples/01-blink555/drc_client.js','examples/01-blink555/design.json','docs/desktop/licenses/OpenSSL.txt'):
        z.write(app/f,'app/'+f)
    for pattern in ['agent/studio.html','agent/desk.css','agent/desk.js','cases/[ABCDE]/contract.json','cases/D/out/export.json','docs/fab/resolution.csv','docs/fab/stm40*.csv','docs/3d/AF*.jpg','docs/3d/B??*.jpg','LICENSE']:
        for f in app.glob(pattern):z.write(f,'app/'+f.relative_to(app).as_posix())
    for d in ['templates','scripts','recipe']:tree(sk/d,'app/easyeda-eprj3/'+d)
    z.write(app/'docs/desktop/THIRD_PARTY_NOTICES.md','THIRD_PARTY_NOTICES.md')
    for f in ['package.json','LICENSE']:z.write(sk/f,'app/easyeda-eprj3/'+f)
src=(app/'agent/launcher.cs').read_text('utf8')
key=hashlib.sha256(bundle.read_bytes()+src.encode()).hexdigest()[:16]
(work/'launcher.cs').write_text(src.replace('Build_TAG','Build_'+key),encoding='utf-8-sig')
subprocess.run([r'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe','/nologo','/target:winexe','/platform:x64','/out:WishBoard.exe','/resource:studio.zip,bundle','/r:System.IO.Compression.dll','/r:System.IO.Compression.FileSystem.dll','launcher.cs'],cwd=work,check=True)
print(key,bundle.stat().st_size)
