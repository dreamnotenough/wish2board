"""仅在临时副本中复现错版、检测失败和恢复。测试值均为模拟输入。"""
import csv
import os
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import packcheck


class PackageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name).resolve()
        with patch.dict(os.environ, WISHBOARD_HOME=str(home)):
            import studio
        self.app = studio
        replace = patch.object(studio, 'HOME', home)
        replace.start()
        self.addCleanup(replace.stop)
        self.version = 'WB-20270101-120000-abcd'
        self.folder = home / self.version
        self.out = self.folder / 'out'
        self.zip = self.folder / 'prototype.zip'
        shutil.copytree(studio.ROOT / 'cases/A/out', self.out)
        self.bom = next(self.out.rglob('*bom.xlsx'))
        self.gerber = next(self.out.rglob('*gerber.zip'))
        studio.save(self.folder / 'request.json', {'wish': '测试样板'})
        studio.save(self.folder / 'result.json', {'status': 'ok'})
        self.baseline()

    def baseline(self):
        names = self.app.artifacts(self.out)
        self.app.save(self.folder / 'files.json',
                      {k: packcheck.sha(self.out / k) for k in names})
        self.state = dict(id=self.version, files=names, status='done',
                          sha=self.app.digest(self.out), metadata=packcheck.metadata(self.folder))
        self.app.save(self.folder / 'state.json', self.state)

    def run_op(self, op, **kw):
        return self.app.act(op, dict(id=self.version, sch=True, pcb=True,
            serial='模拟样板', records=[['电压', 'V', 3.15, 3.45, 3.68]], **kw))

    def blocked(self, error):
        with self.assertRaisesRegex(ValueError, error):
            self.run_op('test')
        self.assertFalse(list(self.folder.glob('test-*.csv')))

    def test_round_trip(self):
        result = self.run_op('pack')
        audit = self.run_op('auditpack')
        self.assertEqual(audit['bundle'], packcheck.sha(self.zip))
        self.assertEqual(len(audit['files']), 3)
        self.assertEqual(self.run_op('pack')['bundle'], result['bundle'])
        with Path(self.run_op('test')['path']).open(encoding='utf-8-sig') as stream:
            row = next(csv.DictReader(stream))
        self.assertEqual(row['判定'], '超限')
        self.assertEqual(row['版本'], self.version)
        self.assertEqual(row['工程SHA256'], self.state['sha'])
        self.assertEqual(row['打样包SHA256'], result['bundle'])

    def test_replaced_zip_preserved(self):
        self.run_op('pack')
        with zipfile.ZipFile(self.zip, 'w') as z:
            z.writestr('其他版本.txt', '另一批样板')
        wrong = self.zip.read_bytes()
        self.blocked('prototype.zip')
        backup = self.run_op('pack')['backup']
        self.assertEqual((self.folder / backup).read_bytes(), wrong)
        self.run_op('auditpack')

    def test_missing_package(self):
        self.run_op('pack')
        self.zip.unlink()
        self.blocked('prototype.zip')

    def test_changed_bom_and_manifest(self):
        self.run_op('pack')
        self.bom.write_bytes(b'not-this-board')
        self.blocked('bom.xlsx')
        path = self.folder / 'files.json'
        listing = self.app.read(path)
        listing[self.bom.relative_to(self.out).as_posix()] = packcheck.sha(self.bom)
        self.app.save(path, listing)
        self.blocked('files.json')

    def test_late_addition_and_lost_file(self):
        self.run_op('pack')
        stray = self.out / 'other.csv'
        stray.write_bytes(b'x')
        self.blocked('other.csv')
        stray.unlink()
        self.gerber.unlink()
        self.blocked('gerber.zip')

    def test_engineering_change(self):
        self.run_op('pack')
        next(self.out.rglob('*.esch2')).write_bytes(b'other')
        self.blocked('工程已变动')

    def test_incomplete_export(self):
        self.bom.unlink()
        self.baseline()
        with self.assertRaisesRegex(ValueError, 'BOM'):
            self.run_op('pack')

    def test_empty_gerber(self):
        with zipfile.ZipFile(self.gerber, 'w'):
            pass
        self.baseline()
        with self.assertRaisesRegex(ValueError, '为空'):
            self.run_op('pack')

    def test_legacy_cannot_silently_trust_files(self):
        self.state.pop('metadata')
        self.state['packed'] = True
        self.app.save(self.folder / 'state.json', self.state)
        self.blocked('尚无打样包指纹')
        with self.assertRaisesRegex(ValueError, '旧版'):
            self.run_op('pack')
        self.run_op('pack', confirmLegacy=True)
        self.assertTrue(self.run_op('auditpack')['migrated'])

    def test_bad_paths_and_changed_request(self):
        self.run_op('pack')
        self.app.save(self.folder / 'request.json', {})
        self.blocked('request.json')
        listing = self.app.read(self.folder / 'files.json')
        listing['../outside.csv'] = '0' * 64
        self.app.save(self.folder / 'files.json', listing)
        self.state.update(files=sorted(listing), metadata=packcheck.metadata(self.folder))
        self.app.save(self.folder / 'state.json', self.state)
        with self.assertRaisesRegex(ValueError, '无效路径'):
            self.run_op('pack')


if __name__ == '__main__':
    unittest.main()
