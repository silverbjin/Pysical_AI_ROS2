"""Native integration of supervisor, qualification guard, journal and watchdog.

Fixture uses actual separate processes and fixed restore adapter with a fake
WSL transport. No actual clock/service commands are invoked.
"""
import hashlib
import json
import pathlib
import os
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"python"))
import remote_qa_qualification as q
import remote_qa_recovery_journal as j
import remote_qa_restore_adapter as a
import remote_qa_watchdog as w
try:
    import remote_qa_supervisor as s
except ModuleNotFoundError:
    s=None

def sha(b):return hashlib.sha256(b).hexdigest()

class Backend:
    """Trusted test-only backend; no remote deserialization."""
    def __init__(self,mode):
        self.mode=mode
        self.base={"state":{"LoadState":"loaded","ActiveState":"active","SubState":"running","UnitFileState":"enabled","MainPID":"10"},
            "config":{"fragment_record":{"sha256":sha(b"unit")},"dropins":[{"sha256":sha(b"drop")}]},"instance":{"boot_id":"a","pid1_start_ticks":"10"},
            "protected":{"clocksource":"fixture"},"provenance":[],"install_links":[]}
        self.raw=json.dumps(self.base).encode("ascii")
    def prepare(self,p):
        g=p/"guest";g.mkdir()
        (g/"original.json").write_bytes(self.raw)
        (g/"unit-file.backup").write_bytes(b"unit")
        (g/"dropin-1.backup").write_bytes(b"drop")
        (p/"fixture.bin").write_bytes(b"active")
        source=p/"install/bundle/scripts/guest_timesyncd_transaction.py"
        source.parent.mkdir(parents=True)
        source.write_bytes(b"fixture source")
        (p/"install/remote_qa_bundle_manifest.json").write_bytes(b"fixture manifest")
    def recheck(self,p):
        return dict(ok=True,baseline_sha256=sha(self.raw),active_containers=1 if self.mode=="drift" else 0,unrelated_guest_workloads=0)
    def apply(self,p):
        (p/"guest/apply-attempt.json").write_text(json.dumps({"attempted":True,"instance":self.base["instance"]}),encoding="ascii")
        (p/"fixture.bin").write_bytes(b"disabled")
        if self.mode=="residual_native":
            child=p/"owned-child";child.mkdir()
            (child/"worker.lease").write_bytes(b"0")
            code="""import sys,time
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import remote_qa_watchdog as w
p=Path(sys.argv[2])
with w.try_lease(p) as held:
    assert held
    (p/"live").write_bytes(b"1")
    until=time.monotonic()+12
    while not (p/"stop").exists() and time.monotonic()<until:
        time.sleep(.05)
(p/"exited").write_bytes(b"1")
"""
            proc=subprocess.Popen([sys.executable,"-B","-c",code,str(pathlib.Path(w.__file__).parent),str(child)],
                stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            until=time.monotonic()+5
            while not (child/"live").exists() and time.monotonic()<until:
                if proc.poll() is not None:raise RuntimeError("child failed")
                time.sleep(.05)
            if not (child/"live").exists():raise RuntimeError("child not ready")
            os._exit(18)
        if self.mode=="crash":
            os._exit(17)
        if self.mode=="timeout":time.sleep(60)
        if self.mode=="parent_loss":time.sleep(24)
        if self.mode=="partial":raise RuntimeError("partial")
        return dict(ok=True)
    def restart(self,p):return dict(ok=True,target="Ubuntu-24.04",new_instance=True)
    def collect(self,p):
        return dict(ok=True,idle_coverage_s=620,load_coverage_s=620,step_count=1 if self.mode=="bad_clock" else 0,full_gate_pass=self.mode!="bad_clock")
    def quiescent(self,p):
        if self.mode=="residual_native":
            with w.try_lease(p/"owned-child") as free:return free
        return self.mode!="residual"
    def restore(self,p,record):
        import ntpath
        def transport(args,timeout):
            if args[4:7]==["/usr/bin/wslpath","-a","-u"]:
                drive,tail=ntpath.splitdrive(args[-1])
                return dict(returncode=0,stdout="/mnt/"+(drive[0].lower() if drive else "c")+"/"+tail.replace("\\","/").lstrip("/")+"\n",stderr="",timed_out=False,truncated=False)
            if args[-2]!="restore":raise AssertionError("not restore")
            if self.mode=="watchdog_crash":os._exit(19)
            if self.mode=="restore_fail":return dict(returncode=1,stdout="",stderr="",timed_out=False,truncated=False)
            (p/"fixture.bin").write_bytes(b"active")
            receipt={"restoration":"VERIFIED","state":dict(self.base["state"],MainPID="20"),"config":self.base["config"],"protected":self.base["protected"]}
            (p/"guest/restored.json").write_text(json.dumps(receipt),encoding="ascii")
            return dict(returncode=0,stdout="",stderr="",timed_out=False,truncated=False)
        with patch.object(a,"TRANSACTION_SHA256",sha(b"fixture source")),patch.object(a,"verify_pinned_bundle",return_value=12):
            return a._restore(p/"install",p,record,"C:/Windows/System32/wsl.exe",lambda:self.quiescent(p),transport)

class SupervisorTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(s,"supervisor missing")
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)
    def run_case(self,mode):
        b=Backend(mode)
        ready=dict(scope=q.SCOPE,runner_pin=q.RUNNER_PIN,candidate_pin=q.CANDIDATE_PIN,
            baseline_sha256=sha(b.raw),inventory_sha256="b"*64,preflight_sha256="c"*64,
            protected_snapshot_verified=True,workload_census_verified=True,active_containers=0,
            unrelated_guest_workloads=0,watchdog_verified=True)
        approval=dict(scope=q.SCOPE,request_id="d"*32,runner_pin=q.RUNNER_PIN,candidate_pin=q.CANDIDATE_PIN,
            baseline_sha256=ready["baseline_sha256"],operation=q.OP,used=False)
        r=s.run_supervisor(self.root,ready,approval,b,worker_timeout_s=3 if mode=="timeout" else 15,recovery_timeout_s=8)
        return r,self.root/approval["request_id"],ready,approval,b
    def test_success_actual_processes_and_fixed_adapter(self):
        r,p,ready,approval,b=self.run_case("normal")
        self.assertEqual(r["decision"],"CANDIDATE_REVIEW_REQUIRED",r)
        self.assertEqual(j.read(p)["phase"],"CLOSED")
        self.assertEqual((p/"fixture.bin").read_bytes(),b"active")
        self.assertNotEqual(r["worker_pid"],r["watchdog_pid"])
        self.assertFalse(r["owner_environment_acceptance"])
        self.assertEqual(s.run_supervisor(self.root,ready,approval,b)["decision"],"HOLD")
    def test_actual_worker_crash_restores(self):
        r,p,*_=self.run_case("crash")
        self.assertEqual(r["decision"],"HOLD",r)
        self.assertEqual(r["worker_exitcode"],17)
        self.assertEqual(j.read(p)["phase"],"CLOSED")
        self.assertEqual((p/"fixture.bin").read_bytes(),b"active")
    def test_timeout_terminates_only_owned_worker_and_restores(self):
        r,p,*_=self.run_case("timeout")
        self.assertEqual(r["decision"],"HOLD",r)
        self.assertTrue(r["worker_timed_out"])
        self.assertEqual((p/"fixture.bin").read_bytes(),b"active")
    def test_partial_apply_and_bad_clock_always_restore(self):
        for mode in ("partial","bad_clock"):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as tmp:
                self.root=pathlib.Path(tmp)
                r,p,*_=self.run_case(mode)
                self.assertEqual(r["decision"],"HOLD",r)
                self.assertEqual(j.read(p)["phase"],"CLOSED")
                self.assertEqual((p/"fixture.bin").read_bytes(),b"active")
    def test_residual_or_restore_failure_no_retry(self):
        for mode in ("residual","restore_fail","watchdog_crash"):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as tmp:
                self.root=pathlib.Path(tmp)
                r,p,ready,approval,b=self.run_case(mode)
                self.assertEqual(r["decision"],"RECOVERY_REQUIRED",r)
                self.assertEqual(j.read(p)["phase"],"MUTATION_POSSIBLE")
                self.assertEqual((p/"fixture.bin").read_bytes(),b"disabled")
                approval["request_id"]="e"*32
                self.assertEqual(s.run_supervisor(self.root,ready,approval,b)["decision"],"HOLD")
    def test_drift_before_mutation(self):
        r,p,*_=self.run_case("drift")
        self.assertEqual(r["decision"],"HOLD",r)
        self.assertEqual((p/"fixture.bin").read_bytes(),b"active")
        self.assertFalse((p/"guest/apply-attempt.json").exists())


    def test_real_residual_child_blocks_restore(self):
        try:
            r,p,*_=self.run_case("residual_native")
            self.assertEqual(r["decision"],"RECOVERY_REQUIRED",r)
            self.assertEqual(r["worker_exitcode"],18)
            self.assertTrue((p/"owned-child/live").exists())
            self.assertFalse((p/"owned-child/exited").exists())
            self.assertFalse((p/"restore-dispatch.json").exists())
            self.assertFalse((p/"restore-attempt.json").exists())
            self.assertEqual((p/"fixture.bin").read_bytes(),b"disabled")
        finally:
            child=self.root/("d"*32)/"owned-child"
            if child.exists():
                (child/"stop").write_bytes(b"1")
                until=time.monotonic()+13
                while not (child/"exited").exists() and time.monotonic()<until:time.sleep(.05)
                self.assertTrue((child/"exited").exists())
        # Independent subsequent watcher invocation: no previous restore write,
        # worker is gone and its actual owned child has released the lease.
        backend=Backend("residual_native")
        recovered=w.watch(p,lambda record:backend.restore(p,record),timeout_s=3,
                          pre_restore=lambda record:backend.quiescent(p))
        self.assertEqual(recovered["decision"],"RESTORED_REVIEW_REQUIRED",recovered)
        self.assertEqual(j.read(p)["phase"],"RESTORED")
        self.assertEqual((p/"fixture.bin").read_bytes(),b"active")
        self.assertTrue((p/"restore-dispatch.json").exists())


    def test_actual_supervisor_loss_stops_worker_and_restores(self):
        # Native process termination, not an injected boolean. The watchdog
        # is outside the supervisor's Python process; the fixture contains
        # no real WSL descendants or system services.
        p=self.root/("d"*32)
        proc=subprocess.Popen([sys.executable,"-B",__file__,"--parent-loss-fixture",str(self.root)],
            stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            deadline=time.monotonic()+12
            while time.monotonic()<deadline:
                if (p/"fixture.bin").is_file() and (p/"fixture.bin").read_bytes()==b"disabled":break
                if proc.poll() is not None:self.fail("fixture supervisor exited")
                time.sleep(.05)
            else:self.fail("fixture mutation not observed")
            proc.kill();proc.wait(timeout=10)
            self.assertNotEqual(proc.returncode,0)
            deadline=time.monotonic()+20
            while time.monotonic()<deadline:
                if (p/"watchdog-result.json").exists():break
                time.sleep(.05)
            else:self.fail("independent recovery result absent")
            v=json.loads((p/"watchdog-result.json").read_text())
            self.assertEqual(v["decision"],"RESTORED_REVIEW_REQUIRED",v)
            self.assertEqual(j.read(p)["phase"],"RESTORED")
            self.assertEqual((p/"fixture.bin").read_bytes(),b"active")
            self.assertFalse(v["owner_environment_acceptance"])
        finally:
            if proc.poll() is None:proc.kill();proc.wait(timeout=10)
            # The worker fixture has a bounded natural exit even on RED.
            # Wait for child leases to be released before temp cleanup.
            if (p/"worker.lease").exists():
                deadline=time.monotonic()+25
                while time.monotonic()<deadline:
                    try:
                        with w.try_lease(p) as free:
                            if free and (p/"watchdog-result.json").exists():break
                    except OSError:pass
                    time.sleep(.1)

def parent_loss_fixture(root):
    b=Backend("parent_loss")
    ready=dict(scope=q.SCOPE,runner_pin=q.RUNNER_PIN,candidate_pin=q.CANDIDATE_PIN,
        baseline_sha256=sha(b.raw),inventory_sha256="b"*64,preflight_sha256="c"*64,
        protected_snapshot_verified=True,workload_census_verified=True,active_containers=0,
        unrelated_guest_workloads=0,watchdog_verified=True)
    approval=dict(scope=q.SCOPE,request_id="d"*32,runner_pin=q.RUNNER_PIN,candidate_pin=q.CANDIDATE_PIN,
        baseline_sha256=ready["baseline_sha256"],operation=q.OP,used=False)
    s.run_supervisor(pathlib.Path(root),ready,approval,b,worker_timeout_s=35,recovery_timeout_s=8)


def owned_job_worker(root):
    root=pathlib.Path(root)
    until=time.monotonic()+15
    while not (root/"job-gate").exists():
        if time.monotonic()>=until:return
        time.sleep(.05)
    child=subprocess.Popen([sys.executable,"-I","-B","-c","import time;time.sleep(60)"],
        stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    w.marker(root,"job-child.json",{"pid":child.pid})
    try:child.wait(timeout=65)
    finally:
        if child.poll() is None:child.kill();child.wait(timeout=5)

def owned_job_fixture(root):
    import multiprocessing as mp
    from remote_qa_windows_job import OwnedWindowsJob
    root=pathlib.Path(root)
    ctx=mp.get_context("spawn")
    proc=ctx.Process(target=owned_job_worker,args=(str(root),))
    with OwnedWindowsJob() as job:
        proc.start()
        try:
            job.assign_waiting_process(proc.sentinel)
            w.marker(root,"job-gate",{"assigned":True})
            if not s.wait_until(lambda:(root/"job-child.json").exists(),15):
                raise RuntimeError("WINDOWS_JOB_CHILD_ABSENT")
            if not s.wait_until(lambda:job.active_processes()==2,5):
                raise RuntimeError("WINDOWS_JOB_DESCENDANT_NOT_CONTAINED")
            child=json.loads((root/"job-child.json").read_text())
            w.marker(root,"job-verified.json",{"worker":proc.pid,"child":child["pid"],"active":2})
            time.sleep(60)
        finally:
            job.terminate()
            proc.join(5)
            if proc.is_alive():proc.kill();proc.join(5)
            proc.close()

@unittest.skipUnless(os.name=="nt","Windows native Job Object required")
class WindowsJobTests(unittest.TestCase):
    def test_actual_job_owner_death_terminates_windows_descendants(self):
        import ctypes
        from ctypes import wintypes as wt
        k=ctypes.WinDLL("kernel32",use_last_error=True)
        k.OpenProcess.argtypes=[wt.DWORD,wt.BOOL,wt.DWORD]
        k.OpenProcess.restype=wt.HANDLE
        k.WaitForSingleObject.argtypes=[wt.HANDLE,wt.DWORD]
        k.WaitForSingleObject.restype=wt.DWORD
        k.CloseHandle.argtypes=[wt.HANDLE]
        k.CloseHandle.restype=wt.BOOL
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            owner=subprocess.Popen([sys.executable,"-B",__file__,"--owned-job-fixture",str(root)],
                stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            handles=[]
            try:
                witness=root/"job-verified.json"
                self.assertTrue(s.wait_until(lambda:witness.exists() or owner.poll() is not None,25))
                if not witness.exists():self.fail(owner.communicate(timeout=5)[1])
                data=json.loads(witness.read_text())
                self.assertEqual(data["active"],2)
                # Open handles BEFORE killing the job owner: no later PID reuse
                # or process-name based decision. Fixture children only.
                for key in ("worker","child"):
                    handle=k.OpenProcess(0x100000,False,data[key])
                    if not handle:raise ctypes.WinError(ctypes.get_last_error())
                    handles.append(handle)
                    self.assertEqual(k.WaitForSingleObject(handle,0),258)
                owner.kill();owner.wait(timeout=10)
                self.assertNotEqual(owner.returncode,0)
                for handle in handles:
                    self.assertEqual(k.WaitForSingleObject(handle,10000),0)
            finally:
                if owner.poll() is None:owner.kill();owner.wait(timeout=10)
                for handle in handles:k.CloseHandle(handle)
                owner.communicate(timeout=10)

if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--parent-loss-fixture":
        parent_loss_fixture(sys.argv[2])
    elif len(sys.argv)==3 and sys.argv[1]=="--owned-job-fixture":
        owned_job_fixture(sys.argv[2])
    else:unittest.main()

