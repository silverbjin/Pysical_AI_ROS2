"""Owner-approved fixed qualification stage adapter (not a released entrypoint).

The trusted supervisor must supply independent liveness, guest-child
quiescence and fresh workload approval witnesses. No Broker operation,
CLI, or arbitrary remote arguments are exposed. In particular a native
fixture supervisor is NOT sufficient authority to dispatch these stages.
"""
import hashlib
import math
import os
from pathlib import Path
import sys

import remote_qa_recovery_journal as journal
import remote_qa_restore_adapter as restore
import remote_qa_runner as runner
import remote_qa_watchdog as watchdog
import remote_qa_wsl_backend as backend
import remote_qa_deadlines as deadlines

def resolve_collector_pwsh(program_files,local_appdata,transport):
    # Same two paths as the successful installed Inventory/Preflight.
    # WindowsApps is an application execution alias, so do not reject it
    # merely because it is a reparse point. Require actual version execution.
    primary=Path(program_files)/"PowerShell/7/pwsh.exe"
    alias=Path(local_appdata)/"Microsoft/WindowsApps/pwsh.exe"
    path=primary if primary.exists() else alias
    version=restore.checked_transport(transport,[str(path),"-NoProfile","-NonInteractive",
        "-Command","$PSVersionTable.PSVersion.ToString()"],30,"POWERSHELL_VERSION_QUERY")
    if version.strip()!="7.7.0":
        raise ValueError("POWERSHELL_VERSION_DRIFT")
    return str(path)

def disabled(state):
    return isinstance(state,dict) and all(state.get(k)==v for k,v in {
        "LoadState":"loaded","ActiveState":"inactive","SubState":"dead",
        "UnitFileState":"disabled","MainPID":"0"}.items())

def check_disabled_snapshot(witness,base):
    if witness.get("verified") is not True or not disabled(witness.get("state")):
        raise ValueError("DISABLED_STATE_NOT_VERIFIED")
    if witness.get("instance")==base["instance"] or not isinstance(witness.get("instance"),dict):
        raise ValueError("NEW_INSTANCE_NOT_VERIFIED")
    inst=witness["instance"]
    if set(inst)!={"boot_id","pid1_start_ticks"} or not all(isinstance(x,str) and x for x in inst.values()):
        raise ValueError("INSTANCE_WITNESS")
    config=witness["config"]
    for k in ("fragment","sha256","fragment_record","dropins"):
        if config[k]!=base["config"][k]:raise ValueError("VENDOR_CONFIG_DRIFT")
    if config["links"] or config["runtime_links"] or config["unit_file_state"]!="disabled":
        raise ValueError("DISABLED_LINKS")
    if witness.get("protected")!=base["protected"]:raise ValueError("PROTECTED_DRIFT")
    return inst

def verify_full_gate(gate):
    if (gate.get("guest_stability_candidate") is not True or gate.get("owner_environment_acceptance") is not False
        or set(gate.get("phases",{}))!={"idle","docker"}):
        raise ValueError("FULL_GATE_NOT_PASS")
    out={}
    steps=0
    for phase in ("idle","docker"):
        v=gate["phases"][phase]
        if v.get("pass") is not True or v.get("reasons")!=[]:
            raise ValueError("PHASE_NOT_PASS")
        cross=v["cross_layer"]
        if cross["provisional_gate"]["result"]!="CANDIDATE_WITHIN_REVIEW_REQUIRED":
            raise ValueError("CROSS_LAYER_GATE")
        layers=cross["layers"]
        expected={"windows","host"} if phase=="idle" else {"windows","host","container","container_ros"}
        if not expected<=set(layers):raise ValueError("MISSING_LAYER")
        for name in expected:
            layer=layers[name]
            duration=layer["duration_s"]
            if type(duration) not in (int,float) or not math.isfinite(duration) or duration<600 or layer.get("quality")!="COMPLETE":
                raise ValueError("PHASE_COVERAGE")
            clocks=layer["clocks"]
            if not clocks:raise ValueError("MISSING_CLOCKS")
            for c in clocks.values():
                steps+=sum(e["kind"] in ("FORWARD","BACKWARD") for e in c["events"])
        out[phase+"_coverage_s"]=layers["host"]["duration_s"]
    if steps:raise ValueError("CLOCK_STEP")
    return dict(ok=True,idle_coverage_s=out["idle_coverage_s"],load_coverage_s=out["docker_coverage_s"],
        step_count=steps,full_gate_pass=True)

