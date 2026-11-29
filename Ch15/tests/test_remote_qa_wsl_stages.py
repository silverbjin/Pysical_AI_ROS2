"""WSL stage binding with fixture transport, never real service writes."""
import hashlib
import json
import pathlib
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"python"))
import remote_qa_wsl_stages as s
import remote_qa_recovery_journal as j
import remote_qa_runner as runner
import remote_qa_wsl_backend as b

def good(out=""):return dict(returncode=0,stdout=out,stderr="",timed_out=False,truncated=False)

class StageTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)
        self.install=self.root/"install";self.bundle=self.install/"bundle";self.bundle.mkdir(parents=True)
        self.digest="a"*64
        self.p=j.arm(self.root,"b"*32,self.digest)
        j.advance(self.p,"APPROVAL_CONSUMED");j.advance(self.p,"MUTATION_POSSIBLE")
        self.guest=self.p/"guest";self.guest.mkdir()
        self.base=dict(instance={"boot_id":"a","pid1_start_ticks":"10"},
            config=dict(fragment="unit",sha256="x",fragment_record={"sha256":"x"},dropins=[],links={"a":"b"},runtime_links={},unit_file_state="enabled"),
            protected={"hv_timesync_implicit":"Y"})
        self.inst={"boot_id":"a","pid1_start_ticks":"20"}
        self.disabled=dict(LoadState="loaded",ActiveState="inactive",SubState="dead",UnitFileState="disabled",MainPID="0")
        self.calls=[];self.allow=True
        self.mode="normal"
        self.run=self.p/"collector"/("c"*32)
        for obj,name,value in [(b,"check_bundle",self.bundle),(b,"read_snapshot",(self.digest,self.base)),
            (s.restore,"translate","/mnt/c/fixed"),(runner,"verify_collector_archive",(self.run,"d"*64))]:
            patcher=patch.object(obj,name,return_value=value);patcher.start();self.addCleanup(patcher.stop)
        self.stages=s.QualificationStages(self.install,self.p,"W","P",self.transport,lambda stage,record:self.allow)
    def write(self,path,value):
        path.write_text(json.dumps(value),encoding="ascii")
    def witness(self):
        return dict(verified=True,state=self.disabled,instance=self.inst,protected=self.base["protected"],
            config=dict(self.base["config"],links={},runtime_links={},unit_file_state="disabled"))
    def gate(self):
        def layer():
            return dict(duration_s=620,quality="COMPLETE",clocks={"realtime":{"events":[]}})
        phases={}
        for name in ("idle","docker"):
            keys=["windows","host"]+(["container","container_ros"] if name=="docker" else [])
            phases[name]={"pass":True,"reasons":[],"cross_layer":{"provisional_gate":{"result":"CANDIDATE_WITHIN_REVIEW_REQUIRED"},"layers":{key:layer() for key in keys}}}
        return dict(guest_stability_candidate=True,owner_environment_acceptance=False,phases=phases)
    def transport(self,args,timeout):
        self.calls.append((args,timeout))
        if args[1:]==["--terminate",b.DISTRO]:return good()
        if "/usr/bin/python3" in args:
            action=args[-2]
            if action=="apply":
                if self.mode=="timeout":return dict(returncode=None,stdout="",stderr="",timed_out=True,truncated=False)
                self.write(self.guest/"apply-attempt.json",dict(attempted=True,instance=self.base["instance"]))
                self.write(self.guest/"applied.json",self.disabled if self.mode!="bad_apply" else dict(self.disabled,MainPID="10"))
            elif action in ("verify","final"):
                witness=self.witness()
                if self.mode=="same_instance":witness["instance"]=self.base["instance"]
                if action=="final" and self.mode=="final_drift":witness["instance"]={"boot_id":"b","pid1_start_ticks":"30"}
                self.write(self.guest/(action+".json"),witness)
            elif action=="postflight":
                checks={k:dict(ok=True,result=v) for k,v in (
                    ("docker_image",{"digest":runner.IMAGE}),("no_active_containers",True),("cc","cc"),
                    ("python3","Python"),("bash","bash"),("timeout","timeout"),("service",self.disabled),("disk_free",1000))}
                self.write(self.guest/"guest-postflight.json",dict(ok=self.mode!="bad_postflight",instance=self.inst,checks=checks))
            else:self.fail("unexpected guest action")
            return good()
        if args[0]=="P":
            self.run.mkdir(parents=True)
            self.write(self.run/"status.json",dict(mode="qualification",requested_seconds=620,source_pin=b.PIN,result="COLLECTION_COMPLETE_REVIEW_REQUIRED"))
            return good()
        if args[0]==sys.executable:
            gate=self.gate()
            if self.mode=="bad_gate":gate["phases"]["docker"]["cross_layer"]["layers"]["host"]["duration_s"]=599
            self.write(self.p/"guest-gate.json",gate)
            return good()
        self.fail("unexpected command")
    def test_complete_fixed_sequence(self):
        self.assertTrue(self.stages.apply()["ok"])
        self.assertTrue(self.stages.restart()["new_instance"])
        v=self.stages.collect()
        self.assertEqual(v["idle_coverage_s"],620)
        self.assertEqual(v["load_coverage_s"],620)
        self.assertEqual(v["archive_sha256"],"d"*64)
        self.assertEqual(len(self.calls),7)
        self.assertEqual([timeout for _,timeout in self.calls],list(s.deadlines.STAGE_TIMEOUTS.values()))
        self.assertEqual(self.calls[1][0],["W","--terminate","Ubuntu-24.04"])
        self.assertEqual(self.calls[4][1],3300)
        self.assertIn("620",self.calls[4][0])
        self.assertEqual(len(list(self.p.glob("stage-*.done.json"))),7)
        with self.assertRaises(FileExistsError):self.stages.apply()
        self.assertEqual(len(self.calls),7)
    def test_qualification_deadline_contract_rejects_readonly_broker_and_fixture_caps(self):
        d=s.deadlines
        self.assertEqual(d.STAGE_TOTAL,4080)
        self.assertEqual(d.WORKER_TIMEOUT,4500)
        self.assertEqual(d.PHASE_SECONDS,620)
        self.assertLess(d.BROKER_SUBPROCESS_LIMIT,2*d.PHASE_SECONDS)
        self.assertLess(d.BROKER_TASK_LIMIT,2*d.PHASE_SECONDS)
        self.assertTrue(d.verify_budget(d.WORKER_TIMEOUT,d.RECOVERY_TIMEOUT,d.WORKER_TASK_LIMIT,d.RECOVERY_TASK_LIMIT))
        for caps in ((3000,180,3500,3600),(4080,300,5400,6000),(4500,299,5400,6000),
                     (4500,300,4800,6000),(4500,300,5400,5700),(True,300,5400,6000)):
            with self.subTest(caps=caps),self.assertRaises(ValueError):d.verify_budget(*caps)
        with self.assertRaisesRegex(ValueError,"STAGE_DEADLINE_CONTRACT"):
            self.stages.dispatch("apply",["unexpected"],119)
        with self.assertRaisesRegex(ValueError,"QUALIFICATION_GUEST_STAGE"):
            self.stages.guest_action("restore")
        self.assertEqual(self.calls,[])
        self.assertEqual(list(self.p.glob("stage-*.claim.json")),[])

    def test_missing_guard_or_apply_never_mutates(self):
        with self.assertRaisesRegex(ValueError,"APPLY_REQUIRED"):self.stages.restart()
        self.allow=False
        with self.assertRaisesRegex(ValueError,"INDEPENDENT_DISPATCH_GUARD"):self.stages.apply()
        self.assertEqual(self.calls,[])
    def test_timeout_prevents_retry_and_restart(self):
        self.mode="timeout"
        with self.assertRaisesRegex(RuntimeError,"STAGE_APPLY_FAILED"):self.stages.apply()
        with self.assertRaisesRegex(ValueError,"UNCERTAIN_PRIOR_DISPATCH"):self.stages.apply()
        with self.assertRaisesRegex(ValueError,"APPLY_REQUIRED"):self.stages.restart()
        self.assertEqual(len(self.calls),1)
    def test_same_instance_blocks_collect(self):
        self.mode="same_instance";self.stages.apply()
        with self.assertRaisesRegex(ValueError,"NEW_INSTANCE"):self.stages.restart()
        with self.assertRaisesRegex(ValueError,"POSTFLIGHT_REQUIRED"):self.stages.collect()
        self.assertEqual(len(self.calls),3)
    def test_gate_checks_actual_coverage_and_step(self):
        self.stages.apply();self.stages.restart();self.mode="bad_gate"
        with self.assertRaisesRegex(ValueError,"PHASE_COVERAGE"):self.stages.collect()
        gate=self.gate()
        gate["phases"]["idle"]["cross_layer"]["layers"]["host"]["clocks"]["realtime"]["events"]=[{"kind":"FORWARD"}]
        with self.assertRaisesRegex(ValueError,"CLOCK_STEP"):s.verify_full_gate(gate)
    def test_pwsh_uses_existing_alias_and_checks_version(self):
        pf=self.root/"pf";local=self.root/"local"
        path=s.resolve_collector_pwsh(pf,local,lambda a,t:good("7.7.0\n"))
        self.assertEqual(path,str(local/"Microsoft/WindowsApps/pwsh.exe"))
        with self.assertRaisesRegex(ValueError,"VERSION_DRIFT"):
            s.resolve_collector_pwsh(pf,local,lambda a,t:good("7.6.0"))

    def test_exit_zero_without_semantic_witness_blocks_next_stage(self):
        self.mode="bad_apply"
        with self.assertRaisesRegex(ValueError,"APPLY_WITNESS"):self.stages.apply()
        with self.assertRaisesRegex(ValueError,"APPLY_REQUIRED"):self.stages.restart()
        self.assertEqual(len(self.calls),1)

    def test_failed_postflight_cannot_dispatch_collector(self):
        self.stages.apply();self.mode="bad_postflight"
        with self.assertRaisesRegex(ValueError,"POSTFLIGHT"):self.stages.restart()
        with self.assertRaisesRegex(ValueError,"POSTFLIGHT_REQUIRED"):self.stages.collect()
        self.assertEqual(len(self.calls),4)

    def test_actual_pinned_verifier_import_and_incomplete_evidence(self):
        source=os.environ.get("RQA_CANDIDATE_GIT")
        if not source:self.skipTest("immutable candidate checkout required")
        verifier=pathlib.Path(source)/"Ch15/python/guest_stability_verify.py"
        empty=self.root/"empty";empty.mkdir()
        for phase in ("idle","docker"):(empty/phase).mkdir()
        instance=self.root/"instance.json";self.write(instance,{"instance":self.inst})
        result=subprocess.run([sys.executable,"-E","-s","-B",str(verifier),str(empty),str(self.root/"gate.json"),str(instance)],capture_output=True,text=True,timeout=30)
        # Incomplete evidence must not pass; the real sibling import must work.
        self.assertNotEqual(result.returncode,0)
        self.assertNotIn("ModuleNotFoundError",result.stderr)
        self.assertNotIn("ImportError",result.stderr)

if __name__=="__main__":unittest.main()
