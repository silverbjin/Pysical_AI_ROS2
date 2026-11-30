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


    def test_recovery_precondition_does_not_consume_restore_claim(self):
        # Lease release alone does not prove guest descendants are gone.
        j.advance(self.p,"APPROVAL_CONSUMED")
        j.advance(self.p,"MUTATION_POSSIBLE")
        (self.p/"fixture.bin").write_bytes(b"disabled")
        calls=[]
        def restore(record):
            calls.append(record)
            (self.p/"fixture.bin").write_bytes(b"active")
            return dict(restoration="VERIFIED",protected_preserved=True,
                        baseline_sha256=record["baseline_sha256"],
                        evidence_sha256=hashlib.sha256(b"active").hexdigest())
        blocked=w.watch(self.p,restore,timeout_s=.1,poll_s=.05,
                        pre_restore=lambda record:False)
        self.assertEqual(blocked["decision"],"RECOVERY_REQUIRED")
        self.assertFalse((self.p/"restore-attempt.json").exists())
        self.assertEqual(calls,[])
        self.assertEqual(j.read(self.p)["phase"],"MUTATION_POSSIBLE")
        # A new independent recovery invocation after proven quiescence
        # may make the FIRST attempt, not retry an uncertain write.
        recovered=w.watch(self.p,restore,timeout_s=.1,poll_s=.05,
                          pre_restore=lambda record:True)
        self.assertEqual(recovered["decision"],"RESTORED_REVIEW_REQUIRED")
        self.assertEqual(len(calls),1)
        self.assertEqual(j.read(self.p)["phase"],"RESTORED")
        again=w.watch(self.p,restore,timeout_s=.1,poll_s=.05,
                      pre_restore=lambda record:True)
        self.assertEqual(again["restore_evidence_sha256"],
                         j.read(self.p)["restore_evidence_sha256"])
        self.assertEqual(len(calls),1)

    def test_precondition_exception_and_uncertain_claim_fail_closed(self):
        j.advance(self.p,"APPROVAL_CONSUMED")
        j.advance(self.p,"MUTATION_POSSIBLE")
        def unverified(record):
            raise RuntimeError("census unavailable")
        r=w.watch(self.p,lambda _:self.fail("restore without census"),
                  timeout_s=.1,poll_s=.05,pre_restore=unverified)
        self.assertEqual(r["decision"],"RECOVERY_REQUIRED")
        self.assertFalse((self.p/"restore-attempt.json").exists())
        r=w.watch(self.p,lambda _:None,timeout_s=.1,poll_s=.05,
                  pre_restore=lambda record:True)
        self.assertEqual(r["decision"],"RECOVERY_REQUIRED")
        self.assertTrue((self.p/"restore-attempt.json").exists())
        r=w.watch(self.p,lambda _:self.fail("uncertain restore repeated"),
                  timeout_s=.1,poll_s=.05,pre_restore=lambda record:True)
        self.assertEqual(r["decision"],"RECOVERY_REQUIRED")


