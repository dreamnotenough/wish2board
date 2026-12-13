"""校验独立扩展板的网表、固件映像和制造数据。"""
from pathlib import Path
import base64,hashlib,json,io,zipfile

ROOT=Path(__file__).resolve().parents[1]
def check():
    folder=ROOT/'advanced/AF'
    out=folder/'out'
    audit=json.loads((folder/'audit.json').read_text('utf8'))
    data=json.loads((out/'export.json').read_text('utf8'))['value']
    assert data['review']['passed'] and not audit['issues']
    assert audit['assembly']['minimum_mm']>0 and len(audit['nc'])==27
    assert audit['sha256']==hashlib.sha256(next(out.rglob('*.epcb2')).read_bytes()).hexdigest()
    assert 'netcheck: OK' in (out/'netcheck.txt').read_text('utf8')
    for k in ('gerber','bom','cpl'):
        raw=base64.b64decode(data[k]['b64'])
        assert next((out/'manufacture').glob('*'+k+'.*')).read_bytes()==raw
        assert zipfile.ZipFile(io.BytesIO(raw)).testzip() is None
    pins={p['id']:p['pins'] for p in json.loads((folder/'design.json').read_text('utf8'))['parts']}
    assert pins['J4']==pins['J5']=={'1':'V33','2':'SCL','3':'SDA','4':'GND'}
    assert [pins['U1'][str(n)] for n in (42,43,30,31)]==['SCL','SDA','UART_TX','UART_RX']
    mem={};off=0;last=False
    for row in (folder/'firmware/terminal.hex').read_text().splitlines():
        b=bytes.fromhex(row[1:])
        assert not last and row.startswith(':') and sum(b)%256==0 and len(b)==b[0]+5
        cmd=b[3]
        if cmd==4:off=int.from_bytes(b[4:6],'big')<<16
        elif cmd==0:
            a=off+int.from_bytes(b[1:3],'big')
            for i,x in enumerate(b[4:-1]):
                assert 0x08000000<=a+i<0x08010000 and a+i not in mem
                mem[a+i]=x
        elif cmd==1:last=True
        else:assert cmd==5
    header=bytes(mem[0x08000000+i] for i in range(8))
    reset=int.from_bytes(header[4:],'little')
    assert last and reset%2 and reset-1 in mem and int.from_bytes(header[:4],'little')==0x20005000
    print('AF 网表、工艺记录、制造文件、固件校验和、闪存范围及复位向量通过')
if __name__=='__main__':check()
