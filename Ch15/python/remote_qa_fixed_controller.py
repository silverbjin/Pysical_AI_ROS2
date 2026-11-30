"""Fixed Windows-to-Guest controller and durable host orchestration candidate.

No executable CLI, installer, or remote Broker operation. A trusted local
worker must hold its native lease/job and have independent recovery armed.
The injected transport and guard are trusted local interfaces, not remote
data. Actual production dispatch remains unreleased until the bootstrap,
independent recovery and request-owned collectors are qualified.
"""
import json
import math
import ntpath
import os
import re
from pathlib import Path
import time

import remote_qa_guest_launch as launch
import remote_qa_guest_gate as gate
import remote_qa_guest_service as service
import remote_qa_guest_ownership as ownership
import remote_qa_host_stage_gate as host
import remote_qa_recovery_journal as journal
import remote_qa_watchdog as watchdog
import remote_qa_restore_adapter as restore

OPS={"anchor":1,"prepare":2,"start":1,"birth":1,"release":2,"progress":1,"seal-idle":1,"idle-chunk":4}
ONCE=set(OPS)-{"progress","idle-chunk"}


def validate_wsl(wsl):
    if (not isinstance(wsl,str) or not ntpath.isabs(wsl)
            or not re.fullmatch(r"[A-Za-z]:",ntpath.splitdrive(wsl)[0])
            or any(ord(ch)<32 for ch in wsl)
            or ntpath.normpath(wsl)!=wsl
            or ntpath.basename(wsl).lower()!="wsl.exe"
            or ntpath.basename(ntpath.dirname(wsl)).lower()!="system32"):
        raise ValueError("FIXED_WSL_PATH")
    return wsl


def controller_argv(wsl,plan,op,args):
    validate_wsl(wsl)
    launch.command_hash(plan)
    if op not in OPS or type(args) not in (tuple,list) or len(args)!=OPS[op]:
        raise ValueError("FIXED_CONTROL_OPERATION")
    if op=="anchor":
        if list(args)!=["new"] or plan["stage"] not in ("apply","verify"):
            raise ValueError("FIXED_ANCHOR_OPERATION")
    else:
        if op in ("seal-idle","idle-chunk") and plan["stage"]!="idle":
            raise ValueError("FIXED_EXPORT_STAGE")
        hashes=args[:3] if op=="idle-chunk" else args
        for arg in hashes:
            host.hexfield(arg,64)
        if op=="idle-chunk" and (not isinstance(args[3],str) or not re.fullmatch(r"0|[1-9][0-9]{0,7}",args[3]) or int(args[3])>=32*1024*1024 or int(args[3])%(384*1024)):
            raise ValueError("FIXED_EXPORT_OFFSET")
    pin=plan["source_pin"]
    return [wsl,"--distribution","Ubuntu-24.04","--user","root","--exec",
            "/usr/bin/python3","-I","-B","/opt/ch15-rqa/"+pin+"/python/remote_qa_guest_control.py",
            pin,plan["manifest_sha256"],plan["request_id"],plan["stage"],
            str(plan["uid"]),str(plan["gid"]),op,*args]


def windows_wsl():
    if os.name!="nt":
        raise ValueError("WINDOWS_REQUIRED")
    # The protected installer must additionally establish native ACL trust.
    system=journal.safe_dir(Path(os.environ["SystemRoot"])/"System32")
    return str(journal.plain(system/"wsl.exe"))


def decode_receipt(raw,limit=gate.MAX_RECORD):
    if not isinstance(raw,str) or len(raw)>limit:
        raise ValueError("CONTROL_RECEIPT_SIZE")
    obj=json.loads(raw,object_pairs_hook=gate.unique_pairs)
    if not isinstance(obj,dict) or raw!=gate.canonical(obj).decode("ascii"):
        raise ValueError("CONTROL_RECEIPT_CANONICAL")
    return obj


def anchor_receipt(rid,instance,rec):
    expected_name="ch15rqa"+rid+"-anchor.service"
    props={"Id":expected_name,"ActiveState":"active","SubState":"exited","Type":"oneshot",
           "RemainAfterExit":"yes","Result":"success","Slice":ownership.group_name(rid),"MainPID":"0"}
    if (not isinstance(rec,dict) or set(rec)!={"claim","properties","group"}
            or rec["claim"]!={"request_id":rid,"instance":instance,"unit":expected_name}
            or rec["properties"]!=props):
        raise ValueError("HOST_ANCHOR_RECEIPT")
    group=rec["group"]
    if (not isinstance(group,dict) or group.get("instance")!=instance or group.get("request_id")!=rid
            or not ownership.group_empty(dict(group,populated=1),group)):
        raise ValueError("HOST_ANCHOR_GROUP")
    return group


