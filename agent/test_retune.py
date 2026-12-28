"""离线复核通道拓扑、锁定、原图变化与实际布线。"""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import retune


class RetuneTests(unittest.TestCase):
    def setUp(self):
        self.values = {'R73':'16k', 'C9':'10nF'}
        pins = [[ref,str(i),str(i),net] for ref,pair in [
            ('CN7',('SENSE','AGND')), ('R73',('SENSE','ADC_A')),
            ('C9',('ADC_A','AGND')), ('P18',('ADC_A','AGND'))]
            for i,net in enumerate(pair,1)]
        self.report = dict(pages=1,boards=1,errors=[],pins=pins)
        self.goal = dict(id='R73-C9',target=500)

    def test_reordered_pins_and_locks(self):
        self.report['pins'].reverse()
        changes, rows = retune.solve(self.report,self.values,[self.goal],['C9'])
        self.assertEqual(changes,{'R73':'33k'})
        retune.verify(rows,self.report,{**self.values,**changes})
        self.assertAlmostEqual(rows[0]['readback'],482.2877,places=3)
        self.assertEqual(rows[0]['out'],'ADC_A')
        for wrong in [self.values,{'R73':'15k','C9':'22nF'}]:
            with self.assertRaises(ValueError):
                retune.verify(rows,self.report,wrong)
        self.report['pins'][-1][-1]='NEW'
        with self.assertRaises(ValueError):
            retune.verify(rows,self.report,{**self.values,**changes})

    def test_reject_ambiguous(self):
        pins=self.report['pins']
        for change in [dict(errors=['待核']),dict(pages=2),dict(boards=0),
                       dict(pins=pins[:-1]),dict(pins=pins+[pins[1]]),
                       dict(pins=pins+[['TP3','1','1','ADC_A']]),
                       dict(pins=pins[:-1]+[['P18','2','2','PGND']]),
                       dict(pins=pins[:-1]+[['P18','1','1','AGND']])]:
            with self.subTest(change=change):
                self.assertEqual(retune.channels({**self.report,**change},self.values),[])

    def test_reject_invalid_goal(self):
        for req,locks,reason in [([self.goal]*2,[],'重复'),([self.goal],list(self.values),'无解'),
                                 ([dict(self.goal,target=1000)],[],'无需'),
                                 ([dict(self.goal,tolerance=6)],[],'偏差')]:
            with self.assertRaisesRegex(ValueError,reason):
                retune.solve(self.report,self.values,req,locks)

    def test_lock_precision_resistor(self):
        import nativepatch
        root=Path(__file__).resolve().parents[1]/'advanced/B62/out'
        with tempfile.TemporaryDirectory() as tmp, patch.object(nativepatch,'publish') as send:
            out=Path(tmp)/'copy'
            nativepatch.patch(root,out,{'R6':'2.2k'},['R10'])
            self.assertEqual(send.call_args.args[-1]['locks'],['R10'])
            for changes,locks in [({'R10':'2k'},[]),({'R6':'2.2k'},['R9999'])]:
                with self.assertRaises(ValueError):
                    nativepatch.patch(root,out,changes,locks)

    def test_source_changes(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,WISHBOARD_HOME=tmp):
            import studio
            root=Path(tmp)
            (root/'sch').mkdir()
            (root/'pcb').mkdir()
            f=root/'pcb'/'layout.epcb2'
            (root/'test.eprj3').touch()
            f.write_bytes(b'1')
            req=dict(mode='patch',wish='调参',source=tmp,inspected=studio.digest(root),
                     changes='',targets=[self.goal],locks='C9')
            f.write_bytes(b'2')
            with patch.object(studio.boardreview,'inspect',return_value=self.report):
                with self.assertRaisesRegex(ValueError,'重新检查'):
                    studio.plan(req)


class LayoutTests(unittest.TestCase):
    def test_mirror(self):
        import signalboard
        left,right=[signalboard.compose('分压滤波 5V转3V 100Hz；高通 500 Hz',25.4,35.052,s)['design']
                    for s in ('left','right')]
        self.assertEqual(left['parts'],right['parts'])
        self.assertEqual(left['board'],dict(width=1000,height=1380,layers=2))
        for ref,(x,y,a) in left['pcb']['place'].items():
            self.assertEqual(right['pcb']['place'][ref],[1000-x,y,180 if a==0 else a])
        tracks=left['pcb']['tracks']
        mirrored=right['pcb']['tracks']
        self.assertEqual(len(tracks),len(mirrored))
        for a,b in zip(tracks,mirrored):
            self.assertEqual(a['net'],b['net'])
            self.assertEqual([[round(1000-x,5),y] for x,y in a['points']],b['points'])

    def test_extract(self):
        import desktools,signalboard
        text='板宽 38 mm，板高 60 mm，右侧输入，RC 延时 1 ms；时间常数 10 ms'
        p=desktools.extract(text)
        self.assertEqual((p['width'],p['height'],p['inputSide']),(38,60,'right'))
        res=signalboard.compose(desktools.signal_text(text),p['width'],p['height'],p['inputSide'])
        self.assertEqual(res['design']['board']['height'],2362)
        self.assertEqual([c['tau_ms'] for c in res['calculations']],[1,10])
        for args in [(25.39,None,'left'),(32,35,'right'),(32,160.1,'left'),(32,None,'top')]:
            with self.assertRaises(ValueError):
                signalboard.compose('两路低通 1 kHz',*args)
        with self.assertRaises(ValueError):
            desktools.extract(text+'，左侧输入')


if __name__=='__main__':
    unittest.main()
