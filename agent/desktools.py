"""工作室里的本机检查和任务预览。"""
from pathlib import Path
import json,os,re,shutil,subprocess,tempfile
import nativepatch
from nativepatch import ensure

ROOT=Path(__file__).resolve().parents[1]

def run_drc(src):
    files=nativepatch.files(src)
    with tempfile.TemporaryDirectory(prefix='wb-drc-',ignore_cleanup_errors=True) as tmp:
        copy=Path(tmp)/'project'
        for p in files:
            dest=copy/p.relative_to(src)
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(p,dest)
        script=ROOT/'examples/01-blink555/drc_client.js'
        cli=Path(os.environ['EASYEDA_SKILL'])/'eda.js'
        p=subprocess.run(['node',str(cli),'run','--dir',str(copy),'--pcb','--file',str(script)],encoding='utf8',timeout=300,
                         capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        ensure(not p.returncode,'嘉立创规则检查调用未完成，请确认客户端和文件可用')
        result=json.loads(p.stdout)
        v=result.get('value') or {}
        ensure(result.get('ok') is True and isinstance(v.get('passed'),bool),'没有得到明确的原生 PCB 检查结果')
        return dict(passed=v['passed'],rule=v.get('cfgName'),count=v.get('count'),issues=v.get('sample') or [])

def extract(text):
    def value(pattern,default):
        m=re.search(pattern,text,re.I)
        return float(m[1]) if m else default
    if '沙漏' in text:
        counts=re.findall(r'(\d+)\s*(?:颗|盏|粒|个(?=\s*(?:红灯|灯珠|LED))|灯|LED|红灯)',text,re.I)
        ensure(all(int(n)==12 for n in counts) and not re.search(r'WS2812|MPU6050|ESP32|自动感应|姿态传感器|重力感应|RGB|彩灯|蓝灯|白灯|绿灯',text,re.I),'此版本为外接主控的 12 颗红灯四线扫描板，无法替代带传感器、主控或可编程灯珠的完整系统')
        ensure(value(r'(\d+)\s*层',4)==4 and not re.search('单层|一层|两层|二层|双层|三层|五层|六层|八层',text),'沙漏显示板使用四层布线')
        secs=value(r'([\d.]+)\s*(?:秒|s\b)',0)
        mins=value(r'([\d.]+)\s*(?:分钟|分|min\b)',0)
        return dict(mode='lamp',pitch=value(r'(?:灯距|间距)\s*([\d.]+)',11),ma=value(r'([\d.]+)\s*(?:mA|毫安)',3),
                    seconds=secs+60*mins if re.search(r'\d\s*(?:秒|s\b|分|min\b)',text,re.I) else 30)
    if any(word in text for word in ('低通','高通','分压','时间常数','延时')):
        width=value(r'(?:板宽|宽度|宽)\s*([\d.]+)\s*(?:mm|毫米)',32)
        sides=re.findall(r'([左右])(?:侧|边)?输入',text)
        ensure(len(set(sides))<=1,'请指定一种输入接口方向')
        height=value(r'(?:板高|高度)\s*([\d.]+)\s*(?:mm|毫米)',None)
        return dict(mode='signal',width=width,height=height,inputSide='right' if '右' in sides else 'left')
    return {}

def signal_text(text):
    # 只处理明确给出的结构与尺寸，其他限制留给用户确认。
    text=re.sub(r'(?:板宽|宽度|宽)\s*[\d.]+\s*(?:mm|毫米)','',text,flags=re.I)
    text=re.sub(r'(?:板高|高度)\s*[\d.]+\s*(?:mm|毫米)|[左右](?:侧|边)?输入','',text,flags=re.I)
    text=re.sub(r'^(?:请帮我|帮我|我想)?(?:自动)?(?:做|设计|画|生成)(?:一块|一个)?(?:双层|两层|2层)?(?:信号调理板|滤波板)?[，,：: ]*','',text)
    return text.replace('再加一路','；一路').replace('加一路','；一路').replace('加上','；').replace('、','；').replace('，再来','；')

def preview(v):
    d=v.get('design',{})
    if not d.get('board'):return None
    w=d['board'].get('width');h=d['board'].get('height')
    places=d.get('pcb',{}).get('place',{})
    routes=d.get('pcb',{}).get('tracks',[])
    return dict(width=w,height=h,layers=d['board']['layers'],pads=[[ref,*p[:2]] for ref,p in places.items() if isinstance(p,list)],
                tracks=[[a.get('layer'),a.get('points',[])] for a in routes if isinstance(a,dict)][:2400])


def choose_file(bom):
    """本机打开文件对话框，取消时不改动输入。"""
    import ctypes
    from ctypes import wintypes as w
    class OpenFileName(ctypes.Structure):
        _fields_=[('size',w.DWORD),('owner',w.HWND),('instance',w.HINSTANCE),('filters',w.LPCWSTR),
                 ('custom',w.LPWSTR),('maxCustom',w.DWORD),('index',w.DWORD),('file',w.LPWSTR),
                 ('maxFile',w.DWORD),('name',w.LPWSTR),('maxName',w.DWORD),('dir',w.LPCWSTR),
                 ('title',w.LPCWSTR),('flags',w.DWORD),('offset',w.WORD),('ext',w.WORD),
                 ('default',w.LPCWSTR),('data',w.LPARAM),('hook',ctypes.c_void_p),('template',w.LPCWSTR),
                 ('reserved',ctypes.c_void_p),('res',w.DWORD),('flagsEx',w.DWORD)]
    dialog=OpenFileName()
    buf=ctypes.create_unicode_buffer(32768)
    dialog.size=ctypes.sizeof(dialog)
    dialog.title='选择物料清单' if bom else '选择嘉立创工程'
    dialog.filters='物料清单\0*.xlsx;*.csv\0\0' if bom else '嘉立创专业版工程\0*.eprj3;*.epro2\0\0'
    dialog.file=ctypes.cast(buf,w.LPWSTR)
    dialog.maxFile=len(buf)
    dialog.index=1
    dialog.flags=0x80000|0x1000|0x800|8|4
    return buf.value if ctypes.windll.comdlg32.GetOpenFileNameW(ctypes.byref(dialog)) else ''
