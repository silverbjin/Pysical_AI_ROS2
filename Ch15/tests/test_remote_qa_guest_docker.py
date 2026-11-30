"""Fixed Docker RPC contract and Guest durable write-ahead boundary tests."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"python"))
import remote_qa_guest_docker as d
import remote_qa_fixed_docker_transport as t
import remote_qa_guest_gate as g
import remote_qa_guest_ownership as o
import remote_qa_load_spec as s
import remote_qa_guest_launch as l
import remote_qa_container_contract as c
import test_remote_qa_container_receipts as rt

RID="a"*32
WSL=r"C:\Windows\System32\wsl.exe"


class FixedRpc(unittest.TestCase):
    def test_exact_operation_and_no_arbitrary_arguments(self):
        base={"request_id":RID,"engine":"fixture-engine","all":[],"active":[],"request":[],"legacy":[]}
        spec=s.build("b"*40,"c"*64,RID,1000,1000,base,"sha256:"+"d"*64)
        plan=l.fixed_plan("b"*40,"c"*64,RID,"docker",1000,1000,load_spec=spec)
        self.assertEqual(t.rpc_argv(WSL,plan,"e"*64,"create","plain")[-4:],["docker-operation","e"*64,"create","plain"])
        for op,role in (("exec","plain"),("remove","all"),("inspect","name"),("engine","ros"),("create",None)):
            with self.assertRaises(ValueError):t.rpc_argv(WSL,plan,"e"*64,op,role)
        with self.assertRaises(ValueError):d.read_argv(RID,"inspect","abc")
        with self.assertRaises(ValueError):d.read_argv(RID,"all","a"*64)


@unittest.skipUnless(sys.platform=="linux" and os.geteuid()==0,"root journal fixture")
class GuestJournal(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir="/run")
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)
        f=rt.ContainerReceiptTests("test_full_two_container_exact_id_lifecycle")
        f.setUp();self.addCleanup(f.doCleanups)
        self.f=f
        self.spec=s.build("b"*40,"c"*64,f.f.rid,1000,1000,f.base,f.spec["plans"]["plain"]["image_id"])
        self.state={};self.ops=[];self.fail=None;self.block=None;self.bad_image=False
        self.task=d.GuestDocker(self.path,self.spec,lambda op:op!=self.block,self.transport)

    def transport(self,argv,timeout):
        args=argv[len(o.DOCKER):]
        op=args[:2]
        if op==["info","--format"]:return self.spec["baseline"]["engine"]+"\n"
        if op==["image","inspect"]:
            return json.dumps([{"Id":self.spec["plans"]["plain"]["image_id"],"RepoDigests":[] if self.bad_image else [c.IMAGE]}])
        if op==["container","ls"]:
            ids=[self.f.ids[r] for r in self.state]
            if "--all" not in args:ids=[self.f.ids[r] for r,v in self.state.items() if v=="running"]
            elif "--filter" not in args:ids+=self.f.base["all"]
            return "".join(x+"\n" for x in sorted(ids))
        if op==["container","create"]:
            role=args[-2];self.ops.append(("create",role))
            self.assertTrue((self.path/self.task._name(role,"create-claim")).exists())
            self.state[role]="created"
            if self.fail=="create":raise RuntimeError("fixture lost response")
            return self.f.ids[role]+"\n"
        role=next(r for r,cid in self.f.ids.items() if cid==args[-1])
        if op==["container","inspect"]:
            obj=self.f.inspect(role,self.state[role])
            for mount in obj["Mounts"]:
                mount["Source"]=self.spec["plans"][role]["diag" if mount["Destination"]=="/diag" else "output"]
            return json.dumps([obj])
        if op==["container","start"]:
            self.ops.append(("start",role));self.assertTrue((self.path/self.task._name(role,"start-claim")).exists())
            self.state[role]="running"
            if self.fail=="start":raise RuntimeError("fixture lost response")
            return self.f.ids[role]+"\n"
        if op==["container","rm"]:
            self.ops.append(("remove",role));self.assertTrue((self.path/self.task._name(role,"remove-claim")).exists())
            del self.state[role]
            return self.f.ids[role]+"\n"
        raise AssertionError(args)

    def test_two_journaled_containers_natural_exit_only(self):
        self.task.preflight()
        self.task.operation("create","plain")
        with self.assertRaisesRegex(ValueError,"GUEST_DOCKER_START_ORDER"):self.task.operation("start","plain")
        self.task.operation("create","ros")
        for role in c.ROLES:self.task.operation("start",role)
        self.state["plain"]="exited"
        with self.assertRaisesRegex(ValueError,"GUEST_DOCKER_REMOVE_ORDER"):self.task.operation("remove","plain")
        self.state["ros"]="exited"
        for role in c.ROLES:self.task.operation("remove",role)
        self.assertEqual(self.task.census(),self.spec["baseline"])
        self.assertEqual(len(self.ops),6)

    def test_uncertain_response_never_dispatches_again(self):
        self.task.preflight();self.fail="create"
        with self.assertRaisesRegex(RuntimeError,"lost response"):self.task.operation("create","plain")
        self.fail=None
        for op,role in (("create","plain"),("create","ros"),("start","plain"),("remove","plain")):
            with self.assertRaisesRegex(ValueError,"GUEST_DOCKER_UNCERTAIN_OPERATION"):self.task.operation(op,role)
        self.assertEqual(self.ops,[("create","plain")])

    def test_pinned_image_and_guard_fail_before_mutation(self):
        self.bad_image=True
        with self.assertRaisesRegex(ValueError,"PINNED_IMAGE_DRIFT"):self.task.preflight()
        self.bad_image=False;self.task.preflight();self.block="create"
        with self.assertRaisesRegex(ValueError,"GUEST_DOCKER_GUARD"):self.task.operation("create","plain")
        self.assertFalse(self.ops)
        self.assertTrue((self.path/self.task._name("plain","create-claim")).exists())


if __name__=="__main__":
    unittest.main()
