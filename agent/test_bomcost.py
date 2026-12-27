"""从项目根目录运行 python -B agent/test_bomcost.py。所有报价均为计算测试输入。"""
import csv
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
STORE = Path(__file__).parent
sys.path.insert(0, str(ROOT/'agent'))
import bomcost


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


class TestCost(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=STORE)
        self.folder = Path(self.tmp.name)
        self.src = self.folder/'有价演示.csv'
        self.src.write_text('位号,型号,参数,采购料号,数量,单价（元）\n'
                            '"R1,R2",0603,10k,C0001,2,0.0123\n'
                            'J1,"端子,两芯",直插,C0002,1,1.30\n'
                            'C1,0603,10nF,,1,\n', encoding='utf-8-sig')
        self.dest = self.folder/'成本.csv'

    def tearDown(self):
        self.tmp.cleanup()

    def data(self):
        return dict(bomcost.load(self.src), boards=10, budget='13.24')

    def test_real(self):
        # 实际导出均缺少单价，不将物料号当作单价。
        inputs = [(ROOT/'docs/desktop/example/manufacture/bom.xlsx', 26)]
        inputs.extend((next((ROOT/'cases'/k/'out/manufacture').glob('*_bom.xlsx')),n)
                      for k,n in [('A',20),('B',21)])
        inputs.extend((ROOT/'competition'/k/'manufacture/bom.xlsx',n)
                      for k,n in [('F21',36),('K41',47),('P41',29)])
        before={f:sha(f) for f,_ in inputs}
        for i,(f,expected) in enumerate(inputs):
            data=bomcost.load(f)
            rows=data['rows']
            qty=sum(r['qty'] for r in rows)
            if expected is not None:
                self.assertEqual(qty,expected)
            self.assertTrue(rows)
            self.assertTrue(all(row['price']=='' for row in rows))
            result=bomcost.export(dict(data,boards=2,budget=''),self.folder/f'无报价_{i}.csv')
            self.assertEqual(result['missing'],len(rows))
            self.assertEqual(result['total'],0)
            self.assertFalse(result['over'])
            self.assertEqual(sha(f),before[f])
            print(f.relative_to(ROOT),len(rows),'行',qty,'件，缺价',result['missing'],'行，原表摘要未变')

    def test_partial_quote(self):
        original=sha(self.src)
        a=self.data()
        self.assertEqual(a['rows'][0]['ref'],'R1,R2')
        self.assertEqual(a['rows'][1]['part'],'端子,两芯')
        result=bomcost.export(a,self.dest)
        self.assertEqual(result,dict(total=13.246,over=True,path=str(self.dest),missing=1))
        b=bomcost.load(self.dest)
        self.assertEqual(a['rows'],b['rows'])
        self.assertEqual(original,sha(self.src))
        a['budget']=100
        self.assertFalse(bomcost.export(a,self.folder/'预算足够.csv')['over'])
        self.assertIn('待补单价',(self.folder/'预算足够.csv').read_text('utf-8-sig'))

    def test_all_quoted(self):
        a=self.data()
        a['rows'][2]['price']='0.0054'
        a['budget']=13.3
        result=bomcost.export(a,self.dest)
        self.assertEqual(result['total'],13.3)
        self.assertFalse(result['over'])
        self.assertEqual(result['missing'],0)
        a['rows'][2]['price']='0'
        result=bomcost.export(a,self.folder/'零元项.csv')
        self.assertEqual(result['missing'],0)
        self.assertEqual(result['total'],13.246)
        print('模拟报价整批 13.30 元，预算相等未判超限。明确的零元单价与缺价分开计算。')

    def test_chinese_csv(self):
        self.src.write_bytes('器件位号;规格;数量;单价\nR1;10k;1;￥1.23\n'.encode('gb18030'))
        self.assertEqual(bomcost.load(self.src)['rows'][0]['price'],'1.23')

    def test_xlsx_price(self):
        p=self.folder/'含价.xlsx'
        wb=openpyxl.Workbook()
        wb.active.append(['说明'])
        sh=wb.create_sheet('材料')
        sh.append(['测试标题'])
        sh.append(['Ref','Part','Qty','Unit Price'])
        sh.append(['D1','LED',1,0.15])
        sh.append(['R1','0603',1,'=10+4'])
        sh.append(['C1','0603',1,0.000001])
        wb.save(p)
        wb.close()
        a=bomcost.load(p)
        self.assertEqual([r['price'] for r in a['rows']],['0.15','','0.000001'])
        self.assertTrue(a['warnings'])

    def test_no_overwrite(self):
        old=sha(self.src)
        with self.assertRaises(FileExistsError):
            bomcost.export(self.data(),self.src)
        self.assertEqual(sha(self.src),old)
        with self.assertRaises(ValueError):
            bomcost.export(self.data(),self.folder/'test.xlsx')

    def test_formula(self):
        a=self.data()
        a['rows'][0].update(ref='=CMD()',code=' @C111',part='+10,X',value='\t-10')
        bomcost.export(a,self.dest)
        with self.dest.open(encoding='utf-8-sig',newline='') as f:
            rows=list(csv.reader(f))
        self.assertTrue(all(x.startswith("'") for x in rows[1][:4]))
        self.assertEqual(len(rows[1]),len(rows[0]))

    def test_amounts(self):
        for key,value in [('boards',0),('boards',1.5),('boards','100001'),('budget',-1),
                          ('price','NaN'),('price','-1'),('qty',''),('qty',1.5),('price','0.1234567'),
                          ('qty',1000001),('price','1000001'),('price','100,20'),('budget',float('inf'))]:
            a=self.data()
            (a if key in ('boards','budget') else a['rows'][1])[key]=value
            with self.subTest(key=key,value=value),self.assertRaises(ValueError):
                bomcost.export(a,self.dest)
        self.assertFalse(self.dest.exists())

    def test_invalid_input(self):
        for s in ['a,b\n1,2\n','位号,数量\nR1,0\n','位号,数量,单价\nR1,1,-1\n','位号,数量,单价,含税单价\nR1,1,1,2\n']:
            self.src.write_text(s,encoding='utf-8-sig')
            with self.assertRaises(ValueError):
                bomcost.load(self.src)
        self.src.write_bytes(b'a'*(bomcost.MAX_FILE+1))
        with self.assertRaises(ValueError):
            bomcost.load(self.src)
        p=self.folder/'超限.xlsx'
        with zipfile.ZipFile(p,'w',compression=zipfile.ZIP_DEFLATED) as z:
            for i in range(1025):
                z.writestr(str(i),b'test')
        with self.assertRaises(ValueError):
            bomcost.load(p)


if __name__=='__main__':
    unittest.main(verbosity=2)
