"""只监听本机，允许对固定的示例契约做内存试算，不修改工程文件。"""
import json
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
from pathlib import Path
import compose,power,contract

ROOT=compose.ROOT
def preview(k,hz,budget,tp):
    if k not in ('A','B','C','D','E'):
        raise ValueError('未知案例')
    src=ROOT/'cases'/k
    data=json.loads((src/'contract.json').read_text('utf8'))
    c=data['contract']
    c.update(frequency_hz=float(hz),budget_cny=float(budget),changes=[])
    if k!='C':
        c['blocks']=compose.PROVEN_CHAIN+(['test-point'] if tp else [])
    errors=contract.validate(c)
    if errors:raise ValueError('，'.join(errors))
    f=compose.check_feasible(c)
    output=dict(wish=data['wish'].split('（与案例')[0].strip(),contract=c,feasible=f,ok=False)
    if not f['ok']:return output
    r=compose.compose(c)
    d=r['design']
    pw=power.check(d,c)
    cap=next(p['value'] for p in d['parts'] if p['id']=='C5')
    output.update(ok=pw['ok'] and r['lock_report']['ok'],cap=cap,tolerance=power.FREQ_TOL,actual=round(4.8/float(cap[:-2]),3),
                  count=len(d['parts']),diff=r['diff'],lock=r['lock_report'],power=pw)
    return output

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url=urlsplit(self.path)
        routes={'/':(ROOT/'agent/workbench.html','text/html; charset=utf-8')}
        for k in 'ABCDE':
            for name,mime in [('pcb.png','image/png'),('sch.png','image/png'),('report.html','text/html; charset=utf-8')]:
                routes[f'/{k}/{name}']=(ROOT/'cases'/k/'out'/name,mime)
            for name in ('P1.png','pcb.png'):
                routes[f'/{k}/shots/{name}']=(ROOT/'cases'/k/'out/shots'/name,'image/png')
        if url.path=='/preview':
            query=parse_qs(url.query)
            try:
                result=preview(*(query[x][0] for x in ('k','hz','budget')),query.get('tp')==['1'])
            except (ValueError,KeyError):
                result={'error':'请输入有效的正数，选择已有的案例。'}
            data=json.dumps(result,ensure_ascii=False).encode()
            mime='application/json; charset=utf-8'
        elif url.path in routes and routes[url.path][0].is_file():
            file,mime=routes[url.path]
            data=file.read_bytes()
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(data)

if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',8765),Handler)
    print('浏览器打开 http://127.0.0.1:8765 ，按 Ctrl+C 结束。',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:server.server_close()
