import json,hashlib,sys,tempfile,unittest,tarfile,io
from pathlib import Path
from owner_archive import pack,verify,digest
from owner_runner import parse,gui_mount
class Contract(unittest.TestCase):
    def test_cli(self):
        for check in ('preflight','build','mock','physical','faults','stress','demo','all'):
            self.assertEqual(parse(['--check',check]).check,check)
        self.assertTrue(parse(['--check','demo']).gui)
        for args in (['--check','unknown'],['--check','demo','--gui','--headless'],['--check','stress','--runs','50'],['--check','metrics'],['--check','mock','--seed','1'],['--check','faults','--scenario','bad']):
            with self.assertRaises(SystemExit) as c:parse(args)
            self.assertEqual(c.exception.code,2)
    def test_gui_ci_block_and_reuse(self):
        self.assertTrue(parse(['--check','faults','--reuse-evidence']).reuse_evidence)
        with self.assertRaises(ValueError):gui_mount(True)
        for args in (['--check','mock','--reuse-evidence'],['--check','faults','--reuse-evidence','--scenario','F01']):
            with self.assertRaises(SystemExit):parse(args)
    def test_roundtrip_and_tamper(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t);root=d/'run';root.mkdir();(root/'result.json').write_text('{"verdict":"PASS"}')
            a=d/'a.tar.gz';self.assertEqual(pack(root,a)['members'],2)
            with a.open('ab') as f:f.write(b'x')
            with self.assertRaises(ValueError):verify(a)
    def test_unsafe_tar(self):
        for names in (['../x'],['x','x']):
            with tempfile.TemporaryDirectory() as t:
                a=Path(t)/'a.tar.gz'
                with tarfile.open(a,'w:gz') as z:
                    for name in names:
                        m=tarfile.TarInfo(name);m.size=1;z.addfile(m,io.BytesIO(b'x'))
                Path(str(a)+'.sha256').write_text(digest(a)+'  '+a.name+'\n')
                with self.assertRaises(ValueError):verify(a)
    def test_ros_log_pointer_only(self):
        for absolute in (False,True):
            with tempfile.TemporaryDirectory() as t:
                d=Path(t);root=d/'run';log=root/'runs'/'abc'/'ros-logs';session=log/'session';session.mkdir(parents=True)
                (session/'launch.log').write_text('actual log fixture')
                (log/'latest').symlink_to('/evidence/runs/abc/ros-logs/session' if absolute else 'session')
                a=d/'a.tar.gz';r=pack(root,a);self.assertEqual(r['excluded_ros_latest'],1)
                with tarfile.open(a,'r:gz') as z:
                    self.assertTrue(all(x.isfile() for x in z))
                    self.assertNotIn('runs/abc/ros-logs/latest',z.getnames())
                    self.assertIn('runs/abc/ros-logs/session/launch.log',z.getnames())
                    self.assertEqual(json.load(z.extractfile('archive_exclusions.json'))['excluded_symlinks'][0]['path'],'runs/abc/ros-logs/latest')
    def test_bad_ros_log_pointer(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t);root=d/'run';log=root/'ros-logs';log.mkdir(parents=True)
            (log/'latest').symlink_to('/etc')
            with self.assertRaisesRegex(ValueError,'unsupported symlink'):pack(root,d/'a.tar.gz')
    def test_symlink(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t);root=d/'run';root.mkdir();(root/'s').symlink_to('/etc/passwd')
            with self.assertRaises(ValueError):pack(root,d/'a.tar.gz')
if __name__=='__main__':unittest.main()
