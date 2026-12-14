"""九个受约束的需求方案。只允许经过验证的功能组合，可拒绝歧义和锁定冲突。"""
from design import *
import argparse,re,hashlib,shutil
RATES={'C8734':1.526,'C51118':.1724,'C37593':1.2294,'C30389':.2956,'C118112':3.3635,'C783615':.9327,'C12084':.5737,'C113205':.4557,'C138706':.9556,'C160353':.2531,'C160354':.272,'C471518':.4279}
WORDS={'TEMP':'温','ADC':'采样|采集|测量|ADC|功率|功耗|混合','DAC':'输出|激励|DAC|混合','IO':'数字|状态|IO|混合','INA':'功率|功耗|电流','CAN':'CAN','RS':'串口|串行|RS232'}
def select(s):
 for k,(title,_) in PROFILES.items():
  if s.upper()==k or s==title:return k
 s=s.upper().replace('二层','2层').replace('双层','2层').replace('四层','4层').replace('六层','6层')
 mods={k for k,v in WORDS.items() if re.search(v,s)}
 if re.search('八路|8路',s):mods.update(['ADC','ADC2','DAC','DAC2'])
 if 'INA' in mods:mods.update(['TEMP','ADC'])
 allowed=re.findall('[246]层',s)
 options=[k for k,(_,m) in PROFILES.items() if (not allowed or k[1]+'层' in allowed) and set(m)==mods]
 if len(options)!=1:raise ValueError('没有唯一的已验证组合，请指定板号或核对功能。')
 return options[0]
def contract(k,wish,src=None,lock=()):
 b=Board(k);parts={p['id']:p for p in b.d['parts']};placement=b.d['pcb']['place']
 info=dict(wish=wish,profile=k,modules=b.mods,board_mil=b.d['board'],power='USB-C 5 V，板内 3.3 V',interfaces={r:p['pins'] for r,p in parts.items() if r.startswith('J')},subtotal_usd=round(sum(RATES.get(x[2],0) for x in b.bom.values()),3),unpriced=[r for r,x in b.bom.items() if x[2] not in RATES])
 if src:
  a=read(src/'design.json');prev={p['id']:p for p in a['parts']};old=a['pcb']['place']
  kept=[];changed=[]
  for r,p in parts.items():
   if r in prev and prev[r]['value']==p['value'] and old[r]==placement[r]:kept.append(r)
   else:changed.append(r)
  if set(lock)-set(kept):raise ValueError('锁定器件不可移动或换型 '+str(sorted(set(lock)-set(kept))))
  info.update(source=a['name'],locked=list(lock),kept=kept,added_or_moved_or_replaced=changed,removed=sorted(set(prev)-set(parts)),rewired=[r for r in kept if parts[r]['pins']!=prev[r]['pins']])
 return info
def materialize(wish,dest,src=None,lock=()):
 k=select(wish);base=REPO/'advanced'/k
 if dest.exists():raise FileExistsError(dest)
 if lock and not src:raise ValueError('锁定器件需要原工程')
 info=contract(k,wish,src,lock)
 d=read(base/'design.json')
 if d!=Board(k).d:raise ValueError('生成输入已变更，请重新布线复验')
 if not read(base/'out/drc-client.json')['passed']:raise ValueError('缺少已通过的客户端检查')
 for row in (base/'sha256.txt').read_text('utf8').splitlines():
  h,f=row.split('  ',1)
  if hashlib.sha256((base/f).read_bytes()).hexdigest()!=h:raise ValueError(f)
 shutil.copytree(base,dest)
 write(dest/'change.json',info)
 return k
if __name__=='__main__':
 ap=argparse.ArgumentParser(description='在已验证的 MCU 工程中匹配需求')
 ap.add_argument('wish');ap.add_argument('dest',type=Path);ap.add_argument('--source',type=Path);ap.add_argument('--lock',nargs='*',default=[])
 a=ap.parse_args();print(materialize(a.wish,a.dest,a.source,a.lock))
