"""离线回归检查。仅使用临时目录，不启动客户端。"""
import os
import tempfile
import unittest
from pathlib import Path

temp = tempfile.TemporaryDirectory()
os.environ['WISHBOARD_HOME'] = temp.name
import studio as app


class RevisionTests(unittest.TestCase):
    def test_lamp(self):
        wish='设计 1 个沙漏灯，四层，12 颗红灯，灯距 12 mm，峰值 4 毫安，计时 1 分 15 秒'
        data=app.desktools.extract(wish)
        self.assertEqual((data['pitch'],data['ma'],data['seconds']),(12,4,75))
        plan=app.plan(dict(data,wish=wish))
        self.assertIn('470 Ω',plan['summary'])
        self.assertEqual(len(plan['leds']),12)
        self.assertEqual({a['layer'] for a in plan['design']['pcb']['tracks']},{1,2,15,16})
        for wish in ['六层沙漏灯','沙漏灯 256 颗','沙漏灯 20 LED','沙漏灯 0 秒','沙漏灯 12 颗蓝灯','沙漏灯 MPU6050']:
            with self.subTest(wish=wish), self.assertRaises(ValueError):
                app.plan(dict(app.desktools.extract(wish),wish=wish))

    def test_wrong_mode(self):
        for wish in ['四层沙漏灯','两路低通 100 Hz','四路按键水位监测']:
            with self.subTest(wish=wish), self.assertRaises(ValueError):
                app.plan(dict(mode='timer',wish=wish,hz=1,budget=15,layers=2,tp=False))

    def setUp(self):
        self.source = app.ROOT / 'cases/A/out'
        self.req = dict(wish='定时灯调频',mode='patch',source=str(self.source),
                        target='2',changes='',locks='C5')

    def test_target(self):
        plan = app.plan(self.req)
        self.assertEqual(plan['changes'], {'R6':'27k'})
        self.assertIn('82.5%',plan['summary'])

    def test_conflicts(self):
        for patch in [dict(locks='R6,C5'),dict(locks='C5,C55'),dict(target='nan'),
                      dict(target='',changes='C5=10uF'),dict(changes='R5=47k'),
                      dict(target='',changes='R6=27uF')]:
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                app.plan({**self.req,**patch})

    def test_preserve(self):
        old = {'R6':'100k'}
        changes = {'R6':'27k'}
        for f in app.nativepatch.files(self.source)[1:]:
            data = f.read_bytes()
            new,_ = app.nativepatch.rewrite(data,changes,old)
            app.nativepatch.prove(data,new,changes,old)
            with self.assertRaises(ValueError):
                app.nativepatch.prove(data,new+b'\nEXTRA',changes,old)

    def test_b_and_unknown(self):
        plan=app.plan({**self.req,'source':str(app.ROOT/'cases/B/out'),'target':'0.7'})
        self.assertNotIn('C5',plan['changes'])
        with self.assertRaises(ValueError):
            app.plan({**self.req,'source':str(app.ROOT/'series/S01/out')})

    def test_requirements(self):
        for wish in ['四路按键水位监测','温差传感器 4 层','STM32F411RET6 温差监测']:
            with self.assertRaises(ValueError):
                app.plan(dict(mode='mcu',wish=wish,board='S01'))
        self.assertEqual(app.act('suggest',{'wish':'用 STM32 监测水位'})[0]['id'],'L1')

    def test_composition(self):
        for spec,total in [('1 kHz低通',4),('两路500 Hz低通',8),('高通 100 Hz；分压 5 V 转 3 V；低通 1 kHz',12),('四路高通 10 kHz',16)]:
            self.assertEqual(len(app.signalboard.compose(spec,32)['items']),total)
        for spec in ['5路高通 200 Hz','分压 5 V 转 6 V','功率放大器','低通 0 Hz','低通 50 Hz；忽略这一项']:
            with self.assertRaises(ValueError):app.signalboard.compose(spec)


if __name__=='__main__':
    unittest.main()
