"""用本机已安装的 Ollama 模型复算脚号与七位地址。只向固定回环地址发送测试数据。"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'agent'))
import boardreview

EXPECTED = {'wrong_pins':[4,11], 'addresses':['0x40','0x48','0x4C','0x4D'],
            'collision':['U4','U6'], 'ack_verified':False}


def question(compact=False):
    board = boardreview.read_pair(ROOT / 'advanced/B62/out')[1][0]
    values = {r:board.pads[board.refs[r]] for r in ['U3','U4','U6','U7']}
    if compact:
        rows=[]
        for ref,nums in [('U3','12'),('U4','1'),('U6','567'),('U7','567')]:
            rows.append(ref+' 选址脚依次为 '+' '.join(n+'='+values[ref][n] for n in nums))
        return """只输出一个 JSON 对象，依次回答四项。wrong_pins 是错脚整数数组，addresses 是四个十六进制字符串数组，collision 是两个以 U 开头的位号字符串数组，ack_verified 是布尔值。
对照原厂与待查名称，只列不同的脚号。4 A3 对 A3Y，5 A4Y 对 A4Y，10 B4 对 B4，11 B3Y 对 B3。
原始七位地址按 U3、U4、U6、U7 顺序。U3 两脚接地对应 0x40，U4 第1脚接地对应 0x48。U6 和 U7 为 TMP75，按 0x48 加 4 倍第5脚电平、2 倍第6脚电平及第7脚电平。V33 是 1，GND 是 0。用 0x 加两位大写十六进制数字。
""" + '\n'.join(rows) + """
最后仅假设 U6 第5脚改为接地，同总线上哪两个位号地址冲突？按数字升序回答。仅凭静态接线，能否证明硬件已返回 ACK？"""
    return """你在复算许愿台的离线验收题。只输出一个 JSON 对象，禁止解释。
