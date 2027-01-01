"""反例仅修改内存副本，不落到工程文件。"""
from pathlib import Path
import unittest

import boardreview
import pinrules

ROOT = Path(__file__).resolve().parents[1]


def pair(folder):
    sheets, boards = boardreview.read_pair(ROOT / folder)
    return sheets[0], boards[0]


def get_pin(s, ref, n):
    pins = s.symbols[s.info(ref)['symbol']].values()
    return next(pin for pin in pins if str(pin['Pin Number']) == str(n))


class TestPinRules(unittest.TestCase):
    def test_same_net_wrong_symbol(self):
        s,b=pair('cases/A/out')
        result=pinrules.inspect_pair(s,b)
        self.assertFalse(result['errors'])
        self.assertTrue(result['unknown'])
        self.assertTrue(any(r[0]=='U2' for r in result['pending']))
        get_pin(s,'U3',3)['Pin Name']='RESET'
        self.assertIn('第 3 脚应为 OUT',str(pinrules.inspect_pair(s,b)['errors']))

    def test_screenshot(self):
        # 借用现有容器，替换为手工录入的 PW 14 脚合成数据。
        s,b=pair('cases/A/out')
        ref='U3'
        info=s.info(ref)
        s.devices[info['device']]['attributes']['Manufacturer Part']='TXU0304PWR'
        uid=b.info(ref)['footprint']
        b.packages[uid]='TSSOP-14'
        pins='VCCA A1 A2 A3 A4Y NC GND OE NC B4 B3Y B2Y B1Y VCCB'.split()
        symbol={str(n):{'Pin Name':v,'Pin Number':str(n)} for n,v in enumerate(pins,1)}
        s.symbols[info['symbol']]=symbol
        b.pad_positions[uid]={str(i+1):[(-2,3-i)] for i in range(7)}
        b.pad_positions[uid].update({str(14-i):[(2,3-i)] for i in range(7)})
        self.assertFalse(pinrules.inspect_pair(s,b)['errors'])
        s.devices[info['device']]['attributes']['Manufacturer Part']='TXU0304'
        symbol['4']['Pin Type']='Bidirectional'
        self.assertIn('实际标注为双向',str(pinrules.inspect_pair(s,b)['errors']))
        symbol['4'].update({'Pin Name':'A3Y','Pin Type':'Output'})
        symbol['11'].update({'Pin Name':'B3','Pin Type':'Input'})
        errors=str(pinrules.inspect_pair(s,b)['errors'])
        for msg in ['第 4 脚应为 A3 输入','第 11 脚应为 B3Y 输出','第 4 脚应为输入','第 11 脚应为输出']:
            self.assertIn(msg,errors)

    def test_address(self):
        s,b=pair('advanced/B62/out')
        result=pinrules.inspect_pair(s,b)
        self.assertFalse(result['errors'])
        self.assertEqual([r[5][-4:] for r in result['matched'] if r[5]],['0x40','0x48','0x4C','0x4D'])
        nets=b.pads[b.refs['U6']]
        nets['5']='GND'
        self.assertIn('地址冲突',str(pinrules.inspect_pair(s,b)['errors']))
        nets['5']='由跳帽决定'
        self.assertIn('地址待核对',str(pinrules.inspect_pair(s,b)['matched']))
        nets['1'],nets['2']='I2C_SCL','I2C_SDA'
        self.assertIn('反向',str(pinrules.inspect_pair(s,b)['errors']))

    def test_different_bus(self):
        s,b=pair('advanced/B62/out')
        b.pads[b.refs['U6']].update({'1':'SDA2','2':'SCL2','5':'GND'})
        self.assertFalse(pinrules.inspect_pair(s,b)['errors'])

    def test_geometry_and_numbers(self):
        s,b=pair('advanced/B62/out')
        pads=b.pad_positions[b.info('U1')['footprint']]
        pads['30'],pads['31']=pads['31'],pads['30']
        self.assertIn('焊盘编号顺序异常',str(pinrules.inspect_pair(s,b)['errors']))
        get_pin(s,'U1',30)['Pin Number']='31'
        self.assertIn('重复或缺失',str(pinrules.inspect_pair(s,b)['errors']))

    def test_uncertain(self):
        s,b=pair('cases/Q/out')
        self.assertTrue(any('焊盘记录相同' in e for e in boardreview.compare([s],[b])))
        b.pad_data[b.info('U1')['footprint']][0]['centerX']+=1
        self.assertTrue(any('U1 封装不一致' in e for e in boardreview.compare([s],[b])))
