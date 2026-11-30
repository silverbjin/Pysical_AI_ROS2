import pathlib
import sys
import unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"python"))
try:
    import remote_qa_qualification as q
except ModuleNotFoundError:
    q=None

class QualificationTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(q,"qualification guard missing")
        self.ready=dict(scope="OWNER_REMOTE_QA",runner_pin="e9ca48d2a83aabe2bdd185f90f565aeeba4fc3f4",
            candidate_pin="0816a5d116063fd0816c3de50d3a00a4fe0043cb",
            baseline_sha256="a"*64,inventory_sha256="b"*64,preflight_sha256="c"*64,
            protected_snapshot_verified=True,workload_census_verified=True,
            active_containers=0,unrelated_guest_workloads=0,watchdog_verified=True)
        self.approval=dict(scope="OWNER_REMOTE_QA",request_id="d"*32,
            runner_pin=self.ready["runner_pin"],candidate_pin=self.ready["candidate_pin"],
            baseline_sha256=self.ready["baseline_sha256"],
            operation="TIMESYNCD_DISABLE_TARGET_RESTART_RESTORE",used=False)
        self.trace=[]

    def step(self, name, **values):
        self.trace.append(name)
        return dict(ok=True,**values)
    def adapters(self):
        return {
            "arm":lambda:self.step("arm",independent=True),
            "consume_approval":lambda:self.step("consume_approval",durable=True),
            "recheck":lambda:self.step("recheck",baseline_sha256=self.ready["baseline_sha256"],active_containers=0,unrelated_guest_workloads=0),
            "apply":lambda:self.step("apply"),
            "restart":lambda:self.step("restart",target="Ubuntu-24.04",new_instance=True),
            "collect":lambda:self.step("collect",idle_coverage_s=620,load_coverage_s=620,step_count=0,full_gate_pass=True),
            "restore":lambda:self.step("restore",restoration="VERIFIED",protected_preserved=True),
            "disarm":lambda:self.step("disarm"),
        }

    def test_success_always_restores(self):
        result=q.run_protocol(self.ready,self.approval,self.adapters())
        self.assertEqual(self.trace,["arm","recheck","consume_approval","apply","restart","collect","restore","disarm"])
        self.assertEqual(result["decision"],"CANDIDATE_REVIEW_REQUIRED")
        self.assertFalse(result["owner_environment_acceptance"])
        self.assertFalse(result["main_merge_authorized"])

    def test_unapproved_active_or_mismatch_never_mutates(self):
        for field,value in (("active_containers",1),("watchdog_verified",False),("protected_snapshot_verified",False)):
            self.trace.clear()
            result=q.run_protocol(dict(self.ready,**{field:value}),self.approval,self.adapters())
            self.assertEqual(result["decision"],"HOLD")
            self.assertEqual(self.trace,[])
        for field,value in (("used",True),("baseline_sha256","e"*64),("operation","arbitrary")):
            self.trace.clear()
            result=q.run_protocol(self.ready,dict(self.approval,**{field:value}),self.adapters())
            self.assertEqual(result["decision"],"HOLD")
            self.assertEqual(self.trace,[])

    def test_failed_recheck_or_consume_no_apply(self):
        for name in ("recheck","consume_approval"):
            self.trace.clear()
            a=self.adapters()
            a[name]=lambda:dict(ok=False)
            result=q.run_protocol(self.ready,self.approval,a)
            self.assertEqual(result["decision"],"HOLD")
            self.assertNotIn("apply",self.trace)
            self.assertIn("disarm",self.trace)

    def test_apply_partial_failure_restores(self):
        a=self.adapters()
        def fail():
            self.trace.append("apply")
            raise RuntimeError("partial failure")
        a["apply"]=fail
        result=q.run_protocol(self.ready,self.approval,a)
        self.assertEqual(result["decision"],"HOLD")
        self.assertIn("restore",self.trace)
        self.assertNotIn("restart",self.trace)

    def test_restore_failure_keeps_watchdog(self):
        a=self.adapters()
        a["restore"]=lambda:dict(ok=False)
        result=q.run_protocol(self.ready,self.approval,a)
        self.assertEqual(result["decision"],"RECOVERY_REQUIRED")
        self.assertNotIn("disarm",self.trace)
        self.assertFalse(result["owner_environment_acceptance"])

    def test_short_or_bad_collection_cannot_pass(self):
        for changes in ({"idle_coverage_s":599},{"step_count":1},{"full_gate_pass":False}):
            self.trace.clear()
            a=self.adapters()
            def collect():
                v=dict(ok=True,idle_coverage_s=620,load_coverage_s=620,step_count=0,full_gate_pass=True)
                v.update(changes)
                return v
            a["collect"]=collect
            result=q.run_protocol(self.ready,self.approval,a)
            self.assertEqual(result["decision"],"HOLD")
            self.assertIn("restore",self.trace)

if __name__=="__main__":
    unittest.main()
