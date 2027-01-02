"""在临时目录验证模型比对逻辑，无需下载或运行模型。"""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from verify_local_models import EXPECTED, grade, verify_weights


class FingerprintTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        data = b'abc'
        digest = hashlib.sha256(data).hexdigest()
        self.blob = self.root / 'blobs' / ('sha256-' + digest)
        self.blob.parent.mkdir()
        self.blob.write_bytes(data)
        self.path = self.root / 'manifests/registry.ollama.ai/library/test/latest'
        self.path.parent.mkdir(parents=True)
        self.path.write_text(json.dumps(dict(config=dict(digest='sha256:' + digest,
                                                       size=len(data)), layers=[])), encoding='utf8')
        self.item = dict(model='test:latest', manifest=hashlib.sha256(self.path.read_bytes()).hexdigest(),
                         entries=[dict(sha256=digest, size=len(data))])

    def test_same_size_mutation(self):
        verify_weights(self.root, self.item)
        self.blob.write_bytes(b'abd')
        with self.assertRaisesRegex(ValueError, '文件指纹不符'):
            verify_weights(self.root, self.item)

    def test_changed_manifest(self):
        self.path.write_bytes(b'{}')
        with self.assertRaisesRegex(ValueError, '清单与记录版本不同'):
            verify_weights(self.root, self.item)

    def test_types(self):
        self.assertTrue(all(grade(EXPECTED).values()))
        result = grade(dict(EXPECTED, wrong_pins=[4.0, 11], ack_verified=0))
        self.assertFalse(result['wrong_pins'])
        self.assertFalse(result['ack_verified'])


if __name__ == '__main__':
    unittest.main()
