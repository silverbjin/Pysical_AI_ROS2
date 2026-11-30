"""Native concurrent lifecycle coordinator regression; no real daemon writes."""
import json
from pathlib import Path
import sys
import time
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"python"))
import remote_qa_concurrent_load as load
import remote_qa_container_contract as c
import remote_qa_container_receipts as receipts
import remote_qa_guest_ownership as o
import test_remote_qa_container_receipts as rt


class ConcurrentLoadTests(unittest.TestCase):
    def setUp(self):
        self.f=rt.ContainerReceiptTests("test_full_two_container_exact_id_lifecycle")
        self.f.setUp();self.addCleanup(self.f.doCleanups)
        self.state={};self.ops=[];self.fail=None;self.block=None;self.extra=False
        self.task=load.ConcurrentLoad(self.f.p,self.f.e,self.f.spec,self.transport,
                                      lambda op,r:op!=self.block,time.monotonic()+60)

    def transport(self,argv,timeout):
        self.assertEqual(tuple(argv[:len(o.DOCKER)]),o.DOCKER)
        args=argv[len(o.DOCKER):];op=args[:2]
        if op==["info","--format"]:return self.f.engine+"\n"
        if op==["container","ls"]:
            ids=[self.f.ids[r] for r in self.state]
            if "--all" not in args:ids=[self.f.ids[r] for r,v in self.state.items() if v=="running"]
            elif "--filter" not in args:ids+=self.f.base["all"]+(["9"*64] if self.extra else [])
            return "".join(x+"\n" for x in sorted(ids))
        if op==["container","create"]:
            role=args[-2];self.ops.append(("create",role))
            self.assertTrue((self.f.p/receipts.filename(role,"create-claim")).exists())
            self.state[role]="created"
            if self.fail==("create",role):raise RuntimeError("lost create response")
            return self.f.ids[role]+"\n"
        role=next(r for r,cid in self.f.ids.items() if cid==args[-1])
        if op==["container","inspect"]:
            return json.dumps([self.f.inspect(role,self.state[role])])
        if op==["container","start"]:
            self.ops.append(("start",role));self.assertTrue((self.f.p/receipts.filename(role,"start-claim")).exists())
            self.assertNotIn("--attach",args)
            self.state[role]="running"
            if self.fail==("start",role):raise RuntimeError("lost start response")
            return self.f.ids[role]+"\n"
        if op==["container","rm"]:
            self.ops.append(("remove",role));self.assertTrue((self.f.p/receipts.filename(role,"remove-claim")).exists())
            del self.state[role]
            return self.f.ids[role]+"\n"
        raise AssertionError(args)

    def test_both_running_and_natural_exit_before_cleanup(self):
        witness=self.task.start_both()
        self.assertEqual(self.state,{"plain":"running","ros":"running"})
        self.assertEqual(witness["scope"],"RQA_DOCKER_CONCURRENT_START_ONLY")
        for role in c.ROLES:self.state[role]="exited"
        result=self.task.finish()
        self.assertEqual(result["census"],self.f.base)
        self.assertEqual(self.ops,[("create","plain"),("create","ros"),("start","plain"),("start","ros"),("remove","plain"),("remove","ros")])
        self.assertFalse(result["owner_environment_acceptance"])

    def test_staggered_natural_exit_does_not_race_census(self):
        self.task.create_both()
        self.assertEqual(self.state,{"plain":"created","ros":"created"})
        self.task.start_created()
        self.state["plain"]="exited"
        original=self.task.inspect
        census=self.task.census
        count=[0]
        def inspect(role):
            if role=="ros":
                count[0]+=1
                if count[0]>=2:self.state["ros"]="exited"
            return original(role)
        def stable_census():
            self.assertNotIn("running",self.state.values())
            return census()
        self.task.inspect=inspect
        self.task.census=stable_census
        self.assertEqual(self.task.finish()["census"],self.f.base)
        self.assertGreaterEqual(count[0],2)

    def test_lost_create_is_uncertain_no_retry_or_name_lookup(self):
        self.fail=("create","plain")
        with self.assertRaisesRegex(RuntimeError,"lost create"):self.task.start_both()
        self.assertTrue((self.f.p/receipts.filename("plain","create-claim")).exists())
        self.assertFalse((self.f.p/receipts.filename("plain","created")).exists())
        with self.assertRaises((ValueError,FileExistsError)):self.task.start_both()
        self.assertEqual(self.ops,[("create","plain")])

    def test_lost_start_does_not_start_other_or_cleanup(self):
        self.fail=("start","plain")
        with self.assertRaisesRegex(RuntimeError,"lost start"):self.task.start_both()
        self.assertEqual(self.state,{"plain":"running","ros":"created"})
        self.assertFalse((self.f.p/receipts.filename("plain","started")).exists())
        self.assertFalse((self.f.p/load.OVERLAP).exists())
        with self.assertRaises(FileNotFoundError):self.task.finish()
        self.assertEqual(self.ops,[("create","plain"),("create","ros"),("start","plain")])

    def test_unrelated_container_or_guard_blocks_mutation(self):
        self.extra=True
        with self.assertRaises(ValueError):self.task.start_both()
        self.assertFalse(self.ops)
        self.extra=False;self.block="create"
        with self.assertRaisesRegex(ValueError,"DOCKER_INDEPENDENT_GUARD"):self.task.start_both()
        self.assertFalse(self.ops)


if __name__=="__main__":
    unittest.main()
