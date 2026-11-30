import contextlib,hashlib,io,json,os,subprocess,sys,tarfile,tempfile,time,unittest
from unittest.mock import patch
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
from verify_evidence import digest,verify,valid_name
from owner_runner import pack,source,Blocked,ORDER,run_logged
import owner_runner
class ReleaseContract(unittest.TestCase):
    def test_sha_drift(self):
        with self.assertRaisesRegex(Blocked,'SOURCE_SHA_DRIFT'):source('0'*40)
    def test_archive_roundtrip_and_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d)/'run';r.mkdir()
            for n in ('owner-result.json','source-receipt.json','environment.json','process_audit.json'):(r/n).write_text('{}')
            (r/'raw.mcap').write_bytes(b'mock bytes')
            a=pack(r);self.assertEqual(a['verified_files'],5)
            arc=r.parent/'run.evidence.tar.gz';side=arc.with_name(arc.name+'.sha256')
            side.write_text('0'*64+'  '+arc.name+'\n')
            with self.assertRaisesRegex(ValueError,'ARCHIVE_SHA_DRIFT'):verify(arc,side)
    def test_wrong_internal_and_path(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/'x.tar.gz';s=Path(d)/'x.sha256'
            for name,manifest,reason in [('data','0'*64+'  data\n','INTERNAL_HASH'),('../escape','0'*64+'  data\n','UNSAFE_ARCHIVE')]:
                with tarfile.open(a,'w:gz') as t:
                    for n,b in [(name,b'x'),('manifest.sha256',manifest.encode())]:
                        m=tarfile.TarInfo(n);m.size=len(b);t.addfile(m,io.BytesIO(b))
                s.write_text(digest(a)+'  '+a.name+'\n')
                with self.assertRaisesRegex(ValueError,reason):verify(a,s)
    def test_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d)/'run';r.mkdir();(r/'link').symlink_to('/etc/passwd')
            with self.assertRaisesRegex(ValueError,'SYMLINK'):pack(r)
    def test_mapping(self):
        m=json.loads((root/'evidence/release_traceability.json').read_text())
        for key,prefix,count in [('code','C',24),('cli','CLI',7),('exercises','Q',12),('guides','15.',9)]:
            expected={prefix+(str(i) if key in ('guides','exercises') else f'{i:02d}') for i in range(1,count+1)}
            self.assertEqual(set(m[key]),expected)
            for row in m[key].values():
                for p in row['paths']:self.assertTrue((root.parent/p).is_file(),p)
        self.assertEqual(ORDER,('build','mock','physical_basic','cube','joint','faults'))
class OwnerProgress(unittest.TestCase):
    def test_live_output_and_original_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            log=Path(d)/'child.log'; ack=Path(d)/'ack'
            class Sink(io.StringIO):
                def write(self, text):
                    result=super().write(text)
                    if 'live-marker' in self.getvalue():ack.touch()
                    return result
            sink=Sink()
            code="import os,sys,time,pathlib; os.write(1,b'live-marker\\n'); a=pathlib.Path(sys.argv[1]); deadline=time.monotonic()+3\nwhile not a.exists() and time.monotonic()<deadline:time.sleep(.02)\nassert a.exists(); os.write(2,b'error-marker\\xff\\n'); sys.exit(7)"
            with contextlib.redirect_stdout(sink):
                rc=run_logged([sys.executable,'-c',code,str(ack)],log,timeout=5)
            self.assertEqual(rc,7)
            self.assertEqual(log.read_bytes(),b'live-marker\nerror-marker\xff\n')
            self.assertIn('error-marker',sink.getvalue())
            self.assertIn('CH15_LOG=',sink.getvalue())
    def test_quiet_heartbeat(self):
        with tempfile.TemporaryDirectory() as d:
            log=Path(d)/'quiet.log'; sink=io.StringIO()
            with patch.object(owner_runner,'LOG_HEARTBEAT_SECONDS',.05),contextlib.redirect_stdout(sink):
                self.assertEqual(run_logged([sys.executable,'-c','import time; time.sleep(.35)'],log,timeout=3),0)
            self.assertIn('CH15_RUNNING elapsed=',sink.getvalue())
            self.assertEqual(log.read_bytes(),b'')
    def test_large_output_exact(self):
        with tempfile.TemporaryDirectory() as d:
            log=Path(d)/'large.log'; sink=io.StringIO()
            with contextlib.redirect_stdout(sink):
                rc=run_logged([sys.executable,'-c',"import os; os.write(1,b'x'*300000)"],log,timeout=5)
            self.assertEqual(rc,0)
            self.assertEqual(log.read_bytes(),b'x'*300000)
            self.assertTrue(sink.getvalue().endswith('x'*300000))
    def test_timeout_reaps_child(self):
        with tempfile.TemporaryDirectory() as d:
            log=Path(d)/'timeout.log'; pid=Path(d)/'pid'
            code="import os,sys,time,pathlib; pathlib.Path(sys.argv[1]).write_text(str(os.getpid())); time.sleep(30)"
            with contextlib.redirect_stdout(io.StringIO()),self.assertRaises(subprocess.TimeoutExpired):
                run_logged([sys.executable,'-c',code,str(pid)],log,timeout=.5)
            with self.assertRaises(ProcessLookupError):os.kill(int(pid.read_text()),0)
    def test_interrupt_reaps_child(self):
        with tempfile.TemporaryDirectory() as d:
            log=Path(d)/'cancel.log'; pid=Path(d)/'pid'
            class InterruptSink(io.StringIO):
                def write(self,text):
                    if 'cancel-marker' in text:raise KeyboardInterrupt
                    return super().write(text)
            code="import os,sys,time,pathlib,signal; signal.signal(signal.SIGINT,lambda *_:sys.exit(130)); pathlib.Path(sys.argv[1]).write_text(str(os.getpid())); print('cancel-marker',flush=True); time.sleep(30)"
            with contextlib.redirect_stdout(InterruptSink()),self.assertRaises(KeyboardInterrupt):
                run_logged([sys.executable,'-c',code,str(pid)],log,timeout=5)
            self.assertEqual(log.read_bytes(),b'cancel-marker\n')
            with self.assertRaises(ProcessLookupError):os.kill(int(pid.read_text()),0)
if __name__=='__main__':unittest.main()
