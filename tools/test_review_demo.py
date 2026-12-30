"""只在内存或临时目录中构造故障，入库工程始终只读。"""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import review_demo as audit


class ReviewDemoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = audit.snapshot('A')
        cls.b = audit.snapshot('B')
        cls.raw = next((audit.ROOT / 'cases/B/out/pcb').glob('*.epcb2')).read_bytes()

    def test_native_sources_and_schematic(self):
        self.assertEqual(audit.compare(self.a, self.b), [])
        for project, total in [(self.a, 68), (self.b, 69)]:
            self.assertEqual(project['nets'], project['wires'])
            self.assertEqual(len(project['nets']), total)
            self.assertEqual(list(project['nets'].values()).count(''), 8)
        self.assertEqual(self.b['nets']['TP1.1'], 'OUT')

    def test_duplicate_or_missing_pad_record(self):
        lines = self.raw.splitlines(keepends=True)
        line = next(x for x in lines if x.startswith(b'{"type":"PAD_NET"'))
        with self.assertRaisesRegex(ValueError, '重复'):
            audit.board(self.raw.replace(line, line + line, 1))
        with self.assertRaisesRegex(ValueError, '缺少'):
            audit.board(self.raw.replace(line, b'', 1))

    def test_network_change_escapes_count_only(self):
        b = deepcopy(self.b)
        b['nets']['R8.1'] = 'GND'
        errors = audit.compare(self.a, b)
        self.assertTrue(any('R8.1' in e and '图板' in e for e in errors))
        self.assertTrue(any('R8.1' in e and '超出授权' in e for e in errors))
        b['wires']['R8.1'] = 'GND'
        self.assertTrue(any('R8.1' in e and '超出授权' in e for e in audit.compare(self.a, b)))

    def test_outline_part_and_test_point_locks(self):
        for ref, field, value in [('R6', 'value', '27k'), ('R6', 'position', [0, 0, 0, 1]),
                                  ('C5', 'value', '22uF'), ('U3', 'code', '错误料号'),
                                  ('J1', 'geometry', '被替换'), ('TP1', 'position', [0, 0, 0, 1])]:
            with self.subTest(ref=ref, field=field):
                b = deepcopy(self.b)
                b['parts'][ref][field] = value
                self.assertTrue(any(ref in e for e in audit.compare(self.a, b)))
        b = deepcopy(self.b)
        b['outline'][2] += 1
        self.assertIn('板框发生变化', audit.compare(self.a, b))

    def test_reports_contain_no_local_paths_and_sources_stay_unchanged(self):
        sources = [p for case in ('A', 'B') for p in (audit.ROOT / 'cases' / case / 'out').rglob('*')
                   if p.suffix in ('.esch2', '.epcb2', '.eprj3')]
        def hash_files():
            return [sha256(p.read_bytes()).digest() for p in sources]
        before = hash_files()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'scratch/review-demo'
            with patch.object(audit, 'OUT', out), patch.object(audit, 'ROOT', Path(tmp)), \
                    patch.object(audit, 'snapshot', side_effect=[self.a, self.b]):
                self.assertEqual(audit.main(), 0)
            for name in ('index.html', 'review.json'):
                text = (out / name).read_text(encoding='utf8')
                self.assertIn('VBAT → GND', text)
                self.assertNotIn(str(audit.ROOT), text)
                self.assertNotIn(tmp, text)
        report = audit.generate()
        self.assertEqual(self.b['nets']['R8.1'], 'VBAT')
        self.assertEqual(report['B']['nets']['R8.1'], 'VBAT')
        self.assertEqual(hash_files(), before)
        report['B']['parts']['R8']['value'] = '<script>'
        self.assertNotIn('<script>', audit.page(report))


if __name__ == '__main__':
    unittest.main()
