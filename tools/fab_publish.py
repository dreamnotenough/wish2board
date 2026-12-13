"""从独立的几何和连接检查结果生成可追溯记录。"""
from pathlib import Path
import sys,json,csv,hashlib
from review_v2 import ROOT,KEYS,read,save

def publish(src):
 results=[read(src/(k+'.json')) for k in KEYS]
 assert len(results)==30 and sum(len(x['alerts']) for x in results)==46
 assert not any(x['issues'] or x['short_slots'] for x in results)
 assert sum(len(x['mounts']) for x in results)==212 and sum(x['slots'] for x in results)==36
 dest=ROOT/'docs/fab';dest.mkdir(exist_ok=True)
 rows=[];table=[];mult=[]
 for d in results:
  k=d['case'];p=ROOT/'cases'/k/'out'
  assert d['sha256']==hashlib.sha256(next((p/'pcb').glob('*.epcb2')).read_bytes()).hexdigest()
  d['files']={str(f.relative_to(p)).replace(chr(92),'/'):hashlib.sha256(f.read_bytes()).hexdigest() for f in [next(p.rglob('*.esch2')),next((p/'manufacture').glob('*gerber.zip')),p/'export.json']}
  save(dest/(k+'.json'),json.dumps(d,ensure_ascii=False,indent=1)+'\n')
  for raw,res in d['alerts']:
   rows.append([len(rows)+1,k,raw,res,', '.join(d['nc']) if 'D007' in raw else '',d['sha256']])
  key={s[0]:s[1] for s in d['checks']}
  if d['layers']>2:
   mult+=[f'### {k} 板 · {d["layers"]} 层','',d['client_rule'],'','| 项目 | 复算值 mm | 比较下限 mm |','|---|---:|---:|']+[f'| {a} | {v} | {b} |' for a,v,b in d['checks']]+['']
  table.append(f"| [{k}]({k}.json) | {d['layers']} | {d['pins']} | {len(d['nc'])} | {key['线宽']:.3f} | {key['走线焊盘至板边']:.3f} | {d['short_slots']} | {len(d['alerts'])} |")
 with (dest/'warnings.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(['序号','工程','原始警告','独立复核','明确悬空的焊盘','PCB 文件 SHA256']);w.writerows(rows)
 with (dest/'connectors.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(['工程','位号','脚号','装配选型','X mm','Y mm','孔型','成品孔径或槽宽 mm','全长 mm','双面最小焊环下界 mm','槽长宽比'])
  for d in results:
   for m in d['mounts']:
    slot=m['type']=='HRO'
    w.writerow([d['case'],m['ref'],m['pin'],'TYPE-C-31-M-12' if slot else 'B2B-XH-A',m['x'],m['y'],'金属化槽' if slot else '金属化圆孔',m['diameter'],m['length'],m['ring'],round(m['length']/m['diameter'],3) if slot else '不适用'])
 save(dest/'README.md','''# 三十份工程的布线和工艺复核

[46 条警告逐项明细](warnings.csv) · [测量手册](../lab.md) · [标称计算](../calculations.md)

本轮逐份重读原理图和 PCB，重跑网表与 6 mil 间距检查。工程的原始报告保留 36 条 D010 和 10 条 D007，独立复核未发现未解释项。29 份工程重新生成了铜区和制造文件。Q 板沿用原先的客户端导出，同时重新核对工程及制造文件。未进行板厂投单、实物装配、安规或信号完整性验证。

## 固定槽与空脚

- D010 将长槽全长当成圆孔直径。按韩荣原图将 36 个槽调整为 0.60 × 1.40 mm 或 0.60 × 1.70 mm，长宽比最低为 2.33。用上下两层 Gerber 的实际椭圆光圈和坐标对照 G85 刀具路径，取最小焊环，扣除 0.0001 mm 数值余量。下界约 0.260 mm。通用检查的原始提示仍保留，未通过修改阈值或更改网络来消除提示。
- D007 涉及 87 个焊盘。逐一比对了设计中的 NC、PCB 空网络及核准引脚表，并核对原理图 NO_CONNECT 标记总数。没有把空脚接到地或添加虚假网络。USB-C 的 A8、B8 未使用旁带功能。仅供电版本的 A6、A7、B6、B7 不承载数据；K、N 分别连接对应数据对。TP4056 的 6、7 脚为开漏状态输出，没有引出指示灯。
- Q 板使用 STM32F103C8T6。U1 的 3、4 脚未接低速晶振，10–19、21–22、25–29、32–33、38–43、45–46 不引出应用功能。PA13 和 PA14 仍用于 SWD，未开 USB 数据功能。固件应设置未使用 GPIO，核实调试复用和低功耗行为。[芯片资料](https://www.st.com/en/microcontrollers-microprocessors/stm32f103c8.html)

## 工艺边界

按[嘉立创国内加工能力表](https://www.jlc.com/portal/vtechnology.html)与[国际能力表](https://jlcpcb.com/capabilities/pcb-capabilities)核对，按 FR-4、1 oz、通孔和普通锣边评估。最小线宽与间距双面 0.10 mm、多层 0.09 mm。板边走线与焊盘间距至少 0.20 mm。设计的本地间距检查为 6 mil，即 0.1524 mm。多层板另从客户端读取多层模板，回读工程中的间距矩阵、线宽和过孔规则。内层轮廓按正片区域和描边计算，弧线离散后扣除 0.002 mm 余量，比较异网过孔及插件铜面。未校验阻抗、介质厚度、外壳配合或板厂补偿后的成品尺寸。

**原来的 212 个短槽已全部处理。** 176 个 XH 近圆槽改为圆孔，36 个 USB-C 固定槽按原厂尺寸重画。逐孔数据见[钻孔复核表](connectors.csv)和[新旧对照](changes.csv)，型号与成品验收见[装配说明](assembly.md)。实际公差、插拔和焊接质量仍取决于板厂加工与所用实物。

## 各板结果

点击编号查看逐项数值、空脚清单、SHA256 与原始警告。长度单位为 mm。短槽一栏是低于建议比例的数量。

| 板号 | 层 | 焊盘 | 空脚 | 最窄线 | 走线焊盘至板边 | 短槽 | 原始警告 |
|---|---:|---:|---:|---:|---:|---:|---:|
'''+'\n'.join(table)+'\n\n'+'\n'.join(mult)+'''
## 重跑

在已配置专业版脚本库的仓库根目录执行。先安装 shapely 2。原始结果写入新目录，检查不通过时不执行发布脚本。

~~~powershell
python tools/fab_review.py build/fab
if ($LASTEXITCODE -eq 0) { python tools/fab_publish.py build/fab }
~~~
''')
if __name__=='__main__':publish(Path(sys.argv[1]))
