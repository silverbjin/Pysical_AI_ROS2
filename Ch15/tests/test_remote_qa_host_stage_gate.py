"""Native host/guest receipt binding tests; no real service writes."""
import json
import multiprocessing as mp
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"python"))
import remote_qa_host_stage_gate as h
import remote_qa_guest_gate as g
import remote_qa_guest_service as s
import remote_qa_guest_ownership as o
import remote_qa_recovery_journal as j
import remote_qa_watchdog as w
import remote_qa_qualification as q


def claim_then_die(p,execution_sha):
    h.claim_release(Path(p),execution_sha,"apply")
    # Deliberately bypass finally; no real guest release is dispatched.
    os._exit(17)


class HostStageGate(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.rid="a"*32
        self.base="b"*64
        self.inst={"boot_id":"12345678-1234-1234-1234-123456789abc","pid1_start_ticks":"10"}
        self.newinst=dict(self.inst,pid1_start_ticks="20")
        self.ready=dict(scope=q.SCOPE,runner_pin=q.RUNNER_PIN,candidate_pin=q.CANDIDATE_PIN,
                        baseline_sha256=self.base,inventory_sha256="c"*64,preflight_sha256="d"*64,
                        protected_snapshot_verified=True,workload_census_verified=True,
                        active_containers=0,unrelated_guest_workloads=0,watchdog_verified=True)
        self.approval=dict(scope=q.SCOPE,request_id=self.rid,runner_pin=q.RUNNER_PIN,
                           candidate_pin=q.CANDIDATE_PIN,baseline_sha256=self.base,operation=q.OP,used=False)
        self.execution=dict(scope="OWNER_REMOTE_QA_EXECUTION_V1",request_id=self.rid,
                            baseline_sha256=self.base,production_pin="e"*40,
                            workload_receipt_sha256="f"*64,readiness_sha256=g.digest(self.ready),
                            legacy_approval_sha256=g.digest(self.approval),initial_instance=self.inst,
                            stage_command_sha256={stage:g.digest({"stage":stage}) for stage in s.STAGES})
        self.p=j.arm(Path(self.tmp.name),self.rid,self.base)
        w.prepare_lease(self.p)
        with w.worker_lease(self.p):
            w.marker(self.p,"watchdog-observed.json",w.binding(j.read(self.p)))
        self.e=g.digest(self.execution)

    def bind(self):
        self.assertEqual(h.bind_approval(self.p,self.ready,self.approval,self.execution),self.e)
        self.assertEqual(j.read(self.p)["phase"],"APPROVAL_CONSUMED")
        j.advance(self.p,"MUTATION_POSSIBLE")

    def arm(self,stage,inst=None):
        return dict(scope="RQA_GUEST_STAGE_GATE_V1",request_id=self.rid,stage=stage,
                    source_pin=self.execution["production_pin"],baseline_sha256=self.base,
                    approval_sha256=self.e,command_sha256=self.execution["stage_command_sha256"][stage],
                    anchor=dict(request_id=self.rid,instance=inst or self.inst,device=1,inode=2,populated=0),
                    expires_ns=123456789)

    def birth(self,arm):
        stage=arm["stage"]
        return dict(arm_sha256=g.digest(arm),witness=dict(request_id=self.rid,stage=stage,
                    unit=s.unit_name(self.rid,stage),invocation_id="b"*32,pid=42,start_ticks=123,
                    cgroup=s.group_path(self.rid,stage),group=dict(arm["anchor"],populated=1)))

    def terminal(self,arm):
        # Explicit synthetic systemd receipt; actual observation is separate.
        b=self.birth(arm)["witness"]
        return dict(request_id=self.rid,stage=arm["stage"],invocation_id=b["invocation_id"],exitcode=0,
            group=arm["anchor"],properties={"Id":b["unit"],"InvocationID":b["invocation_id"],
                "ActiveState":"active","SubState":"exited","MainPID":"0","ExecMainPID":str(b["pid"]),
                "ExecMainCode":"1","ExecMainStatus":"0","Result":"success","Type":"exec",
                "KillMode":"control-group","Delegate":"no","RemainAfterExit":"yes"})

    def begin(self,stage,inst=None):
        arm=self.arm(stage,inst)
        h.record_arm(self.p,self.e,stage,arm,arm["command_sha256"])
        birth=self.birth(arm)
        h.record_birth(self.p,self.e,stage,birth)
        return arm,birth

    def run_stage(self,stage,inst=None):
        arm,birth=self.begin(stage,inst)
        claim=h.claim_release(self.p,self.e,stage)
        h.record_release(self.p,self.e,stage,claim)
        consume=dict(release_sha256=g.digest(claim),birth_sha256=g.digest(birth),command_sha256=arm["command_sha256"])
        h.record_consume(self.p,self.e,stage,consume)
        return h.finish_stage(self.p,self.e,stage,arm["anchor"],0,"9"*64,terminal=self.terminal(arm))

    def test_full_order_and_distinct_restart_instance(self):
        self.bind()
        self.run_stage("apply")
        claim=h.claim_restart(self.p,self.e)
        self.assertEqual(claim["target"],"Ubuntu-24.04")
        with self.assertRaisesRegex(ValueError,"HOST_RESTART_INSTANCE"):
            h.finish_restart(self.p,self.e,self.inst,"9"*64)
        h.finish_restart(self.p,self.e,self.newinst,"9"*64)
        for stage in ("verify","postflight","idle"):
            done=self.run_stage(stage,self.newinst)
            self.assertEqual(done["instance"],self.newinst)
        with self.assertRaisesRegex(ValueError,"DOCKER_FRESH_CENSUS_REQUIRED"):
            self.run_stage("docker",self.newinst)
        with self.assertRaises(FileNotFoundError):
            self.run_stage("final",self.newinst)
        self.assertEqual(j.read(self.p)["phase"],"MUTATION_POSSIBLE")

    def test_approval_and_command_drift_refused(self):
        with self.assertRaises(ValueError):
            h.bind_approval(self.p,self.ready,self.approval,dict(self.execution,readiness_sha256="0"*64))
        self.assertFalse((self.p/h.APPROVAL).exists())
        self.bind()
        with self.assertRaises(ValueError):
            h.bind_approval(self.p,self.ready,self.approval,self.execution)
        arm=self.arm("apply")
        with self.assertRaises(ValueError):
            h.record_arm(self.p,self.e,"apply",dict(arm,command_sha256="0"*64),"0"*64)
        with self.assertRaises(ValueError):
            h.record_arm(self.p,self.e,"apply",self.arm("apply",self.newinst),arm["command_sha256"])
        with self.assertRaises(ValueError):
            h.record_arm(self.p,"0"*64,"apply",arm,arm["command_sha256"])
        self.assertFalse((self.p/h.stage_file("apply","arm")).exists())

    def test_release_claim_is_exclusive_and_incomplete_blocks_progress(self):
        self.bind()
        arm,birth=self.begin("apply")
        with self.assertRaises(FileNotFoundError):
            h.record_release(self.p,self.e,"apply",{})
        claim=h.claim_release(self.p,self.e,"apply")
        with self.assertRaises(FileExistsError):
            h.claim_release(self.p,self.e,"apply")
        with self.assertRaises(ValueError):
            h.record_release(self.p,self.e,"apply",dict(claim,command_sha256="0"*64))
        with self.assertRaises(FileNotFoundError):
            h.claim_restart(self.p,self.e)
        self.assertTrue((self.p/h.stage_file("apply","release-claim")).exists())
        self.assertFalse((self.p/h.stage_file("apply","done")).exists())

    def test_consume_and_empty_group_are_both_required(self):
        self.bind()
        arm,birth=self.begin("apply")
        claim=h.claim_release(self.p,self.e,"apply")
        h.record_release(self.p,self.e,"apply",claim)
        expected=dict(release_sha256=g.digest(claim),birth_sha256=g.digest(birth),command_sha256=arm["command_sha256"])
        with self.assertRaises(ValueError):
            h.record_consume(self.p,self.e,"apply",dict(expected,birth_sha256="0"*64))
        with self.assertRaises(FileNotFoundError):
            h.finish_stage(self.p,self.e,"apply",arm["anchor"],0,"9"*64,terminal=self.terminal(arm))
        h.record_consume(self.p,self.e,"apply",expected)
        for group,exitcode in ((birth["witness"]["group"],0),(dict(arm["anchor"],inode=3),0),
                               (arm["anchor"],1),(arm["anchor"],False)):
            with self.assertRaises(ValueError):
                h.finish_stage(self.p,self.e,"apply",group,exitcode,"9"*64)
        with self.assertRaisesRegex(ValueError,"TERMINAL_RECEIPT_BINDING"):
            h.finish_stage(self.p,self.e,"apply",arm["anchor"],0,"9"*64)
        terminal=self.terminal(arm)
        with self.assertRaises(ValueError):
            h.finish_stage(self.p,self.e,"apply",arm["anchor"],0,"9"*64,
                           terminal=dict(terminal,invocation_id="0"*32))
        wrong=dict(terminal["properties"],ExecMainCode="2")
        with self.assertRaisesRegex(ValueError,"TERMINAL_NOT_NATURAL_EXIT0"):
            h.finish_stage(self.p,self.e,"apply",arm["anchor"],0,"9"*64,terminal=dict(terminal,properties=wrong))
        h.finish_stage(self.p,self.e,"apply",arm["anchor"],0,"9"*64,terminal=terminal)
        with self.assertRaises(FileExistsError):
            h.finish_stage(self.p,self.e,"apply",arm["anchor"],0,"9"*64,terminal=self.terminal(arm))

    def test_prior_done_marker_cannot_substitute_for_receipt_chain(self):
        self.bind()
        self.run_stage("apply")
        done=self.p/h.stage_file("apply","done")
        raw=done.read_bytes()
        data=json.loads(raw)
        data["consume_sha256"]="0"*64
        done.write_bytes((json.dumps(data,sort_keys=True)+"\n").encode("ascii"))
        with self.assertRaises(ValueError):
            h.claim_restart(self.p,self.e)
        done.write_bytes(raw)
        (self.p/h.stage_file("apply","consume")).unlink()
        with self.assertRaises(FileNotFoundError):
            h.claim_restart(self.p,self.e)

    def test_native_process_loss_after_release_claim_never_replays(self):
        self.bind()
        self.begin("apply")
        proc=mp.get_context("spawn").Process(target=claim_then_die,args=(str(self.p),self.e))
        proc.start()
        try:
            proc.join(15)
            self.assertFalse(proc.is_alive())
            self.assertEqual(proc.exitcode,17)
            self.assertTrue((self.p/h.stage_file("apply","release-claim")).exists())
            self.assertFalse((self.p/h.stage_file("apply","release")).exists())
            with self.assertRaises(FileExistsError):
                h.claim_release(self.p,self.e,"apply")
            with self.assertRaises(FileNotFoundError):
                h.claim_restart(self.p,self.e)
        finally:
            if proc.is_alive():
                proc.kill()
                proc.join(5)
            proc.close()

    def test_recovery_seals_new_dispatch(self):
        self.bind()
        self.begin("apply")
        w.marker(self.p,"restore-attempt.json",{"fixture":True})
        with self.assertRaisesRegex(ValueError,"HOST_DISPATCH_SEALED"):
            h.claim_release(self.p,self.e,"apply")


if __name__=="__main__":
    unittest.main()
