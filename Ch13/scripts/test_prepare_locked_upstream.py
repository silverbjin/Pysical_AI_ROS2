import tempfile
import unittest
from pathlib import Path
from prepare_locked_upstream import locked_bytes, prepare, sha256


def row(path, data):
    return dict(path=path, bytes=len(data), sha256=sha256(data))


class LockedAssets(unittest.TestCase):
    def test_raw_binary_preserved(self):
        raw=b'\x00\xff\n'
        self.assertEqual(locked_bytes(raw,row('a.onnx',raw)),(raw,'raw_exact'))

    def test_exact_text_crlf(self):
        raw=b'one\ntwo\n'
        saved=b'one\r\ntwo\r\n'
        self.assertEqual(locked_bytes(raw,row('a.xml',saved)),(saved,'lf_to_locked_crlf'))

    def test_wrong_hash_and_binary_never_converted(self):
        for filename in ('a.xml','a.onnx'):
            with self.assertRaises(ValueError):
                locked_bytes(b'x\n',row(filename,b'z\r\n'))
        with self.assertRaises(ValueError):
            locked_bytes(b'x\n',row('a.onnx',b'x\r\n'))

    def test_malformed_utf8_not_converted(self):
        with self.assertRaises(ValueError):
            locked_bytes(b'\xff\n',row('a.obj',b'\xff\r\n'))

    def test_existing_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/'assets'
            rows=[row('a.txt',b'a\r\n')]
            prepare(target,rows,lambda _:b'a\n')
            original=(target/'a.txt').read_bytes()
            results=prepare(target,rows,lambda _:self.fail('network'),verify_only=True)
            self.assertEqual(results[0]['mode'],'existing_exact')
            with self.assertRaises(ValueError):
                prepare(target,[row('a.txt',b'other')],lambda _:self.fail('network'))
            self.assertEqual((target/'a.txt').read_bytes(),original)

    def test_path_validation_before_creation(self):
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/'assets'
            with self.assertRaises(ValueError):
                prepare(target,[row('../escape',b'a')],lambda _:b'a')
            self.assertFalse(target.exists())

    def test_partial_preserved_and_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/'assets'
            rows=[row('a.txt',b'a'),row('b.txt',b'b')]
            with self.assertRaises(ValueError):
                prepare(target,rows,lambda _:b'a')
            self.assertEqual((target/'a.txt').read_bytes(),b'a')
            self.assertFalse((target/'b.txt').exists())
            with self.assertRaises(FileNotFoundError):
                prepare(target,rows,lambda _:self.fail('network'))


if __name__=='__main__':
    unittest.main()