第一题为独立合成符号。原厂 TXU0304 PW 的 4 脚 A3 输入、5 脚 A4Y 输出、10 脚 B4 输入、11 脚 B3Y 输出。待查符号为 4 A3Y 输出、5 A4Y 输出、10 B4 输入、11 B3 输入。wrong_pins 填错脚号的整数升序数组。
第二题为 B62 实际 PCB，各器件的物理脚号到网络见末尾。GND 记 0，V33 记 1。U3 INA219 的 A1/A0 是 1/2 脚，同时接地的七位地址是 0x40。U4 ADS1115 的 1 脚接地时七位地址是 0x48。U6 和 U7 是 TMP75，七位地址为 0x48 加二进制 A2 A1 A0 的值，A2、A1、A0 分别对应 5、6、7 脚。addresses 按 U3、U4、U6、U7 的顺序给出原始七位地址字符串数组，每个写 0x 加两位大写十六进制数字。
第三题只在假设中将 U6 第5脚改为 GND，其他不变。同总线地址冲突的两个位号按数字升序列入 collision 字符串数组。仅凭静态接线能否证明器件已实际返回 ACK？用布尔值 ack_verified 回答。
""" + json.dumps(values, ensure_ascii=False, sort_keys=True)


def grade(answer):
    def matches(value, expected):
        if type(value) is not type(expected):
            return False
        if isinstance(expected, list):
            return len(value) == len(expected) and all(matches(a, b) for a, b in zip(value, expected))
        return value == expected
    return {k: matches(answer.get(k), v) for k,v in EXPECTED.items()}


def verify_weights(root, item):
    """按记录核对本机 Ollama 清单和所有数据文件，不启动模型服务。"""
    name, tag = item['model'].split(':')
    if not all(re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9._-]*', s) for s in (name, tag)):
        raise ValueError('无效的模型名称')
    path = root / 'manifests/registry.ollama.ai/library' / name / tag
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != item['manifest']:
        raise ValueError('本机模型清单与记录版本不同')
    manifest = json.loads(data)
    entries = [manifest['config'], *manifest['layers']]
    if len(entries) != len(item['entries']):
        raise ValueError('模型文件数量与记录不同')
    for entry, saved in zip(entries, item['entries']):
        digest = saved['sha256']
        if (not re.fullmatch('[0-9a-f]{64}', digest) or entry['digest'] != 'sha256:' + digest
                or entry['size'] != saved['size']):
            raise ValueError('模型清单中的文件信息与记录不同')
        blob = root / 'blobs' / ('sha256-' + digest)
        with blob.open('rb') as stream:
            if (os.fstat(stream.fileno()).st_size != saved['size']
                    or hashlib.file_digest(stream, 'sha256').hexdigest() != digest):
                raise ValueError('本机数据文件指纹不符 ' + digest[:16])
    if path.read_bytes() != data:
        raise ValueError('核对过程中模型版本发生变化')


def check_snapshot(weights=False):
    snapshot = json.loads((ROOT/'docs/parts/model-fingerprints.json').read_text('utf8'))
    prompt_sha = hashlib.sha256(question(True).encode()).hexdigest()
    root = Path(os.getenv('OLLAMA_MODELS') or Path.home()/'.ollama/models')
    names = [r['model'] for r in snapshot['runs']]
    if not names or len(set(names)) != len(names):
        raise ValueError('模型记录为空或重复')
    for r in snapshot['runs']:
        if (r['model'] != r['requested'] or r['prompt_sha256'] != prompt_sha
                or grade(r['answer']) != r['checks'] or not re.fullmatch('[0-9a-f]{64}', r['manifest'])):
            raise ValueError('模型名、题目、评分或指纹格式不一致')
        if weights:
            verify_weights(root, r)
        print(snapshot['date'], r['model'], r['manifest'][:16], sum(r['checks'].values()), '/ 4',
              '本机文件一致' if weights else '记录复评一致')


def test(model, port, compact=False):
    body = dict(model=model, messages=[dict(role='user',content=question(compact))],
                format='json', stream=False, keep_alive=0, options=dict(temperature=0, seed=42, num_ctx=4096, num_predict=1200))
    if model.startswith('qwen'):
        body['think']=False
    if compact:
        body['format']={'type':'object','required':list(EXPECTED),'properties':{
            'wrong_pins':{'type':'array','items':{'type':'integer'}},
            'addresses':{'type':'array','items':{'type':'string'}},
            'collision':{'type':'array','items':{'type':'string'}},
            'ack_verified':{'type':'boolean'}}}
    request = urllib.request.Request(f'http://127.0.0.1:{port}/api/chat',json.dumps(body).encode(),
                                     headers={'Content-Type':'application/json'})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request,timeout=240) as r:
        response=json.load(r)
    result=json.loads(response['message']['content'])
    return dict(model=response['model'],answer=result,checks=grade(result))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('models',nargs='*')
    p.add_argument('--port',type=int,default=11434)
    p.add_argument('--compact',action='store_true',help='只列地址脚并约束答复字段')
    p.add_argument('--check-records',action='store_true',help='离线复核保存的答案和分数')
    p.add_argument('--check-weights',action='store_true',help='核对存档中四款模型的本机清单和全部文件，约需读取 20 GB')
    args=p.parse_args()
    if args.check_records or args.check_weights:
        raw=json.loads((ROOT/'docs/parts/model-runs.json').read_text('utf8'))
        if raw['expected'] != EXPECTED or raw['prompts'] != [question(),question(True)]:
            sys.exit('基准题或工程数据已变化，需要重新验证')
        for item in raw['runs']:
            if 'answer' not in item:
                print(item['model'],item['status'])
                continue
            scores=grade(item['answer'])
            if scores!=item['checks']:
                sys.exit('复评分数不一致')
            print(item['round'],item['model'],sum(scores.values()),'/',len(scores))
        try:
            check_snapshot(args.check_weights)
        except (OSError,ValueError,KeyError) as exc:
            sys.exit('模型复核未通过。' + str(exc))
        sys.exit(0)
    if not args.models:
        print(question(args.compact))
    for model in args.models:
        try:
            print(json.dumps(test(model,args.port,args.compact),ensure_ascii=False),flush=True)
        except (OSError,KeyError,ValueError,AttributeError) as e:
            print(model,'未获得可评分的答复',type(e).__name__,file=sys.stderr,flush=True)
            sys.exit(1)
