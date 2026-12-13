"""把逐板验证数据、用法和限制合并为一份测量手册。"""
from review_v2 import KEYS,ROOT,read,save
def main():
 out=['# 三十份工程的选择与测量','按编号打开目录，在嘉立创 EDA 专业版中打开其中的 eprj3 文件。保持 pcb 和 sch 子目录相对位置不变。所有电压与频率都是计算或预期值，未进行实物测试。','','| 编号 | 工程与检查文件 | 层数 | 6 mil 错误 / 警告 |','|---|---|---:|---:|']
 sections=[]
 for k in KEYS:
  d=read(ROOT/'cases'/k/'out/finish-note.json')
  r=d.get('drc_6mil',d['drc_local'])
  out.append(f"| {k} | [{d['board_name']}](../cases/{k}/out/) | {d['layers']} | {r['errors']} / {r['warnings']} |")
  sections.extend([f"## {k}　{d['board_name']}",f"[原理图](../cases/{k}/out/sch.png) · [布线图](../cases/{k}/out/pcb.png) · [检查记录](../cases/{k}/out/finish-note.json)",*d['notes']])
 out+=['','## 复现方法','主案例及拒单测试按[首页](../README.md)复现。F 至 J、O、S 至 Z、AA 至 AE 为参数化设计。在已经配置专业版工具链的仓库根目录运行以下示例。输出到新的空目录，保留原工程。','','~~~powershell','python tools/lab_cards.py build/v3 F G H I J','python tools/lab_matrix.py build/v3 O S T U V W X Y Z','python tools/lab_logic.py build/v3 AA AB AC AD AE','python tools/lab_finish.py build/v3 F G H I J O S T U V W X Y Z AA AB AC AD AE','~~~','','每个目录应有原理图、PCB、网表、检查摘要和三种制造文件。先检查输出中的报错及 finish-note.json，再打开工程。仅能使用本机已有的专业版客户端与脚本，不要把未核实的命令发给工程里的第三方服务。']
 save(ROOT/'docs/lab.md','\n'.join(out)+'\n\n'+'\n\n'.join(sections)+'\n')
if __name__=='__main__':main()
