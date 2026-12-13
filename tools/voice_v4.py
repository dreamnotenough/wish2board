"""本地生成逐镜中文解说。"""
from pathlib import Path
import torch,soundfile as sf,sys,time
from qwen_tts import Qwen3TTSModel
root=Path(__file__).resolve().parents[1]/'docs/demo/v4'
model=Qwen3TTSModel.from_pretrained(sys.argv[1],device_map='cuda:0',dtype=torch.bfloat16,attn_implementation='sdpa')
out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
for i,txt in enumerate((root/'voice.txt').read_text('utf8').splitlines(),1):
 if len(sys.argv)>3 and str(i) not in sys.argv[3:]:continue
 p=out/f'{i:02d}.wav'
 if p.exists():continue
 torch.manual_seed(140+i)
 t=time.time()
 a,s=model.generate_custom_voice(text=txt,speaker='Serena',instruct='用自然的普通话和身边的朋友聊自己做的电路板。成年女性，声线温暖清晰，音区中低，语气放松，语速适中偏快。按意思自然连读，在关键词上有轻微重音。避免播音腔和夸张的句尾上扬。',language='Chinese',non_streaming_mode=True,temperature=0.8,top_p=0.91,max_new_tokens=235)
 sf.write(p,a[0],s)
 print(i,len(a[0])/s,time.time()-t,flush=True)
