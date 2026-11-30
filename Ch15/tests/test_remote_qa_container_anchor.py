"""Native exact-ID guest-clock anchor tests, no real Docker operations."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"python"))
import remote_qa_container_anchor as a
import remote_qa_container_contract as c
import remote_qa_guest_ownership as o
import test_remote_qa_container_receipts as rt
import test_remote_qa_concurrent_load as concurrent
import remote_qa_load_anchors as bound
import remote_qa_host_stage_gate as host


class AnchorTests(unittest.TestCase):
    def setUp(self):
        f=rt.ContainerReceiptTests("test_full_two_container_exact_id_lifecycle")
        f.setUp();self.addCleanup(f.doCleanups)
        self.f=f;self.role="plain";self.cid=f.ids[self.role]
        self.created={"plan":f.spec["plans"][self.role],"container_id":self.cid,"status":"created"}
        self.started={"start_sha256":"a"*64,"inspect_sha256":"b"*64,"container_id":self.cid,
                      "started_at":"2026-11-30T00:00:00.123456789Z"}
        self.inst=f.f.newinst;self.calls=[];self.drift=None

    def sample(self):
        return {"scope":"container_idle","sim_time":None,"monotonic_ns":100000,
                "reads":{k:{"m0":90000,"m1":90001,"value_ns":100001}
                         for k in ("realtime","boottime","monotonic_raw")}}

    def read(self,argv):
        self.calls.append(argv)
        args=argv[len(o.DOCKER):]
        if args[:2]==["info","--format"]:return self.f.engine+"\n"
        if args[:2]==["container","inspect"]:
            self.assertEqual(args[-1],self.cid)
            obj=self.f.inspect(self.role,"running")
            if self.drift=="start" and len(self.calls)>3:obj["State"]["StartedAt"]="2026-11-30T00:00:01Z"
            return json.dumps([obj])
        self.assertEqual(argv,a.anchor_argv(self.created,self.started))
        return json.dumps(self.sample())

    def observe(self):
        it=iter([1_000_000,2_000_000])
        return a.observe(self.created,self.started,self.read,lambda:self.inst,lambda:next(it))

    def test_fixed_anchor_identity_and_bracket(self):
        rec=self.observe()
        self.assertEqual(rec["qpc_before_ns"],1_000_000)
        self.assertEqual(rec["qpc_after_ns"],2_000_000)
        self.assertEqual(len(self.calls),5)
        self.assertEqual(self.calls[2][len(o.DOCKER):],
                         ["container","exec","--user","1000:1000",self.cid,"/usr/bin/python3","-I","-B","-c",a.ANCHOR_CODE])
        with self.assertRaises(ValueError):a.anchor_argv(dict(self.created,container_id=self.cid[:12]),self.started)
        with self.assertRaises(ValueError):a.validate_receipt(dict(rec,container_id="0"*64),self.created,self.started,self.inst)

    def test_restart_during_anchor_rejected(self):
        self.drift="start"
        with self.assertRaisesRegex(ValueError,"CONTAINER_ANCHOR_IDENTITY"):self.observe()

    def test_conservative_overlap_and_invalid_rtt(self):
        rec=self.observe()
        rows=[]
        for phase,base in (("before",1_000_000_000),("after",611_000_000_000)):
            for i in range(5):
                lo=base+i*1_000_000_000
                rtt=100_000_000 if i==1 else 600_000_000
                rows.append({"phase":phase,"receipt":dict(rec,qpc_before_ns=lo,qpc_after_ns=lo+rtt)})
        one=a.select(rows,self.created,self.started,self.inst)
        self.assertEqual(one["duration_lower_ns"],609_900_000_000)
        self.assertEqual(len(a.analyzer_rows(rows,self.created,self.started,self.inst)),10)
        other=dict(one,lower_start_ns=one["lower_start_ns"]+20_000_000_000)
        self.assertFalse(a.common_window(one,other)["coverage_candidate"])
        self.assertTrue(a.common_window(one,one)["coverage_candidate"])
        slow=[{"phase":r["phase"],"receipt":dict(r["receipt"],qpc_after_ns=r["receipt"]["qpc_before_ns"]+600_000_000)} for r in rows]
        with self.assertRaisesRegex(ValueError,"CONTAINER_ANCHOR_RTT"):a.select(slow,self.created,self.started,self.inst)


class DurableAnchorTests(unittest.TestCase):
    def setUp(self):
        self.f=concurrent.ConcurrentLoadTests("test_both_running_and_natural_exit_before_cleanup")
        self.f.setUp();self.addCleanup(self.f.doCleanups)
        self.task=self.f.task
        self.task.start_both()
        self.tick=1_000_000_000
        self.fail=False
        self.anchor=bound.LoadAnchors(self.task,self.observe)

    def observe(self,created,started):
        p=created["plan"]
        if self.fail:raise RuntimeError("fixture lost read")
        self.tick+=100_000_000
        t=self.tick
        return {"scope":"RQA_GUEST_CONTAINER_ANCHOR_V1","request_id":p["request_id"],
                "role":p["role"],"engine":p["engine"],"container_id":created["container_id"],
                "started_at":started["started_at"],"instance":self.f.f.f.newinst,
                "qpc_before_ns":t,"qpc_after_ns":t+10_000_000,
                "guest":{"scope":"container_idle","sim_time":None,"monotonic_ns":t+100,
                         "reads":{k:{"m0":t+1,"m1":t+2,"value_ns":t+1}
                                  for k in ("realtime","monotonic_raw","boottime")}},"error":None}

    def test_full_synthetic_common_window_seals(self):
        with self.assertRaises(FileNotFoundError):self.anchor.capture("after")
        self.anchor.capture("before")
        with self.assertRaises(FileExistsError):self.anchor.capture("before")
        self.tick+=610_000_000_000
        self.anchor.capture("after")
        result=self.anchor.seal()
        self.assertTrue(result["common"]["coverage_candidate"])
        self.assertFalse(result["owner_environment_acceptance"])
        self.assertEqual(host.read(self.task.p,bound.SEAL),result)
        with self.assertRaises(FileExistsError):self.anchor.seal()

    def test_short_window_and_uncertain_read_fail_closed(self):
        self.anchor.capture("before")
        self.fail=True
        with self.assertRaisesRegex(RuntimeError,"fixture lost read"):self.anchor.capture("after")
        self.assertFalse((self.task.p/bound.SEAL).exists())
        self.fail=False
        with self.assertRaises(FileExistsError):self.anchor.capture("after")
        with self.assertRaises(FileNotFoundError):self.anchor.seal()

    def test_two_independent_spans_without_common_600s_rejected(self):
        self.anchor.capture("before")
        self.tick+=10_000_000_000
        self.anchor.capture("after")
        with self.assertRaisesRegex(ValueError,"ANCHOR_COMMON_WINDOW_SHORT"):self.anchor.seal()
        self.assertFalse((self.task.p/bound.SEAL).exists())


if __name__=="__main__":
    unittest.main()
