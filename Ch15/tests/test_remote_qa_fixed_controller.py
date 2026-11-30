"""Fixed host orchestration, native fixtures and actual argv round trip.

No real WSL launch, service mutation, or remote Broker dispatch.
"""
import json
import os
import time
from unittest.mock import patch
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"python"))
import remote_qa_fixed_controller as c
import remote_qa_guest_launch as l
import remote_qa_guest_gate as g
import remote_qa_host_stage_gate as h
import remote_qa_recovery_journal as j
import remote_qa_windows_capture as capture
from test_remote_qa_windows_capture import fixture_anchor
from test_remote_qa_host_stage_gate import HostStageGate as StageFixture

WSL=r"C:\Windows\System32\wsl.exe"


def response(obj):
    return {"returncode":0,"timed_out":False,"truncated":False,
            "stdout":g.canonical(obj).decode("ascii"),"stderr":""}


class FixedControllerTest(unittest.TestCase):
    def setUp(self):
        f=StageFixture("test_full_order_and_distinct_restart_instance")
        f.setUp()
        self.addCleanup(f.doCleanups)
        self.f=f
        self.plans={stage:l.fixed_plan(f.execution["production_pin"],"d"*64,f.rid,stage,1000,1000)
                    for stage in l.LAUNCH_STAGES}
        for stage,plan in self.plans.items():
            f.execution["stage_command_sha256"][stage]=l.command_hash(plan)
        f.e=g.digest(f.execution)
        f.bind()
        self.calls=[]
        self.polls={}
        self.block=None
        self.fail=None
        self.drift=None
        self.c=c.FixedController(f.p,f.e,WSL,self.transport,self.guard)

    def guard(self,plan,op,record):
        return op!=self.block and record["phase"]=="MUTATION_POSSIBLE"

    def transport(self,argv,timeout):
        self.assertTrue(1<=timeout<=30)
        if argv[9].endswith("/remote_qa_clock_anchor.py"):
            self.assertEqual(argv,capture.anchor_argv(WSL,self.f.execution["production_pin"],"d"*64,self.f.rid))
            obj=fixture_anchor();obj["instance"]=self.f.newinst
            return response(obj)
        self.assertEqual(argv[:10],[WSL,"--distribution","Ubuntu-24.04","--user","root","--exec",
                                    "/usr/bin/python3","-I","-B",
                                    "/opt/ch15-rqa/"+self.f.execution["production_pin"]+"/python/remote_qa_guest_control.py"])
        stage=argv[13];op=argv[16];args=argv[17:]
        plan=self.plans[stage]
        self.assertEqual(argv,c.controller_argv(WSL,plan,op,args))
        self.calls.append((stage,op))
        if op in c.ONCE:
            self.assertTrue((self.f.p/self.c._name(stage,op,"claim")).is_file())
        arm=self.f.arm(stage,None if stage=="apply" else self.f.newinst)
        birth=self.f.birth(arm);asha=g.digest(arm);bsha=g.digest(birth)
        release={"arm_sha256":asha,"birth_sha256":bsha,"command_sha256":arm["command_sha256"]}
        consume={"release_sha256":g.digest(release),"birth_sha256":bsha,"command_sha256":arm["command_sha256"]}
        if op=="anchor":
            name="ch15rqa"+self.f.rid+"-anchor.service"
            obj={"claim":{"request_id":self.f.rid,"instance":arm["anchor"]["instance"],"unit":name},
                 "properties":{"Id":name,"ActiveState":"active","SubState":"exited","Type":"oneshot",
                     "RemainAfterExit":"yes","Result":"success","Slice":"ch15rqa"+self.f.rid+".slice","MainPID":"0"},
                 "group":arm["anchor"]}
        elif op=="prepare":
            self.assertEqual(args,[self.f.base,self.f.e])
            obj=arm
        elif op=="start":
            obj={"arm_sha256":asha,"command_sha256":l.command_hash(plan),
                 "argv_sha256":g.digest(l.service_argv(plan,asha))}
        elif op=="birth":
            obj=birth
        elif op=="release":
            self.assertEqual(h.read(self.f.p,h.stage_file(stage,"release-claim")),release)
            self.assertEqual(args,[asha,bsha])
            obj=release
        elif op=="progress":
            self.polls[stage]=self.polls.get(stage,0)+1
            n=self.polls[stage]
            if n==1:obj={"state":"WAIT_CONSUME","consume":None,"terminal":None}
            elif n==2:obj={"state":"RUNNING","consume":consume,"terminal":None}
            else:
                obj={"state":"EXITED","consume":consume,"terminal":self.f.terminal(arm)}
                if self.drift=="terminal":obj["terminal"]["invocation_id"]="0"*32
        else:raise AssertionError(op)
        if self.fail==op:
            return {"returncode":None,"timed_out":True,"truncated":False,"stdout":"","stderr":""}
        return response(obj)

    def test_full_transaction_stages_with_restart_receipt(self):
        self.c.anchor(self.plans["apply"])
        done=self.c.run_stage(self.plans["apply"])
        self.assertEqual(done["terminal"]["exitcode"],0)
        self.assertEqual([op for stage,op in self.calls],["anchor","prepare","start","birth","release","progress","progress","progress"])
        h.claim_restart(self.f.p,self.f.e)
        h.finish_restart(self.f.p,self.f.e,self.f.newinst,"9"*64)
        self.c.anchor(self.plans["verify"])
        for stage in ("verify","postflight"):
            self.assertEqual(self.c.run_stage(self.plans[stage])["instance"],self.f.newinst)
        # Final is blocked until the separate 620s collectors complete.
        with self.assertRaises(FileNotFoundError):self.c.run_stage(self.plans["final"])
        self.assertEqual(j.read(self.f.p)["phase"],"MUTATION_POSSIBLE")

    def test_fixed_idle_short_capture_blocks_done_and_low_level_bypass(self):
        self.c.anchor(self.plans["apply"])
        self.c.run_stage(self.plans["apply"])
        h.claim_restart(self.f.p,self.f.e)
        h.finish_restart(self.f.p,self.f.e,self.f.newinst,"9"*64)
        self.c.anchor(self.plans["verify"])
        for stage in ("verify","postflight"):self.c.run_stage(self.plans[stage])
        with self.assertRaisesRegex(ValueError,"IDLE_CAPTURE_PATH_REQUIRED"):
            self.c.run_stage(self.plans["idle"])
        read=capture.windows_utc_reader() if os.name=="nt" else time.time_ns
        with patch.object(capture,"windows_utc_reader",return_value=read):
            with self.assertRaisesRegex(ValueError,"IDLE_WINDOWS_COVERAGE"):
                self.c.run_idle(self.plans["idle"])
        self.assertFalse((self.f.p/h.stage_file("idle","done")).exists())
        self.assertNotIn(("idle","seal-idle"),self.calls)
        self.assertTrue((self.f.p/"collector/idle/windows-capture.json").exists())
        arm=self.f.arm("idle",self.f.newinst)
        with self.assertRaises(FileNotFoundError):
            h.finish_stage(self.f.p,self.f.e,"idle",arm["anchor"],0,"9"*64,terminal=self.f.terminal(arm))
        with self.assertRaises(ValueError):self.c.run_idle(self.plans["idle"])

    def test_lost_release_response_never_retries(self):
        self.c.anchor(self.plans["apply"])
        self.fail="release"
        with self.assertRaisesRegex(RuntimeError,"CONTROL_RELEASE_FAILED"):
            self.c.run_stage(self.plans["apply"])
        self.assertTrue((self.f.p/h.stage_file("apply","release-claim")).exists())
        self.assertFalse((self.f.p/h.stage_file("apply","release")).exists())
        self.assertFalse((self.f.p/self.c._name("apply","release","result")).exists())
        self.fail=None
        with self.assertRaises(FileExistsError):self.c.run_stage(self.plans["apply"])
        self.assertEqual(self.calls.count(("apply","release")),1)
        with self.assertRaises(FileNotFoundError):h.claim_restart(self.f.p,self.f.e)

    def test_guard_and_wrong_terminal_block(self):
        self.c.anchor(self.plans["apply"])
        self.block="prepare"
        with self.assertRaisesRegex(ValueError,"CONTROL_INDEPENDENT_GUARD"):
            self.c.run_stage(self.plans["apply"])
        self.assertNotIn(("apply","prepare"),self.calls)
        self.block=None
        self.drift="terminal"
        with self.assertRaises(ValueError):self.c.run_stage(self.plans["apply"])
        self.assertFalse((self.f.p/h.stage_file("apply","done")).exists())

    def test_fixed_argv_rejects_drift_and_receipt_noncanonical(self):
        plan=self.plans["apply"]
        for path in ("wsl.exe",r"C:\other\wsl.exe",r"\\server\System32\wsl.exe",
                     r"C:\Windows\System32\..\System32\wsl.exe"):
            with self.assertRaises(ValueError):c.controller_argv(path,plan,"anchor",["new"])
        for op,args in (("exec",[]),("start",["; whoami"]),("prepare",["a"*64]),("anchor",["other"])):
            with self.assertRaises(ValueError):c.controller_argv(WSL,plan,op,args)
        for raw in ('{"a":1,"a":2}\n','{"a": 1}\n','{}','[]\n','{}\n\n'):
            with self.assertRaises(ValueError):c.decode_receipt(raw)
        self.assertEqual(c.decode_receipt('{"a":1}\n'),{"a":1})


if __name__=="__main__":
    unittest.main()