class FixedController:
    """One worker, no mutating command retries. Guard is required on each call.

    It must establish a live independent recovery task, protected source/ACL,
    fresh approved workload scope and Windows/Guest ownership. This module
    cannot establish those by trusting an arbitrary boolean from remote JSON.
    """

    def __init__(self,p,execution_sha,wsl,transport,guard):
        self.p=journal.safe_dir(p)
        self.execution_sha=host.hexfield(execution_sha,64)
        if not callable(transport) or not callable(guard):
            raise ValueError("LOCAL_GUARD_REQUIRED")
        self.wsl=wsl;self.transport=transport;self.guard=guard

    def _state(self,plan,stage):
        sha=launch.command_hash(plan)
        if stage!=plan["stage"]:
            raise ValueError("CONTROL_STAGE_DRIFT")
        r=journal._read_unlocked(self.p)
        e=host._bound(self.p,r,self.execution_sha)
        prior=host._prior(self.p,r,e,stage)
        if (plan["request_id"]!=r["request_id"] or plan["source_pin"]!=e["production_pin"]
                or sha!=e["stage_command_sha256"][stage]):
            raise ValueError("CONTROL_APPROVAL_DRIFT")
        if os.path.lexists(self.p/host.stage_file(stage,"done")):
            raise ValueError("CONTROL_STAGE_COMPLETE")
        return r,e,prior

    def _check(self,plan,op):
        with journal.locked(self.p):
            r,e,prior=self._state(plan,plan["stage"])
        if self.guard(plan,op,dict(r)) is not True:
            raise ValueError("CONTROL_INDEPENDENT_GUARD")
        return r,e,prior

    def _name(self,stage,op,kind):
        return "host-control-"+stage+"-"+op+"."+kind+".json"

    def _call(self,plan,op,args,deadline):
        argv=controller_argv(self.wsl,plan,op,args)
        r,_,_=self._check(plan,op)
        # Never begin a new transport call after the shared stage deadline.
        remaining=deadline-time.monotonic()
        if remaining<1:
            raise TimeoutError("CONTROL_STAGE_DEADLINE")
        timeout=min(30,math.floor(remaining))
        claim={"request_id":r["request_id"],"execution_sha256":self.execution_sha,
               "stage":plan["stage"],"operation":op,"argv_sha256":gate.digest(argv),"timeout_cap_s":timeout}
        if op in ONCE:
            with journal.locked(self.p):
                self._state(plan,plan["stage"])
                watchdog.marker(self.p,self._name(plan["stage"],op,"claim"),claim)
        # Recheck after the write-ahead claim. An expired guard leaves HOLD.
        self._check(plan,op)
        if time.monotonic()+timeout>deadline:
            timeout=math.floor(deadline-time.monotonic())
            if timeout<1:
                raise TimeoutError("CONTROL_STAGE_DEADLINE")
        raw=restore.checked_transport(self.transport,argv,timeout,"CONTROL_"+op.upper()+"_FAILED")
        if time.monotonic()>=deadline:
            raise TimeoutError("CONTROL_STAGE_DEADLINE")
        obj=decode_receipt(raw,600000 if op=="idle-chunk" else gate.MAX_RECORD)
        if op in ONCE:
            with journal.locked(self.p):
                self._state(plan,plan["stage"])
                watchdog.marker(self.p,self._name(plan["stage"],op,"result"),{"claim":claim,"receipt":obj})
        return obj

    def anchor(self,plan):
        if plan["stage"] not in ("apply","verify"):
            raise ValueError("CONTROL_ANCHOR_STAGE")
        _,e,prior=self._check(plan,"anchor")
        expected=prior["instance"] if prior else e["initial_instance"]
        rec=self._call(plan,"anchor",["new"],time.monotonic()+30)
        anchor_receipt(plan["request_id"],expected,rec)
        return rec

    def _anchor(self,plan,r,e,prior):
        stage="apply" if plan["stage"]=="apply" else "verify"
        result=host.read(self.p,self._name(stage,"anchor","result"))
        claim=host.read(self.p,self._name(stage,"anchor","claim"))
        if result.get("claim")!=claim or claim.get("execution_sha256")!=self.execution_sha:
            raise ValueError("HOST_ANCHOR_HISTORY")
        expected=prior["instance"] if prior else e["initial_instance"]
        return anchor_receipt(r["request_id"],expected,result["receipt"])

    def run_stage(self,plan):
        """Fixed transaction only; idle requires the complete capture path."""
        if plan["stage"]=="idle":
            raise ValueError("IDLE_CAPTURE_PATH_REQUIRED")
        if plan["stage"]=="docker":
            raise ValueError("LOAD_CAPTURE_PATH_REQUIRED")
        return self._run_stage(plan,time.monotonic()+plan["timeout_s"])

    def run_idle(self,plan):
        """One fixed private phase; actual Windows and Guest evidence required."""
        if plan["stage"]!="idle":raise ValueError("IDLE_STAGE_REQUIRED")
        import remote_qa_windows_capture as capture
        r,e,prior=self._check(plan,"prepare")
        self._anchor(plan,r,e,prior)
        root=self.p/"collector"
        if not os.path.lexists(root):root.mkdir(exist_ok=False)
        root=journal.safe_dir(root)
        if any(root.iterdir()):raise ValueError("COLLECTOR_ALREADY_ATTEMPTED")
        phase=root/"idle";phase.mkdir(exist_ok=False)
        deadline=time.monotonic()+plan["timeout_s"]
        def guard():
            self._check(plan,"clock-anchor")
            return True
        window=capture.WindowsPhaseCapture(phase,r["request_id"],prior["instance"],
                lambda:capture.fixed_anchor(self.wsl,plan["source_pin"],plan["manifest_sha256"],r["request_id"],self.transport),guard)
        try:
            window.start()
            return self._run_stage(plan,deadline,window)
        finally:
            if window.window.thread is not None and window.window.thread.is_alive():window.abort()

    def _run_stage(self,plan,deadline,window=None):
        stage=plan["stage"]
        if stage=="docker":raise ValueError("LOAD_CAPTURE_PATH_REQUIRED")
        if (stage=="idle")!=(window is not None):raise ValueError("IDLE_CAPTURE_PATH_REQUIRED")
        r,e,prior=self._check(plan,"prepare")
        anchor=self._anchor(plan,r,e,prior)
        # One total stage deadline including capture, launch, poll and export.
        def call(op,args):
            if window is not None:window.assert_live()
            return self._call(plan,op,args,deadline)
        arm=call("prepare",[r["baseline_sha256"],self.execution_sha])
        if arm.get("anchor")!=anchor:
            raise ValueError("CONTROL_ANCHOR_CHANGED")
        arm_sha=host.record_arm(self.p,self.execution_sha,stage,arm,launch.command_hash(plan))
        started=call("start",[arm_sha])
        expected={"arm_sha256":arm_sha,"command_sha256":launch.command_hash(plan),
                  "argv_sha256":gate.digest(launch.service_argv(plan,arm_sha))}
        if started!=expected:
            raise ValueError("CONTROL_START_RECEIPT")
        birth=call("birth",[arm_sha])
        birth_sha=host.record_birth(self.p,self.execution_sha,stage,birth)
        claim=host.claim_release(self.p,self.execution_sha,stage)
        receipt=call("release",[arm_sha,birth_sha])
        if receipt!=claim:
            raise ValueError("CONTROL_RELEASE_RECEIPT")
        host.record_release(self.p,self.execution_sha,stage,receipt)
        consumed=None
        while True:
            p=call("progress",[arm_sha])
            if set(p)!={"state","consume","terminal"} or p["state"] not in ("WAIT_CONSUME","RUNNING","EXITED"):
                raise ValueError("CONTROL_PROGRESS_SCHEMA")
            if p["state"]=="WAIT_CONSUME":
                if consumed is not None or p["consume"] is not None or p["terminal"] is not None:
                    raise ValueError("CONTROL_PROGRESS_REGRESSION")
            else:
                if not isinstance(p["consume"],dict):
                    raise ValueError("CONTROL_CONSUME_REQUIRED")
                if consumed is None:
                    host.record_consume(self.p,self.execution_sha,stage,p["consume"])
                    consumed=p["consume"]
                elif p["consume"]!=consumed:
                    raise ValueError("CONTROL_CONSUME_DRIFT")
                if p["state"]=="EXITED":
                    terminal=service.validate_completion(birth["witness"],p["terminal"])
                    self._check(plan,"terminal")
                    evidence_sha=gate.digest(terminal)
                    if stage=="idle":
                        import remote_qa_idle_transfer as transfer
                        windows=window.finish()
                        if windows.get("coverage_candidate") is not True:
                            raise ValueError("IDLE_WINDOWS_COVERAGE")
                        transferred=transfer.transfer(self.p/"collector/idle",plan,arm_sha,terminal,
                                     lambda op,args:self._call(plan,op,args,deadline))
                        evidence=transfer.seal_host_evidence(self.p,plan,arm_sha,terminal,windows,transferred)
                        evidence_sha=gate.digest(evidence)
                        self._check(plan,"terminal")
                    if time.monotonic()>=deadline:raise TimeoutError("CONTROL_STAGE_DEADLINE")
                    return host.finish_stage(self.p,self.execution_sha,stage,terminal["group"],0,
                                             evidence_sha,terminal=terminal)
                if p["terminal"] is not None:
                    raise ValueError("CONTROL_PROGRESS_SCHEMA")
            left=deadline-time.monotonic()
            if left<1:
                raise TimeoutError("CONTROL_STAGE_DEADLINE")
            time.sleep(min(.25,left))
