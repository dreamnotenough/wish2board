import os,sys,runpy,traceback
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
try:
    runpy.run_path(str(root/'studio.py'),run_name='__main__')
except Exception:
    home=Path(os.getenv('WISHBOARD_HOME') or Path.home()/'WishBoard')
    home.mkdir(parents=True,exist_ok=True)
    (home/'startup.log').write_text(traceback.format_exc(),encoding='utf8')
    raise
