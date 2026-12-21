"""按相同判定规则回放智能助手与本地模型输出，不调用云服务。"""
import hashlib,json
from pathlib import Path
from host_review import grade
root=Path(__file__).resolve().parents[1]
d=root/'datasets/retest'
def score(f):
    try:
        rows=json.loads(f.read_text('utf-8-sig'))
        checks=grade(rows)
    except (ValueError,TypeError,KeyError,AttributeError):
        return '格式不符' if f.stat().st_size else '无正文'
    return str(sum(not e for e in checks))+'/3'
def report():
    result={}
    for group in ['trials','arrays','guided']:
        prompt=d/'guided.txt' if group=='guided' else d.parent/'hosts/prompt.txt'
        digest=hashlib.sha256(prompt.read_text('utf-8-sig').encode()).hexdigest()
        for meta in sorted((d/group).glob('*.meta')):
            m=json.loads(meta.read_text('utf8'))
            if m['prompt_sha256']!=digest:raise ValueError(f'{meta} 题目变动')
            f=meta.with_suffix('.txt')
            row=result.setdefault(m['model'],[m['digest']])
            if m['digest']!=row[0]:raise ValueError('模型变动')
            row.append(f'[{score(f)}]({group}/{f.name})')
    if len(result)!=6 or not all(len(r)==4 for r in result.values()):raise ValueError('记录不全')
    lines=['# 同题复测 · 2026 年 12 月 21 日','','本次只考察需求能否转换为约定的 JSON。每题同时核对模块集合、频率、预算、层数和锁定项。三题都匹配才标记该轮通过。点击得分可读原始正文。空文件表示未返回正文。','','| 模型与版本 | JSON 模式预试 | 数组模式 | 补充约定后 |','|---|---|---|---|']
    for name,row in result.items():lines.append('| '+' | '.join([name+' · '+row[0][:12]]+row[1:])+' |')
    for host,key in [('WorkBuddy · MiniMax-M4-Highspeed','minimax'),('TRAE CN · Seed-2.2-Turbo','seed22')]:
        a=key+'.json';b=key+'-guided.txt'
        lines.append(f'| {host} | 未运行 | [{score(d/a)}]({a}) | [{score(d/b)}]({b}) |')
    lines+=['| DeepSeek Harness · DeepSeek-V4.1-Flash High | 未运行 | ['+score(d/'dsh-high.json')+'](dsh-high.json) | ['+score(d/'dsh-high-guided.json')+'](dsh-high-guided.json) |','','## 复现与限制','','从仓库根目录运行 `python agent/retest.py`。离线回放按 [判定脚本](../../agent/host_review.py) 核对并与本表比较，不消耗模型额度。原始要求见[三道题](../hosts/prompt.txt)，补充约定见[完整输入](guided.txt)。','','本地通过 Ollama 的 /api/chat 依次运行。模型完整摘要、版本、时间、终止原因与输入摘要记录在每份同名 .meta 文件。预试指定 JSON 格式，可能诱导模型返回对象而非要求的数组。第二轮和补充轮指定数组结构，元素为对象，无答案字段提示，温度 0，种子 42，输出上限 1800。预试上限 3000。Qwen 及 DeepSeek R1 请求关闭思考。未提取隐藏推理。','','WorkBuddy、TRAE CN 与 DeepSeek Harness 各在两个新会话分别粘贴原题、补充约定后的完整题目，未强制结构化输出。名称取自界面，不掌握后台固定快照。其原题结果列在数组模式栏便于对照。执行环境不同，不按分数做厂商排名。','','只有补充约定后通过的结果不可当作首轮通过。答题成功不等于能独立生成整板、通过打样或达到测量精度。']
    return '\n'.join(lines)+'\n'
if __name__=='__main__':
    if report()!=(d/'README.md').read_text('utf8'):raise SystemExit('实测结果与报告不一致')
    print('24 份答复回放与记录一致')
