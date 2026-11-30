"""Actual hosted Linux root-only guest release fixture, no clock or Docker write."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
import uuid
from unittest.mock import patch

MODULES=str(Path(__file__).resolve().parents[1]/"python")
sys.path.insert(0,MODULES)
import remote_qa_guest_gate as gate
import remote_qa_guest_ownership as ownership
import remote_qa_guest_service as service
import remote_qa_host_stage_gate as host
import remote_qa_recovery_journal as journal
import remote_qa_watchdog as watchdog
import remote_qa_qualification as qualification
import remote_qa_guest_launch as launch
import remote_qa_guest_control as control
import remote_qa_fixed_controller as controller

WORKER=r"""
import pathlib,sys,time
sys.path.insert(0,sys.argv[1])
import remote_qa_guest_gate as gate
gate.ROOT=pathlib.Path(sys.argv[2])
rid,arm,cmd,out=sys.argv[3:]
out=pathlib.Path(out)
(out/"waiting").write_text("ready")
end=time.monotonic()+60
while time.monotonic()<end:
    try:
        gate.consume(rid,"idle",arm,cmd)
        break
    except FileNotFoundError:
        time.sleep(.05)
else:
    raise RuntimeError("release timeout")
(out/"side-effect").write_text("fixture only")
try:
    gate.consume(rid,"idle",arm,cmd)
except FileExistsError:
    (out/"replay-denied").write_text("yes")
else:
    raise RuntimeError("replay accepted")