class StartupRecoveryTests(unittest.TestCase):
    def setUp(self):
        import remote_qa_recovery_startup as startup
        self.startup=startup
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)
        (self.root/"state.lock").write_bytes(b"0")
        unit=b"fixture unit"
        self.base={"state":{"LoadState":"loaded","ActiveState":"active","SubState":"running",
                    "UnitFileState":"enabled","MainPID":"10"},
                   "config":{"fragment_record":{"sha256":hashlib.sha256(unit).hexdigest()},"dropins":[]},
                   "instance":{"boot_id":"fixture","pid1_start_ticks":"10"},
                   "protected":{},"provenance":[],"install_links":[]}
        raw=json.dumps(self.base).encode("ascii")
        self.p=j.arm(self.root,"a"*32,hashlib.sha256(raw).hexdigest())
        self.guest=self.p/"guest";self.guest.mkdir()
        (self.guest/"original.json").write_bytes(raw)
        (self.guest/"unit-file.backup").write_bytes(unit)
        (self.p/"fixture.bin").write_bytes(b"active")
        w.prepare_lease(self.p)
        self.calls=[]
    def mark_apply(self):
        (self.guest/"apply-attempt.json").write_text(json.dumps({"attempted":True,"instance":self.base["instance"]}),encoding="ascii")
    def mutation(self):
        with w.worker_lease(self.p):
            w.marker(self.p,"watchdog-observed.json",w.binding(j.read(self.p)))
            w.await_watchdog(self.p,timeout_s=.1)
            j.advance(self.p,"APPROVAL_CONSUMED")
            j.advance(self.p,"MUTATION_POSSIBLE")
        self.mark_apply()
        (self.p/"fixture.bin").write_bytes(b"disabled")
    def restore(self,p,record):
        self.assertEqual(p,self.p)
        self.calls.append(record["request_id"])
        (p/"fixture.bin").write_bytes(b"active")
        return {"restoration":"VERIFIED","protected_preserved":True,
                "baseline_sha256":record["baseline_sha256"],
                "evidence_sha256":hashlib.sha256(b"active").hexdigest()}
    def recover(self,guard):
        return self.startup.recover_pending(self.root,self.restore,guard,timeout_s=.3)
    def test_startup_after_actual_worker_loss_first_attempt_only(self):
        worker=subprocess.Popen([sys.executable,"-B","-c",WORKER,str(PYTHON),str(self.p)],
                                stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        def cleanup():
            if worker.poll() is None:worker.kill()
            worker.communicate(timeout=5)
        self.addCleanup(cleanup)
        until=time.monotonic()+5
        while not (self.p/"worker-claim.json").exists() and time.monotonic()<until:
            time.sleep(.05)
        self.assertTrue((self.p/"worker-claim.json").exists())
        # Native fixture only: parent publishes the independent handshake.
        w.marker(self.p,"watchdog-observed.json",w.binding(j.read(self.p)))
        until=time.monotonic()+5
        while (self.p/"fixture.bin").read_bytes()!=b"disabled" and time.monotonic()<until:
            time.sleep(.05)
        self.assertEqual((self.p/"fixture.bin").read_bytes(),b"disabled")
        self.mark_apply()
        self.assertEqual(self.recover(lambda p,r:True)["decision"],"WORKER_ACTIVE_REVIEW_REQUIRED")
        self.assertEqual(self.calls,[])
        worker.kill();worker.wait(timeout=5)
        self.assertEqual(self.startup.discover(self.root)["decision"],"INDEPENDENT_GUARD_REQUIRED")
        self.assertEqual(self.recover(lambda p,r:False)["decision"],"RECOVERY_REQUIRED")
        self.assertFalse((self.p/"restore-attempt.json").exists())
        self.assertEqual(self.calls,[])
        restored=self.recover(lambda p,r:True)
        self.assertEqual(restored["decision"],"RESTORED_REVIEW_REQUIRED")
        self.assertEqual(restored["initial_phase"],"MUTATION_POSSIBLE")
        self.assertEqual(restored["phase"],"RESTORED")
        self.assertEqual((self.p/"fixture.bin").read_bytes(),b"active")
        self.assertEqual(j.read(self.p)["phase"],"RESTORED")
        self.assertEqual(self.recover(lambda p,r:True)["decision"],"RESTORED_REVIEW_REQUIRED")
        self.assertEqual(self.calls,["a"*32])
        self.assertEqual(j.read(self.p)["phase"],"RESTORED")
    def test_no_apply_receipt_is_not_proof_of_no_mutation(self):
        self.mutation()
        (self.guest/"apply-attempt.json").unlink()
        self.assertEqual(self.recover(lambda p,r:True)["decision"],"MUTATION_POSSIBLE_NO_APPLY_RECEIPT")
        self.assertFalse((self.p/"restore-attempt.json").exists())
        self.assertEqual(self.calls,[])
    def test_previous_dispatch_and_multiple_open_fail_closed(self):
        self.mutation()
        # A guest-only restore receipt also forbids a new attempt.
        (self.guest/"restore-attempt.json").write_text("{}",encoding="ascii")
        self.assertEqual(self.recover(lambda p,r:True)["decision"],"PREVIOUS_RESTORE_REVIEW_REQUIRED")
        (self.guest/"restore-attempt.json").unlink()
        j.arm(self.root,"b"*32,"b"*64)
        self.assertEqual(self.recover(lambda p,r:True)["decision"],"MULTIPLE_OPEN_TRANSACTIONS_REVIEW_REQUIRED")
        self.assertEqual(self.calls,[])
    def test_baseline_tamper_and_armed_never_dispatch(self):
        self.assertEqual(self.recover(lambda p,r:True)["decision"],"HOLD_NO_RETRY")
        self.mutation()
        (self.guest/"unit-file.backup").write_bytes(b"tampered")
        self.assertEqual(self.recover(lambda p,r:True)["decision"],"RECOVERY_STATE_REVIEW_REQUIRED")
        self.assertFalse((self.p/"restore-attempt.json").exists())
        self.assertEqual(self.calls,[])
    def test_unknown_state_entry_blocks_recovery(self):
        self.mutation()
        (self.root/"unknown").mkdir()
        self.assertEqual(self.recover(lambda p,r:True)["decision"],"RECOVERY_STATE_REVIEW_REQUIRED")
        self.assertEqual(self.calls,[])
    def test_prior_restore_attempt_not_retried_after_callback_failure(self):
        self.mutation()
        def uncertain(p,record):
            self.calls.append(record["request_id"])
            raise RuntimeError("uncertain fixture")
        result=self.startup.recover_pending(self.root,uncertain,lambda p,r:True,timeout_s=.3)
        self.assertEqual(result["decision"],"RECOVERY_REQUIRED")
        self.assertTrue((self.p/"restore-attempt.json").exists())
        self.assertEqual(self.recover(lambda p,r:True)["decision"],"PREVIOUS_RESTORE_REVIEW_REQUIRED")
        self.assertEqual(self.calls,["a"*32])

if __name__=="__main__":
    unittest.main()