class QualificationStages:
    """Trusted local binding. Guard is not a remote request parameter.

    Each dispatch has a durable exclusive claim and completion witness.
    Any uncertain command blocks subsequent dispatch. No automatic retry.
    The guard must be implemented by an independently validated production
    supervisor; its boolean result alone is not a production safety proof.
    """
    def __init__(self,install,path,wsl,pwsh,transport,guard):
        self.install=journal.safe_dir(install);self.path=journal.safe_dir(path)
        self.wsl=wsl;self.pwsh=pwsh;self.transport=transport;self.guard=guard
        self.bundle=backend.check_bundle(self.install)
        self.guest=journal.safe_dir(self.path/"guest")
        self.digest,self.base=backend.read_snapshot(self.guest)
        self.source=restore.translate(wsl,self.bundle/backend.TRANSACTION,transport)
        self.out=restore.translate(wsl,self.guest,transport)
    def check(self,stage):
        r=journal.read(self.path)
        if r["phase"]!="MUTATION_POSSIBLE" or r["baseline_sha256"]!=self.digest:
            raise ValueError("MUTATION_JOURNAL")
        if backend.check_bundle(self.install)!=self.bundle or backend.read_snapshot(self.guest)[0]!=self.digest:
            raise ValueError("BASELINE_OR_SOURCE_DRIFT")
        # Must also check new workloads/owned descendants at the actual
        # dispatch boundary, not only when the approval was issued.
        if self.guard(stage,r) is not True:
            raise ValueError("INDEPENDENT_DISPATCH_GUARD")
        for claim in self.path.glob("stage-*.claim.json"):
            name=claim.name.removesuffix(".claim.json")
            if not (self.path/(name+".done.json")).is_file():
                raise ValueError("UNCERTAIN_PRIOR_DISPATCH")
        return r
    def dispatch(self,stage,args,timeout):
        if type(timeout) is not int or deadlines.STAGE_TIMEOUTS.get(stage)!=timeout:
            raise ValueError("STAGE_DEADLINE_CONTRACT")
        record=self.check(stage)
        claim={"request_id":record["request_id"],"baseline_sha256":self.digest,
            "stage":stage,"argv":args,"timeout_s":timeout}
        watchdog.marker(self.path,"stage-"+stage+".claim.json",claim)
        output=restore.checked_transport(self.transport,args,timeout,"STAGE_"+stage.upper()+"_FAILED")
        watchdog.marker(self.path,"stage-"+stage+".done.json",dict(claim,exit=0))
        return output
    def guest_action(self,stage):
        if stage not in ("apply","verify","postflight","final"):
            raise ValueError("QUALIFICATION_GUEST_STAGE")
        return self.dispatch(stage,backend.guest_argv(self.wsl,self.source,self.out,stage),deadlines.STAGE_TIMEOUTS[stage])
    def apply(self):
        self.guest_action("apply")
        attempt=restore.read_json(self.guest/"apply-attempt.json")
        if attempt!={"attempted":True,"instance":self.base["instance"]} or not disabled(restore.read_json(self.guest/"applied.json")):
            raise ValueError("APPLY_WITNESS")
        watchdog.marker(self.path,"apply-verified.json",{"baseline_sha256":self.digest})
        return {"ok":True}
    def restart(self):
        if not (self.path/"apply-verified.json").is_file() or not (self.path/"stage-apply.done.json").is_file() or not disabled(restore.read_json(self.guest/"applied.json")):
            raise ValueError("APPLY_REQUIRED")
        self.dispatch("terminate",backend.restart_argv(self.wsl),deadlines.STAGE_TIMEOUTS["terminate"])
        self.guest_action("verify")
        inst=check_disabled_snapshot(restore.read_json(self.guest/"verify.json"),self.base)
        self.guest_action("postflight")
        post=restore.read_json(self.guest/"guest-postflight.json")
        checks=post.get("checks",{})
        if (post.get("ok") is not True or post.get("instance")!=inst
            or set(checks)!={"docker_image","no_active_containers","cc","python3","bash","timeout","service","disk_free"}
            or not all(x.get("ok") is True for x in checks.values())
            or checks["no_active_containers"]["result"] is not True or checks["docker_image"]["result"]["digest"]!=runner.IMAGE
            or not disabled(checks["service"]["result"])):
            raise ValueError("POSTFLIGHT")
        watchdog.marker(self.path,"restart-verified.json",{"instance":inst,"baseline_sha256":self.digest})
        return {"ok":True,"target":backend.DISTRO,"new_instance":True}
    def collect(self):
        if not (self.path/"restart-verified.json").is_file() or not (self.path/"stage-postflight.done.json").is_file():raise ValueError("POSTFLIGHT_REQUIRED")
        inst=check_disabled_snapshot(restore.read_json(self.guest/"verify.json"),self.base)
        output=self.path/"collector"
        if output.exists():raise ValueError("COLLECTOR_ALREADY_EXISTS")
        self.dispatch("collect",backend.collector_argv(self.pwsh,self.bundle,output),deadlines.STAGE_TIMEOUTS["collect"])
        run,archive_sha=runner.verify_collector_archive(output)
        status=restore.read_json(run/"status.json")
        if (status.get("mode")!="qualification" or status.get("requested_seconds")!=deadlines.PHASE_SECONDS
            or status.get("source_pin")!=backend.PIN or status.get("result")!="COLLECTION_COMPLETE_REVIEW_REQUIRED"):
            raise ValueError("COLLECTOR_STATUS")
        gate=self.path/"guest-gate.json"
        # -I would remove the pinned sibling analyzer from sys.path.
        # Ignore external Python environment and user site, retain script path.
        self.dispatch("evaluate",[sys.executable,"-E","-s","-B",str(self.bundle/"python/guest_stability_verify.py"),
            str(run),str(gate),str(self.guest/"verify.json")],deadlines.STAGE_TIMEOUTS["evaluate"])
        result=verify_full_gate(restore.read_json(gate))
        self.guest_action("final")
        if check_disabled_snapshot(restore.read_json(self.guest/"final.json"),self.base)!=inst:
            raise ValueError("FINAL_INSTANCE_DRIFT")
        self.check("collect-complete")
        result["archive_sha256"]=archive_sha
        result["gate_sha256"]=restore.sha(gate)
        return result