time.sleep(60)
"""


def run(args,check=True):
    return subprocess.run(args,capture_output=True,text=True,timeout=20,check=check)


def wait_until(pred,timeout=15):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        if pred():
            return
        time.sleep(.05)
    raise AssertionError("fixture timeout")


class ActualStageGate(unittest.TestCase):
    def test_actual_mainpid_one_use_release(self):
        self.assertEqual(os.geteuid(),0)
        rid=uuid.uuid4().hex
        anchor="ch15rqa"+rid+"-anchor.service"
        unit=service.unit_name(rid,"idle")
        slice_name=ownership.group_name(rid)
        with tempfile.TemporaryDirectory(prefix="ch15-rqa-ci-",dir="/run") as temp:
            root=Path(temp);out=root/"out";out.mkdir(mode=0o700)
            with patch.object(gate,"ROOT",root/"gate"):
                try:
                    run(["/usr/bin/systemd-run","--quiet","--unit="+anchor,"--slice="+slice_name,
                         "--property=Type=oneshot","--remain-after-exit","/usr/bin/true"])
                    cmd=hashlib.sha256(b"fixed fixture command").hexdigest()
                    arm=gate.prepare(rid,"idle","a"*40,"b"*64,"c"*64,cmd)
                    arm_sha=gate.digest(arm)
                    path=gate.open_gate(rid,"idle")
                    with self.assertRaises(FileExistsError):
                        gate.prepare(rid,"idle","a"*40,"b"*64,"c"*64,cmd)
                    run(["/usr/bin/systemd-run","--quiet","--unit="+unit,"--slice="+slice_name,
                         "--property=Type=exec","--property=KillMode=control-group","--property=Delegate=no",
                         "--property=TimeoutStopSec=5s","--property=RuntimeMaxSec=80s",
                         sys.executable,"-c",WORKER,MODULES,str(gate.ROOT),rid,arm_sha,cmd,str(out)])
                    wait_until(lambda:(out/"waiting").exists())
                    birth=gate.record_birth(rid,"idle",arm_sha)
                    birth_sha=gate.digest(birth)
                    self.assertFalse((out/"side-effect").exists())
                    self.assertFalse((path/"consumed.json").exists())
                    with self.assertRaises(ValueError):
                        gate.release(rid,"idle",arm_sha,"d"*64)
                    self.assertFalse((path/"release.json").exists())
                    with self.assertRaises(FileNotFoundError):
                        gate.consume(rid,"idle",arm_sha,cmd)
                    release=gate.release(rid,"idle",arm_sha,birth_sha)
                    with self.assertRaisesRegex(ValueError,"GATE_NOT_MAINPID"):
                        gate.consume(rid,"idle",arm_sha,cmd)
                    with self.assertRaises(FileExistsError):
                        gate.release(rid,"idle",arm_sha,birth_sha)
                    wait_until(lambda:(out/"replay-denied").exists())
                    self.assertTrue((out/"side-effect").exists())
                    self.assertEqual(gate.read(path,"consumed.json")["release_sha256"],gate.digest(release))
                    for name in ("armed.json","birth.json","release.json","consumed.json"):
                        self.assertEqual((path/name).stat().st_mode&0o777,0o600)
                    run(["/usr/bin/systemctl","stop",unit])
                    self.assertTrue(ownership.group_empty(birth["witness"]["group"],ownership.observe_group(rid)))
                    print("RQA_ACTUAL_GUEST_STAGE_GATE_PASS no_pre_release_effect=true mainpid_only=true replay_denied=true owner=false")
                finally:
                    for name in (unit,anchor,slice_name):
                        run(["/usr/bin/systemctl","stop",name],check=False)


class ActualHostGuestChain(unittest.TestCase):
    def test_actual_host_claim_then_guest_consume_and_natural_exit(self):
        self.assertEqual(os.geteuid(),0)
        rid=uuid.uuid4().hex
        stage="apply"  # disposable fixture only, never a service mutation.
        anchor="ch15rqa"+rid+"-anchor.service"
        unit=service.unit_name(rid,stage)
        slice_name=ownership.group_name(rid)
        with tempfile.TemporaryDirectory(prefix="ch15-rqa-ci-",dir="/run") as temp:
            root=Path(temp)
            out=root/"out";out.mkdir(mode=0o700)
            state=root/"state";state.mkdir(mode=0o700)
            with patch.object(gate,"ROOT",root/"gate"):
                try:
                    run(["/usr/bin/systemd-run","--quiet","--unit="+anchor,"--slice="+slice_name,
                         "--property=Type=oneshot","--remain-after-exit","/usr/bin/true"])
                    base="b"*64
                    ready=dict(scope=qualification.SCOPE,runner_pin=qualification.RUNNER_PIN,
                        candidate_pin=qualification.CANDIDATE_PIN,baseline_sha256=base,
                        inventory_sha256="c"*64,preflight_sha256="d"*64,
                        protected_snapshot_verified=True,workload_census_verified=True,
                        active_containers=0,unrelated_guest_workloads=0,watchdog_verified=True)
                    approval=dict(scope=qualification.SCOPE,request_id=rid,
                        runner_pin=qualification.RUNNER_PIN,candidate_pin=qualification.CANDIDATE_PIN,
                        baseline_sha256=base,operation=qualification.OP,used=False)
                    # Exact fixture program identity; production fixed launcher
                    # and private ACL verification are deliberately not claimed.
                    worker=WORKER.replace('"idle"','"apply"').replace('time.sleep(60)','sys.exit(0)')
                    cmd=hashlib.sha256(worker.encode()).hexdigest()
                    execution=dict(scope="OWNER_REMOTE_QA_EXECUTION_V1",request_id=rid,
                        baseline_sha256=base,production_pin="a"*40,workload_receipt_sha256="f"*64,
                        readiness_sha256=gate.digest(ready),legacy_approval_sha256=gate.digest(approval),
                        initial_instance=ownership.guest_instance(),
                        stage_command_sha256={s:cmd if s==stage else "e"*64 for s in service.STAGES})
                    p=journal.arm(state,rid,base)
                    watchdog.prepare_lease(p)
                    with watchdog.worker_lease(p):
                        watchdog.marker(p,"watchdog-observed.json",watchdog.binding(journal.read(p)))
                        esha=host.bind_approval(p,ready,approval,execution)
                        journal.advance(p,"MUTATION_POSSIBLE")
                        arm=gate.prepare(rid,stage,"a"*40,base,esha,cmd)
                        arm_sha=host.record_arm(p,esha,stage,arm,cmd)
                        run(["/usr/bin/systemd-run","--quiet","--unit="+unit,"--slice="+slice_name,
                             "--property=Type=exec","--property=KillMode=control-group","--property=Delegate=no",
                             "--property=TimeoutStopSec=5s","--property=RuntimeMaxSec=80s","--remain-after-exit",
                             sys.executable,"-c",worker,MODULES,str(gate.ROOT),rid,arm_sha,cmd,str(out)])
                        wait_until(lambda:(out/"waiting").exists())
                        birth=gate.record_birth(rid,stage,arm_sha)
                        birth_sha=host.record_birth(p,esha,stage,birth)
                        self.assertFalse((out/"side-effect").exists())
                        claim=host.claim_release(p,esha,stage)
                        self.assertEqual(host.read(p,host.stage_file(stage,"release-claim")),claim)
                        self.assertFalse((gate.open_gate(rid,stage)/"release.json").exists())
                        receipt=gate.release(rid,stage,arm_sha,birth_sha)
                        host.record_release(p,esha,stage,receipt)
                        wait_until(lambda:(out/"replay-denied").exists())
                        consumed=gate.read(gate.open_gate(rid,stage),"consumed.json")
                        host.record_consume(p,esha,stage,consumed)
                        def exited():
                            q=run(["/usr/bin/systemctl","show","--property=ActiveState",
                                   "--property=SubState","--property=Result","--property=ExecMainStatus",unit])
                            return set(q.stdout.splitlines())=={"ActiveState=active","SubState=exited","Result=success","ExecMainStatus=0"}
                        wait_until(exited)
                        evidence=service.observe_completion(birth["witness"])
                        self.assertEqual(evidence["invocation_id"],birth["witness"]["invocation_id"])
                        self.assertEqual(evidence["exitcode"],0)
                        self.assertEqual(evidence["group"]["populated"],0)
                        with self.assertRaises(ValueError):
                            service.observe_completion(dict(birth["witness"],invocation_id="f"*32))
                        with self.assertRaises(ValueError):
                            service.observe_completion(dict(birth["witness"],pid=birth["witness"]["pid"]+1))
                        done=host.finish_stage(p,esha,stage,evidence["group"],evidence["exitcode"],gate.digest(evidence),terminal=evidence)
                        print("RQA_ACTUAL_SYSTEMD_TERMINAL_PASS invocation=true natural_exit0=true empty=true owner=false")
                        self.assertEqual(done["instance"],arm["anchor"]["instance"])
                        self.assertTrue((out/"side-effect").exists())
                        self.assertEqual(journal.read(p)["phase"],"MUTATION_POSSIBLE")
                        self.assertEqual(host.claim_restart(p,esha)["target"],"Ubuntu-24.04")
                        # No restart or restoration is actually dispatched.
                        print("RQA_ACTUAL_HOST_GUEST_CHAIN_PASS durable_claim_first=true actual_exit0=true guest_empty=true owner=false")
                finally:
                    for name in (unit,anchor,slice_name):
                        run(["/usr/bin/systemctl","stop",name],check=False)


class ActualFixedGuestControl(unittest.TestCase):
    def test_control_launch_claim_and_actual_terminal(self):
        self.assertEqual(os.geteuid(),0)
        rid=uuid.uuid4().hex
        stage="apply"
        unit=service.unit_name(rid,stage)
        slice_name=ownership.group_name(rid)
        with tempfile.TemporaryDirectory(prefix="ch15-rqa-control-ci-",dir="/run") as temp:
            root=Path(temp);out=root/"out";out.mkdir(mode=0o700)
            # The actual control uses fixed argv only. This fixture substitutes
            # the benign worker for the WSL-only transaction launcher.
            with patch.object(gate,"ROOT",root/"gate"),patch.object(launch,"check_request",return_value=None):
                try:
                    a=control.create_anchor(rid,ownership.guest_instance())
                    self.assertEqual(a["group"]["populated"],0)
                    with self.assertRaises(FileExistsError):control.create_anchor(rid,ownership.guest_instance())
                    plan=launch.fixed_plan("a"*40,"b"*64,rid,stage,1000,1000)
                    cmd=launch.command_hash(plan)
                    arm=control.prepare(plan,"c"*64,"d"*64);asha=gate.digest(arm)
                    worker=WORKER.replace('"idle"','"apply"').replace("time.sleep(60)","sys.exit(0)")
                    argv=["/usr/bin/systemd-run","--quiet","--unit="+unit,"--slice="+slice_name,
                          "--property=Type=exec","--property=KillMode=control-group","--property=Delegate=no",
                          "--property=TimeoutStopSec=5s","--property=RuntimeMaxSec=80s","--remain-after-exit",
                          sys.executable,"-c",worker,MODULES,str(gate.ROOT),rid,asha,cmd,str(out)]
                    with patch.object(launch,"service_argv",return_value=argv):
                        control.start(plan,asha)
                        wait_until(lambda:(out/"waiting").exists())
                        birth=control.birth(plan,asha)
                        self.assertFalse((out/"side-effect").exists())
                        with self.assertRaises(FileNotFoundError):control.consumed(plan,asha)
                        control.release(plan,asha,gate.digest(birth))
                        wait_until(lambda:(out/"replay-denied").exists())
                        receipt=control.consumed(plan,asha)
                        self.assertEqual(receipt["command_sha256"],cmd)
                        def ended():
                            try:return control.terminal(plan,asha)
                            except (ValueError,RuntimeError):return None
                        end=time.monotonic()+15;result=None
                        while time.monotonic()<end and result is None:
                            result=ended()
                            if result is None:time.sleep(.05)
                        self.assertIsNotNone(result)
                        self.assertEqual(result["exitcode"],0)
                        self.assertEqual(result["group"]["populated"],0)
                        # Duplicate launch is denied even after successful exit.
                        with self.assertRaises(FileExistsError):control.start(plan,asha)
                        print("RQA_ACTUAL_FIXED_GUEST_CONTROL_PASS anchor=true claim_first=true consume=true terminal=true owner=false")
                finally:
                    for name in (unit,control.anchor_name(rid),slice_name):
                        run(["/usr/bin/systemctl","stop",name],check=False)

    def test_uncertain_launch_claim_blocks_retry_and_release(self):
        rid=uuid.uuid4().hex
        stage="apply"
        with tempfile.TemporaryDirectory(prefix="ch15-rqa-control-ci-",dir="/run") as temp:
            with patch.object(gate,"ROOT",Path(temp)/"gate"),patch.object(launch,"check_request",return_value=None):
                try:
                    control.create_anchor(rid,ownership.guest_instance())
                    plan=launch.fixed_plan("a"*40,"b"*64,rid,stage,1000,1000)
                    arm=control.prepare(plan,"c"*64,"d"*64);asha=gate.digest(arm)
                    original=control.checked
                    def fail_launch(argv,timeout):
                        if argv[0]=="/usr/bin/systemd-run":raise RuntimeError("fixture lost dispatch")
                        return original(argv,timeout)
                    with patch.object(control,"checked",side_effect=fail_launch):
                        with self.assertRaisesRegex(RuntimeError,"fixture lost dispatch"):control.start(plan,asha)
                    path=gate.open_gate(rid,stage)
                    self.assertTrue((path/"launch-claim.json").exists())
                    self.assertFalse((path/"launch-done.json").exists())
                    with self.assertRaises(FileExistsError):control.start(plan,asha)
                    with self.assertRaises(FileNotFoundError):control.birth(plan,asha)
                    with self.assertRaises(FileNotFoundError):control.release(plan,asha,"e"*64)
                    print("RQA_FIXED_GUEST_CONTROL_UNCERTAIN_LAUNCH_PASS retry=false release=false owner=false")
                finally:
                    for name in (service.unit_name(rid,stage),control.anchor_name(rid),ownership.group_name(rid)):
                        run(["/usr/bin/systemctl","stop",name],check=False)


class ActualHostController(unittest.TestCase):
    def test_fixed_host_orchestration_drives_real_guest_control_fixture(self):
        rid=uuid.uuid4().hex
        stage="apply"
        unit=service.unit_name(rid,stage)
        slice_name=ownership.group_name(rid)
        with tempfile.TemporaryDirectory(prefix="ch15-rqa-host-ci-",dir="/run") as temp:
            root=Path(temp);out=root/"out";out.mkdir(mode=0o700)
            state=root/"state";state.mkdir(mode=0o700)
            with patch.object(gate,"ROOT",root/"gate"),patch.object(launch,"check_request",return_value=None):
                try:
                    pin="a"*40;manifest="d"*64;base="b"*64
                    ready=dict(scope=qualification.SCOPE,runner_pin=qualification.RUNNER_PIN,
                        candidate_pin=qualification.CANDIDATE_PIN,baseline_sha256=base,
                        inventory_sha256="c"*64,preflight_sha256="d"*64,protected_snapshot_verified=True,
                        workload_census_verified=True,active_containers=0,unrelated_guest_workloads=0,watchdog_verified=True)
                    approval=dict(scope=qualification.SCOPE,request_id=rid,runner_pin=qualification.RUNNER_PIN,
                        candidate_pin=qualification.CANDIDATE_PIN,baseline_sha256=base,operation=qualification.OP,used=False)
                    plan=launch.fixed_plan(pin,manifest,rid,stage,1000,1000)
                    cmd=launch.command_hash(plan)
                    execution=dict(scope="OWNER_REMOTE_QA_EXECUTION_V1",request_id=rid,baseline_sha256=base,
                        production_pin=pin,workload_receipt_sha256="f"*64,readiness_sha256=gate.digest(ready),
                        legacy_approval_sha256=gate.digest(approval),initial_instance=ownership.guest_instance(),
                        stage_command_sha256={s:cmd if s==stage else "e"*64 for s in service.STAGES})
                    p=journal.arm(state,rid,base)
                    watchdog.prepare_lease(p)
                    with watchdog.worker_lease(p):
                        watchdog.marker(p,"watchdog-observed.json",watchdog.binding(journal.read(p)))
                        esha=host.bind_approval(p,ready,approval,execution)
                        journal.advance(p,"MUTATION_POSSIBLE")
                        wsl=r"C:\\Windows\\System32\\wsl.exe"
                        # Actual systemd is used; the cross-OS wsl.exe boundary
                        # is represented by this trusted fixture transport.
                        def fixture_argv(plan,asha):
                            worker=WORKER.replace('"idle"','"apply"').replace("time.sleep(60)","sys.exit(0)")
                            return ["/usr/bin/systemd-run","--quiet","--unit="+unit,"--slice="+slice_name,
                                  "--property=Type=exec","--property=KillMode=control-group","--property=Delegate=no",
                                  "--property=TimeoutStopSec=5s","--property=RuntimeMaxSec=80s","--remain-after-exit",
                                  sys.executable,"-c",worker,MODULES,str(gate.ROOT),rid,asha,cmd,str(out)]
                        calls=[]
                        def transport(argv,timeout):
                            op=argv[16];args=argv[17:]
                            self.assertEqual(argv,controller.controller_argv(wsl,plan,op,args))
                            calls.append(op)
                            if op in controller.ONCE:
                                self.assertTrue((p/("host-control-"+stage+"-"+op+".claim.json")).exists())
                            if op=="anchor":
                                result=control.create_anchor(rid,ownership.guest_instance())
                            elif op=="release":
                                self.assertFalse((out/"side-effect").exists())
                                self.assertTrue((p/host.stage_file(stage,"release-claim")).exists())
                                result=control.release(plan,*args)
                            else:
                                result={"prepare":control.prepare,"start":control.start,"birth":control.birth,
                                        "progress":control.progress}[op](plan,*args)
                            return {"returncode":0,"timed_out":False,"truncated":False,
                                    "stdout":gate.canonical(result).decode("ascii"),"stderr":""}
                        with patch.object(launch,"service_argv",side_effect=fixture_argv):
                            c=controller.FixedController(p,esha,wsl,transport,lambda plan,op,record:True)
                            c.anchor(plan)
                            done=c.run_stage(plan)
                        self.assertEqual(done["terminal"]["exitcode"],0)
                        self.assertTrue((out/"side-effect").exists())
                        self.assertEqual(done["group"]["populated"],0)
                        self.assertEqual(calls[:5],["anchor","prepare","start","birth","release"])
                        self.assertTrue(all(v=="progress" for v in calls[5:]))
                        print("RQA_ACTUAL_HOST_CONTROLLER_CHAIN_PASS actual_systemd=true durable_claim=true wsl_transport=fixture owner=false")
                finally:
                    for name in (unit,control.anchor_name(rid),slice_name):
                        run(["/usr/bin/systemctl","stop",name],check=False)


if __name__=="__main__":
    unittest.main()
