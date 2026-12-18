"""从复核表生成 GitHub 索引和无需网络的工程目录。"""
from pathlib import Path
from html import escape
import csv
import re

root = Path(__file__).resolve().parents[1]


def render():
    with (root/'docs/fab/boards.csv').open(encoding='utf-8-sig') as fp:
        rows = list(csv.DictReader(fp))
    if len(rows) != 40 or len({r['板号'] for r in rows}) != 40:
        raise ValueError('板号重复或板数不符')
    cards = []
    lines = ['# 40 份工程索引', '', '[演示与复测](live.md) · [检查记录](fab/boards.csv) · [使用手册](WishBoard.docx)', '',
             '克隆仓库后打开根目录的 `index.html`，可搜索板号，按层数筛选，或直接打开工程。单独下载工程入口会丢失关联数据，请保留完整目录。板卡均未经实物验证。']
    priority = ['B22', 'B42', 'B62', 'B21', 'B41', 'B61', 'B23', 'B43', 'B63', 'AF']
    keys = priority + sorted([r['板号'] for r in rows if r['板号'] not in priority],key=lambda k:(len(k),k))
    for row in sorted(rows,key=lambda r: keys.index(r['板号'])):
        k = row['板号']
        adv = k in priority
        if k in ('B22','A'):
            lines.extend(['','## '+('STM32 采集与通信' if adv else '基础电路与布线变体'),'',
                          '| 板号 | 工程 | 层数 | 器件 | 资料 |','|---|---|---:|---:|---|'])
        name = re.sub('^(WB-)?'+k+' +','',row['工程'])
        layers,qty = row['层数'],row['器件数']
        folder = ('advanced' if adv else 'cases')+'/'+k
        out = folder+'/out'
        entry, = (root/out).glob('*.eprj3')
        paths = [('原理图',out+'/sch.png'),('PCB',out+'/pcb.png'),('三维',f'docs/3d/{k}.jpg'),('俯视',f'docs/3d/{k}-tilt.jpg'),('工程文件',entry.relative_to(root).as_posix())]
        if (root/folder/'firmware/main.c').is_file():
            paths.append(('固件',folder+'/firmware/main.c'))
        for _,path in paths:
            if not (root/path).is_file():
                raise FileNotFoundError(path)
        links = ''.join(f'<a href="{escape(path)}">{text}</a>' for text,path in paths)
        title = escape(name)
        cards.append(f'<article data-name="{k} {title}" data-layers="{layers}" data-mcu="{int(adv or k=="Q")}"><a class="pic" href="{out}/pcb.png"><img loading="lazy" src="{out}/pcb.png" alt="{k} 板图"></a><div class="info"><div><span class="id">{k}</span><small>{layers} 层　/　{qty} 个器件</small></div><h3>{title}</h3><div class="actions">{links}</div></div></article>')
        lines.append(f'| [{k}](../{folder}/) | {name} | {layers} | {qty} | [原理图](../{out}/sch.png) · [PCB](../{out}/pcb.png) · [三维](3d/{k}.jpg) · [第二视角](3d/{k}-tilt.jpg) · [制造文件](../{out}/manufacture/) |')
    template = Path(__file__).with_name('gallery.html').read_text('utf-8-sig')
    (root/'index.html').write_bytes(template.replace('{{cards}}','\n'.join(cards)).encode())
    (root/'docs/boards.md').write_bytes(('\n'.join(lines)+'\n').encode())


if __name__ == '__main__':
    render()
