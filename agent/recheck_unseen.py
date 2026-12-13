"""新输入与提示词示例分离，保存最终解析及字段评分。"""
import json,sys,time
from pathlib import Path
import parse,compose,power
WISH='我需要一块四层的小板，外形别超过 50 mm × 35 mm，预算 23 元。用 USB-C 给一节锂电池充电，靠电池带动 555 定时器和 LED，灯光每两秒呼吸一次。'
MODELS=['ministral-3:8b','qwen3.5:9b-q4_K_M','deepseek-r1:8b','glm4:9b','qwen3:8b','gemma3:4b']
def score(c):
    return dict(blocks=set(c['blocks'])==set(compose.PROVEN_CHAIN),size=c['max_size_mm']==[50,35],
                layers=c['layers']==4,budget=c['budget_cny']==23,frequency=c['frequency_hz']==0.5,
                led=any(x.get('kind')=='led' and x.get('behavior')=='breathing' for x in c['outputs']))
def run(dst):
    dst.mkdir(parents=True,exist_ok=True)
    assert all(WISH!=text for text,_ in parse.EXAMPLES)
    for name in MODELS:
        result=dict(wish=WISH,model='ollama:'+name)
        try:
            result.update(parse.parse(WISH,result['model']))
            c=result['contract']
            result['checks']=score(c)
            result['matches']=all(result['checks'].values())
            result['feasible']=compose.check_feasible(c)['ok']
            if result['feasible']:
                d=compose.compose(c)['design']
                result['power_ok']=power.check(d,c)['ok']
        except Exception as e:
            result.update(matches=False,error=str(e)[:550])
        (dst/(name.replace(':','-')+'.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        print(name,result.get('checks'),result.get('error'),flush=True)
if __name__=='__main__':
    run(Path(sys.argv[1]))
