"""Actual independent native processes; fixture bytes only, never system services."""
import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile
import time
import unittest

PYTHON=pathlib.Path(__file__).resolve().parents[1]/"python"
sys.path.insert(0,str(PYTHON))
import remote_qa_recovery_journal as j
try:
    import remote_qa_watchdog as w
except ModuleNotFoundError:
    w=None

WORKER=r"""
import sys,time
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import remote_qa_recovery_journal as j
import remote_qa_watchdog as w
p=Path(sys.argv[2]); fixture=p/'fixture.bin'
with w.worker_lease(p):
    w.await_watchdog(p,timeout_s=5,poll_s=.05)
    j.advance(p,'APPROVAL_CONSUMED')
    j.advance(p,'MUTATION_POSSIBLE')
    fixture.write_bytes(b'disabled')
    print('READY',flush=True)
    time.sleep(60)
"""
WATCHER=r"""
import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import remote_qa_watchdog as w
p=Path(sys.argv[2]); fixture=p/'fixture.bin'
def restore(record):
    if fixture.read_bytes() not in (b'active',b'disabled'):
        raise ValueError('foreign state')
    fixture.write_bytes(b'active')
    if fixture.read_bytes()!=b'active': raise ValueError('restore failed')
    return {'restoration':'VERIFIED','protected_preserved':True,
            'baseline_sha256':record['baseline_sha256'],
            'evidence_sha256':hashlib.sha256(fixture.read_bytes()).hexdigest()}
print(json.dumps(w.watch(p,restore,timeout_s=10,poll_s=.05)),flush=True)
"""

class WatchdogTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(w,"watchdog missing")
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.p=j.arm(pathlib.Path(self.tmp.name),"a"*32,hashlib.sha256(b"active").hexdigest())
        (self.p/"fixture.bin").write_bytes(b"active")
        w.prepare_lease(self.p)
    def spawn(self,code):
        p=subprocess.Popen([sys.executable,"-B","-c",code,str(PYTHON),str(self.p)],
                           stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        self.addCleanup(self.cleanup,p)
        return p
    def cleanup(self,p):
        if p.poll() is None:p.kill()
        p.communicate(timeout=10)
    def worker(self):
        p=self.spawn(WORKER)
        until=time.monotonic()+5
        while time.monotonic()<until and not (self.p/"worker-claim.json").exists():
            if p.poll() is not None:self.fail(p.communicate()[1])
            time.sleep(.05)
        self.assertTrue((self.p/"worker-claim.json").exists())
        self.assertEqual((self.p/"fixture.bin").read_bytes(),b"active")
        self.assertEqual(j.read(self.p)["phase"],"ARMED")
        watcher=self.spawn(WATCHER)
        until=time.monotonic()+10
        while time.monotonic()<until:
            if (self.p/"fixture.bin").read_bytes()==b"disabled": return p,watcher
            if p.poll() is not None:self.fail(p.communicate()[1])
            time.sleep(.05)
        self.fail("worker did not mutate fixture")
    def result(self,p):
        out,err=p.communicate(timeout=15)
        self.assertEqual(p.returncode,0,err)
        return json.loads(out)
    def test_independent_watchdog_restores_after_actual_worker_kill(self):
        worker,watcher=self.worker()
        until=time.monotonic()+5
        while time.monotonic()<until and not (self.p/"watchdog-observed.json").exists():
            time.sleep(.05)
        self.assertTrue((self.p/"watchdog-observed.json").exists())
        self.assertEqual((self.p/"fixture.bin").read_bytes(),b"disabled")
        self.assertIsNone(watcher.poll())
        worker.kill();worker.wait(timeout=10)
        r=self.result(watcher)
        self.assertEqual(r["decision"],"RESTORED_REVIEW_REQUIRED")
        self.assertEqual((self.p/"fixture.bin").read_bytes(),b"active")
        self.assertEqual(j.read(self.p)["phase"],"RESTORED")
        self.assertFalse(r["owner_environment_acceptance"])
        # No second restore call after terminal state.
        self.assertEqual(self.result(self.spawn(WATCHER))["decision"],"RESTORED_REVIEW_REQUIRED")
    def test_live_worker_blocks_restore(self):
        worker,watcher=self.worker()
        r=w.watch(self.p,lambda _:self.fail("concurrent restore"),timeout_s=.15,poll_s=.05)
        self.assertEqual(r["decision"],"WORKER_ACTIVE_REVIEW_REQUIRED")
        self.assertEqual((self.p/"fixture.bin").read_bytes(),b"disabled")
        worker.kill();worker.wait(timeout=10)
    def test_uncertain_restore_not_retried(self):
        worker,watcher=self.worker()
        watcher.kill();watcher.wait(timeout=10)
        (self.p/"fixture.bin").write_bytes(b"foreign")
        worker.kill();worker.wait(timeout=10)
        self.assertEqual(self.result(self.spawn(WATCHER))["decision"],"RECOVERY_REQUIRED")
        self.assertEqual(self.result(self.spawn(WATCHER))["decision"],"RECOVERY_REQUIRED")
        self.assertEqual((self.p/"fixture.bin").read_bytes(),b"foreign")
        self.assertTrue((self.p/"restore-attempt.json").exists())
    def test_no_mutation_no_restore(self):
        r=w.watch(self.p,lambda _:self.fail("no mutation"),timeout_s=.1,poll_s=.05)
        self.assertEqual(r["decision"],"HOLD_NO_RETRY")
    def test_bad_witness_blocks_retry(self):
        worker,watcher=self.worker();watcher.kill();watcher.wait(timeout=10)
        worker.kill();worker.wait(timeout=10)
        r=w.watch(self.p,lambda _:dict(restoration="VERIFIED",protected_preserved=True,
            baseline_sha256="0"*64,evidence_sha256="1"*64),timeout_s=.1,poll_s=.05)
        self.assertEqual(r["decision"],"RECOVERY_REQUIRED")
        r=w.watch(self.p,lambda _:self.fail("replayed"),timeout_s=.1,poll_s=.05)
        self.assertEqual(r["decision"],"RECOVERY_REQUIRED")

    def test_no_watchdog_never_mutates_and_no_worker_replay(self):
        with w.worker_lease(self.p):
            with self.assertRaisesRegex(RuntimeError,"WATCHDOG_NOT_OBSERVED"):
                w.await_watchdog(self.p,timeout_s=.1,poll_s=.05)
        self.assertEqual((self.p/"fixture.bin").read_bytes(),b"active")
        self.assertEqual(j.read(self.p)["phase"],"ARMED")
        with self.assertRaises(FileExistsError):
            with w.worker_lease(self.p):self.fail("replayed worker")

    def test_wrong_watchdog_binding_never_authorizes(self):
        with w.worker_lease(self.p):
            (self.p/"watchdog-observed.json").write_text(
                json.dumps({"request_id":"b"*32,"baseline_sha256":"a"*64,"worker_lease":"HELD"}),encoding="ascii")
            with self.assertRaisesRegex(ValueError,"WATCHDOG_BINDING"):
                w.await_watchdog(self.p,timeout_s=.1,poll_s=.05)
        self.assertEqual(j.read(self.p)["phase"],"ARMED")

if __name__=="__main__":
    unittest.main()
