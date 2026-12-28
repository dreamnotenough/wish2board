"""信号调理板离线复核。仅使用标准值求解、连线数据与电路公式。"""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import signalboard as sb


class SignalTests(unittest.TestCase):
    def test_legacy_values(self):
        parts,_=sb.select('低通 1 kHz')
        self.assertEqual(parts,[('R','16k'),('C','10nF')])
        self.assertEqual(sb.select('高通 1 kHz')[0],list(reversed(parts)))
        self.assertEqual(sb.select('分压 5 V 转 3 V')[0],[('R','10k'),('R','15k')])
        self.assertEqual(len(sb.compose('两路500 Hz低通；一路高通 1 kHz')['items']),12)

    def test_loaded_filter(self):
        p=sb.compose('分压滤波 5 V 转 3 V，截止频率 100 Hz，负载 100 kΩ，静态电流 ≤ 0.3 mA')
        c=p['calculations'][0]
        r1,r2,cap=[float(v.rstrip('knF')) for _,v,_ in p['items'][2:]]
        # 用输出节点电流平衡和交流小信号极点独立复算。
        i_in=(5-c['output_v'])/r1
        self.assertAlmostEqual(i_in,c['output_v']/r2+c['output_v']/100)
        self.assertAlmostEqual(i_in,c['dc_current_ma'])
        self.assertLessEqual(i_in,.3)
        self.assertAlmostEqual(c['cutoff_hz'],(1/r1+1/r2+1/100)*1e6/(math.tau*cap))
        self.assertLess(abs(c['output_v']/3-1),.01)
        self.assertLess(abs(c['cutoff_hz']/100-1),.01)
        self.assertEqual(c['refs'],['R1','R2','C1'])
        self.assertEqual(len(p['items']),5)
        self.assertEqual(p['design']['parts'][3]['pins'],p['design']['parts'][4]['pins'])

    def test_external_source_and_load(self):
        for kind in ('低通','高通'):
            p=sb.compose(kind+' 1 kHz 信号源阻抗 50 Ω 外部负载 100 kΩ')
            c=p['calculations'][0]
            r=c['resistance_ohm']
            if kind=='高通':
                req=50+1/(1/r+1/100000)
                gain=1-50/req
            else:
                req=1/(1/(50+r)+1/100000)
                gain=100000/(100000+50+r)
            self.assertAlmostEqual(c['cutoff_hz'],1e9/(math.tau*c['cap_nf']*req))
            self.assertAlmostEqual(c['passband_gain'],gain)
        p=sb.compose('分压 5V 转 3V 源阻抗 500 Ω 负载 1MΩ 静态电流不超过 100 µA')
        c=p['calculations'][0]
        self.assertLessEqual(c['dc_current_ma'],.1)
        self.assertAlmostEqual(c['output_v'],5-(500+c['upper_ohm'])*c['dc_current_ma']/1000)

    def test_time_constant(self):
        for text in ['RC 延时 1ms 固定电容 0.1µF','时间常数 1000微秒，固定电阻 10kΩ']:
            c=sb.compose(text)['calculations'][0]
            self.assertEqual((c['tau_ms'],c['cap_nf'],c['resistance_ohm']),(1,100,10000))
        c=sb.compose('RC 延时 1ms，固定电容 100 nF，负载 100 kΩ，源阻抗 100 Ω')['calculations'][0]
        self.assertAlmostEqual(c['tau_ms'],1e-4/(1/(c['resistance_ohm']+100)+1/100000))

    def test_fixed_parts(self):
        p=sb.compose('分压滤波 5 V 转 3 V 265 Hz 固定上臂 10 kΩ，固定下臂 15 kΩ，固定电容 100 nF，允许偏差 1%')
        self.assertEqual([v for _,v,_ in p['items'][2:]],['10k','15k','100nF'])

    def test_reject_unsupported(self):
        invalid=[
            '低通 1 kHz 固定电容 100 nF 固定电阻 10 kΩ',
            'RC 延时 0 ms','分压 5V 转 3V 负载 0 Ω','分压滤波 5V 转 3V',
            '分压 5V 转 3V 负载 100 kΩ 静态电流 ≤ 1 µA',
            '低通 1 kHz 固定电容 1 nF 固定电容 2 nF','低通 1 kHz，负载 100 kΩ，负载 1 MΩ',
            '分压 5V 转 3V 负载 100 kΩ 固定电容 100 nF','分压滤波 12V 转 3V 10Hz',
            '高通 500 Hz 静态电流 ≤ 200 µA','低通 500 Hz 固定电容 100 mF',
            '两路 RC 延时 1 ms；三路分压 5 V 转 3 V','分压 5V转3V 给电机供电',
            '分压 5 V 转 3 V 负载 100kΩ 负载 100kΩ','分压 5 V 转 3 V，静态电流 ≥ 1 mA',
            '高通 1 kHz 固定电阻 16 kΩ 固定电容 10 nF 允许偏差 0.01%',
        ]
        for text in invalid:
            with self.subTest(text=text),self.assertRaises(ValueError):
                sb.compose(text)

    def test_width_and_tracks(self):
        for width in (25.4,32.6,80):
            d=sb.compose('分压滤波 5V转3V 100Hz；高通 200 Hz；RC 延时 1ms；分压滤波 3.3V转1.8V 500 Hz',width)['design']
            self.assertEqual(len(d['parts']),18)
            for view in ('sch','pcb'):
                self.assertEqual(set(d[view]['place']),{p['id'] for p in d['parts']})
            nets={net for p in d['parts'] for net in p['pins'].values()}
            self.assertEqual(set(t['net'] for t in d['pcb']['tracks']),nets)
            self.assertEqual(set(w['net'] for w in d['sch']['wires']),nets)
            for t in d['pcb']['tracks']:
                for x,y in t['points']:
                    self.assertTrue(0<x<d['board']['width'] and 0<y<d['board']['height'])
                for (x,y),(u,v) in zip(t['points'],t['points'][1:]):
                    self.assertNotEqual((x,y),(u,v))
                    self.assertTrue(x==u or y==v or abs(u-x)==abs(v-y))


if __name__=='__main__':
    unittest.main()
