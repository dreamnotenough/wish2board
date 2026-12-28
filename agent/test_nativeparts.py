"""同板换料离线测试。自建极简文档记录，不依赖外部工程或原生客户端。"""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from boardreview import Drawing
import nativeparts as n


def drawing(kind, literal=True, locked=False, ambiguous=False):
    lines = []

    def add(tag, key_id, **fields):
        head = dict(type=tag, id=key_id)
        lines.append((json.dumps(head)+'||'+json.dumps(fields,ensure_ascii=False)+'|\r\n').encode())

    values = ['330Ω', '1kΩ', '1kΩ']
    for i, value in enumerate(values):
        add('DOCHEAD', 'sym'+str(i), docType='SYMBOL', uuid='s'+str(i))
        for j in [1, 2]:
            add('PIN', 'p'+str(j), x=j*10, y=0, rotation=0)
            add('ATTR', 'n'+str(j), parentId='p'+str(j), key='Pin Number', value=str(j))
        add('DOCHEAD', 'dev'+str(i), docType='DEVICE', uuid='d'+str(i))
        props = {'Footprint':'fp', 'Value':value,'Symbol':'s'+str(i),
                 'Supplier Part':'C'+str(10+(i if ambiguous else min(i,1)))}
        add('META', 'm', attributes=props)
    add('DOCHEAD', 'sheet', docType=kind, uuid='page')
    for i, value in enumerate(values):
        ref, part = 'R'+str(i+1), 'k'+str(i)
        name = value if literal else '={Value}'
        add('COMPONENT', part, x=20*i,y=10,partId='dev'+str(i),locked=locked and not i,
            attrs={'Name':name,'Unique ID':ref})
        for key, v in [('Device','d'+str(i)), ('Designator',ref),('Name',name),('自定义备注','请保留'+ref)]:
            add('ATTR', part+key, parentId=part, key=key, value=v)
        if kind=='PCB':
            for pin in [1,2]:
                add('PAD_NET', json.dumps(['PAD_NET',part,str(pin)]), padNet='A' if pin==1 else 'GND')
    add('LINE','t1',x=20,y=30,netName='A')
    return b''.join(lines)


class NativePartsTest(unittest.TestCase):
    def setUp(self):
        work=tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root=Path(work.name)
        (self.root/'sch').mkdir()
        (self.root/'pcb').mkdir()
        (self.root/'index.eprj3').write_text('{}')
        self.make()

    def make(self,**kwargs):
        (self.root/'sch/p1.esch2').write_bytes(drawing('SCH_PAGE',**kwargs))
        (self.root/'pcb/b1.epcb2').write_bytes(drawing('PCB',**kwargs))

    def test_units(self):
        for val in ('1kΩ','1K','1000R','1000 Ω'):
            self.assertEqual(n.nominal('R1',val),1000)
        self.assertEqual(n.nominal('C1','1000nF'),n.nominal('C1','1µF'))
        for val in ['1mΩ','1nF','-4k','1e9','0R']:
            with self.assertRaises(ValueError):
                n.nominal('R1',val)

    def test_same_code_and_name(self):
        for literal in [True,False]:
            self.make(literal=literal)
            self.assertTrue(n.is_stock(self.root,'R1=1000R'))
            old,new=n.prepare(self.root,{'R1':'1000R'},['R2'])
            self.assertEqual((old['R1']['code'],new['R1']['code'],new['R1']['donor']),('C10','C11','R2'))
            for kind in ['SCH_PAGE','PCB']:
                src=drawing(kind,literal=literal)
                changed=n._rewrite(src,kind,new)
                doc=Drawing(changed,kind)
                self.assertEqual(doc.attr('k0','Name'),'1kΩ' if literal else '={Value}')
                self.assertEqual(doc.attr('k0','自定义备注'),'请保留R1')
                self.assertEqual(doc.info('R1')['code'],'C11')
                self.assertEqual(doc.components['k0'][1]['attrs']['Unique ID'],'R1')
                self.assertEqual(src.splitlines()[-1],changed.splitlines()[-1])

    def test_ambiguous_code(self):
        self.make(ambiguous=True)
        with self.assertRaisesRegex(ValueError,'多种'):
            n.prepare(self.root,{'R1':'1k'},[])
        _,selected=n.prepare(self.root,{'R1':'@R3'},[])
        self.assertEqual(selected['R1']['code'],'C12')

    def test_rejects(self):
        for data,locks in [({'R1':'330R'},[]),({'R1':'@R2'},['R1']),({'R1':'1k'},['R99']),
                           ({'R1':'10k'},[]),({'R1':'@C2'},[]),({'R1':'@R3','R3':'@R2'},[])]:
            with self.assertRaises(ValueError):
                n.prepare(self.root,data,locks)
        self.make(locked=True)
        with self.assertRaisesRegex(ValueError,'锁定'):
            n.prepare(self.root,{'R1':'@R2'},[])

    def test_pin_order_and_duplicates(self):
        pins = [['R1','1','1','A'], ['R1','2','2','GND']]
        def report(rows, value, code):
            return dict(pins=rows, errors=[], tracks=1, vias=0, parts={'R1':[value,code]})
        for revised, valid in [(pins[::-1], True), (pins[:1]*2, False), (pins+pins[:1], False),
                               ([pins[0], ['R1','2','2','3V3']], False)]:
            with patch('boardreview.inspect', side_effect=[report(pins,'330Ω','C10'),report(revised,'1kΩ','C11')]), \
                 patch('nativepatch.export_native', side_effect=RuntimeError('已进入原生检查')) as cli:
                with self.assertRaises(RuntimeError if valid else ValueError):
                    n.patch(self.root, self.root.with_name(self.root.name+'_out'), {'R1':'1k'}, [])
                self.assertEqual(cli.called, valid)
                self.assertFalse(self.root.with_name(self.root.name+'_out').exists())

    def test_unauthorized_edit(self):
        a=drawing('PCB')
        with self.assertRaisesRegex(ValueError,'非授权'):
            n._verify(a,a.replace(b'"netName": "A"',b'"netName": "B"'),{})


if __name__=='__main__':
    unittest.main()
