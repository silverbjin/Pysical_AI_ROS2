"""Fixed Docker RPC contract and Guest durable write-ahead boundary tests."""
import json
import os
from pathlib import Path
import sys
import tempfile
import time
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
import remote_qa_concurrent_load as load
import remote_qa_fixed_controller as controller
import remote_qa_host_stage_gate as h
import remote_qa_container_receipts as receipts
import remote_qa_load_barrier as barrier
import remote_qa_load_anchors as anchors
import clock_diag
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
        f.use_v2=True
        f.actual_instance=o.guest_instance()
        f.setUp();self.addCleanup(f.doCleanups)
        self.f=f
        self.spec=f.spec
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
            role=args[-3];self.ops.append(("create",role))
            self.assertTrue((self.path/self.task._name(role,"create-claim")).exists())
            self.state[role]="created"
            if self.fail=="create":raise RuntimeError("fixture lost response")
            return self.f.ids[role]+"\n"
        if op==["container","exec"]:
            self.assertIn(args[4],self.f.ids.values())
            return json.dumps(clock_diag.sample(scope="container_idle"))
        role=next(r for r,cid in self.f.ids.items() if cid==args[-1])
        if op==["container","inspect"]:
            obj=self.f.inspect(role,self.state[role])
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

    def test_host_and_guest_durable_journals_share_fixed_rpc(self):
        f=self.f
        plan=l.fixed_plan(self.spec["source_pin"],self.spec["manifest_sha256"],f.f.rid,
                          "docker",1000,1000,load_spec=self.spec)
        arm=f.f.arm("docker",f.f.newinst)
        asha=g.digest(arm)
        calls=[]
        def rpc(argv,timeout):
            op,role=argv[-2:]
            role=None if role=="none" else role
            self.assertEqual(argv,t.rpc_argv(WSL,plan,asha,op,role))
            if op in d.MUTATIONS:
                self.assertTrue((f.p/receipts.filename(role,op+"-claim")).exists())
            if op=="release-sampling":
                self.assertTrue((f.p/"host-docker-sampling-release.claim.json").exists())
            calls.append(op)
            result=self.task.operation(op,role)
            return {"returncode":0,"timed_out":False,"truncated":False,
                    "stdout":g.canonical({"spec_sha256":s.spec_hash(self.spec),"operation":op,
                                           "role":role,"result":result}).decode("ascii"),"stderr":""}
        ctrl=controller.FixedController(f.p,f.e,WSL,rpc,lambda *args:True)
        transport=t.FixedDockerTransport(ctrl,plan,asha,time.monotonic()+120)
        self.assertEqual(transport.preflight()["census"],self.spec["baseline"])
        with self.assertRaises(ValueError):transport(c.create_argv(self.spec["plans"]["plain"]),30)
        with self.assertRaises(ValueError):transport([*o.DOCKER,"container","rm","--force",f.ids["plain"]],30)
        task=load.ConcurrentLoad(f.p,f.e,self.spec,transport,lambda *args:True,time.monotonic()+120)
        ids=task.create_both()
        self.assertEqual(self.state,{"plain":"created","ros":"created"})
        self.assertEqual(set(ids),set(c.ROLES))
        task.start_created()
        shared=self.path/"shared";shared.mkdir(mode=0o755)
        outputs={role:self.path/role for role in barrier.ROLES}
        for role,out in outputs.items():out.mkdir(mode=0o700);os.chown(out,1000,1000)
        with patch.object(self.task,"_barrier_paths",return_value=(shared,outputs)):
            self.assertFalse(transport.sampling_ready()["ready"])
            capture=anchors.LoadAnchors(task,transport.observe)
            with self.assertRaises(FileNotFoundError):transport.release_sampling(capture)
            for role,out in outputs.items():
                path=out/barrier.READY
                path.write_bytes(barrier.canonical({"scope":"RQA_LOAD_READY_HINT_V1","request_id":self.spec["request_id"],
                    "role":role,"boot_id":barrier.boot_id(),"ready_ns":time.monotonic_ns()}))
                path.chmod(0o600);os.chown(path,1000,1000)
            self.assertTrue(transport.sampling_ready()["ready"])
            capture.capture("before")
            release=transport.release_sampling(capture)
            self.assertEqual(release["spec_sha256"],s.spec_hash(self.spec))
            self.assertEqual(barrier.read_record(shared/barrier.RELEASE,0,0,0o444),release)
            self.assertTrue((f.p/"host-docker-sampling-release.json").exists())
            self.assertTrue((self.path/"docker-sampling-release.json").exists())
            with self.assertRaises(ValueError):transport.release_sampling(capture)
        for role in c.ROLES:self.state[role]="exited"
        result=task.finish()
        self.assertEqual(result["census"],self.spec["baseline"])
        for role in c.ROLES:
            self.assertTrue((self.path/self.task._name(role,"removed")).exists())
            self.assertTrue((f.p/receipts.filename(role,"removed")).exists())
        self.assertEqual(calls.count("create"),2)
        self.assertEqual(calls.count("start"),2)
        self.assertEqual(calls.count("remove"),2)
        print("RQA_FIXED_DOCKER_DUAL_JOURNAL_PASS host=true guest_root=true daemon=fixture owner=false")
        print("RQA_FIXED_LOAD_BARRIER_RPC_PASS host_claim=true guest_claim=true before_anchors=true daemon=fixture owner=false")

    def test_pinned_image_and_guard_fail_before_mutation(self):
        self.bad_image=True
        with self.assertRaisesRegex(ValueError,"PINNED_IMAGE_DRIFT"):self.task.preflight()
        self.bad_image=False;self.task.preflight();self.block="create"
        with self.assertRaisesRegex(ValueError,"GUEST_DOCKER_GUARD"):self.task.operation("create","plain")
        self.assertFalse(self.ops)
        self.assertTrue((self.path/self.task._name("plain","create-claim")).exists())


if __name__=="__main__":
    unittest.main()
