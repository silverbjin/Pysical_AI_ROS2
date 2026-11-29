"""Pure RQA-05 protocol guard. NOT a service execution entrypoint.

Adapters are trusted local implementation boundaries, not remote JSON input.
No real mutation adapter is shipped. A durable independent supervisor and
watchdog must be implemented and validated before wiring this protocol.
"""
import re
import math

RUNNER_PIN = "e9ca48d2a83aabe2bdd185f90f565aeeba4fc3f4"
CANDIDATE_PIN = "0816a5d116063fd0816c3de50d3a00a4fe0043cb"
SCOPE = "OWNER_REMOTE_QA"
OP = "TIMESYNCD_DISABLE_TARGET_RESTART_RESTORE"
READY_FIELDS = frozenset(("scope","runner_pin","candidate_pin","baseline_sha256",
    "inventory_sha256","preflight_sha256","protected_snapshot_verified",
    "workload_census_verified","active_containers","unrelated_guest_workloads","watchdog_verified"))
APPROVAL_FIELDS = frozenset(("scope","request_id","runner_pin","candidate_pin",
    "baseline_sha256","operation","used"))
ADAPTERS = frozenset(("arm","consume_approval","recheck","apply","restart","collect","restore","disarm"))

def hex_field(v,n):
    return isinstance(v,str) and re.fullmatch(r"[0-9a-f]{%d}" % n,v) is not None

def zero(v):
    return type(v) is int and v == 0

def coverage(v):
    return type(v) in (float,int) and math.isfinite(v) and v >= 600

def validate(ready,approval):
    if not isinstance(ready,dict) or set(ready)!=READY_FIELDS:
        raise ValueError("READINESS_SCHEMA")
    if not isinstance(approval,dict) or set(approval)!=APPROVAL_FIELDS:
        raise ValueError("APPROVAL_SCHEMA")
    for rec in (ready,approval):
        if rec["scope"]!=SCOPE or rec["runner_pin"]!=RUNNER_PIN or rec["candidate_pin"]!=CANDIDATE_PIN:
            raise ValueError("PIN_OR_SCOPE")
    if not all(hex_field(ready[k],64) for k in ("baseline_sha256","inventory_sha256","preflight_sha256")):
        raise ValueError("EVIDENCE_HASH")
    if not all(ready[k] is True for k in ("protected_snapshot_verified","workload_census_verified","watchdog_verified")):
        raise ValueError("READINESS_NOT_VERIFIED")
    if not zero(ready["active_containers"]) or not zero(ready["unrelated_guest_workloads"]):
        raise ValueError("ACTIVE_WORKLOAD")
    if (approval["used"] is not False or approval["operation"]!=OP or
        approval["baseline_sha256"]!=ready["baseline_sha256"] or not hex_field(approval["request_id"],32)):
        raise ValueError("APPROVAL_MISMATCH")

def run_protocol(ready,approval,adapters):
    result={"scope":SCOPE,"decision":"HOLD","mutation_attempts":0,
            "restart_attempts":0,"restoration":"NOT_NEEDED",
            "owner_environment_acceptance":False,"main_merge_authorized":False,
            "actual_lab_verified":False,"events":[]}
    def call(name):
        result["events"].append(name)
        v=adapters[name]()
        if not isinstance(v,dict) or v.get("ok") is not True:
            raise RuntimeError(name.upper()+"_FAILED")
        return v
    try:
        validate(ready,approval)
        if set(adapters)!=ADAPTERS or not all(callable(v) for v in adapters.values()):
            raise ValueError("ADAPTER_CONTRACT")
    except (ValueError,TypeError) as exc:
        result["error"]=str(exc)
        return result
    armed=False
    uncertain_arm=False
    attempted=False
    candidate=False
    try:
        uncertain_arm=True
        a=call("arm")
        if a.get("independent") is not True:
            raise RuntimeError("WATCHDOG_NOT_INDEPENDENT")
        armed=True
        uncertain_arm=False
        v=call("recheck")
        if (v.get("baseline_sha256")!=ready["baseline_sha256"] or
            not zero(v.get("active_containers")) or not zero(v.get("unrelated_guest_workloads"))):
            raise RuntimeError("READINESS_DRIFT")
        if call("consume_approval").get("durable") is not True:
            raise RuntimeError("APPROVAL_NOT_DURABLE")
        # Mark attempt before dispatch; an exception may mean partial mutation.
        attempted=True
        result["mutation_attempts"]=1
        call("apply")
        result["restart_attempts"]=1
        r=call("restart")
        if r.get("target")!="Ubuntu-24.04" or r.get("new_instance") is not True:
            raise RuntimeError("TARGET_RESTART_NOT_VERIFIED")
        c=call("collect")
        if (not coverage(c.get("idle_coverage_s")) or not coverage(c.get("load_coverage_s")) or
            not zero(c.get("step_count")) or c.get("full_gate_pass") is not True):
            raise RuntimeError("FULL_CLOCK_GATE_NOT_PASS")
        candidate=True
    except Exception as exc:
        result["error"]=str(exc)
    finally:
        # A process kill/power loss can skip finally. The separate durable
        # watchdog is a mandatory external adapter, not implemented here.
        if attempted:
            try:
                r=call("restore")
                if r.get("restoration")!="VERIFIED" or r.get("protected_preserved") is not True:
                    raise RuntimeError("RESTORE_NOT_VERIFIED")
                result["restoration"]="VERIFIED"
            except Exception as exc:
                result["restoration"]="FAILED_OR_UNVERIFIED"
                result["recovery_error"]=str(exc)
                result["decision"]="RECOVERY_REQUIRED"
        if armed and result["decision"]!="RECOVERY_REQUIRED":
            try:
                call("disarm")
            except Exception as exc:
                result["decision"]="RECOVERY_REQUIRED"
                result["recovery_error"]=str(exc)
        elif uncertain_arm:
            result["decision"]="RECOVERY_REQUIRED"
        if candidate and result["decision"]!="RECOVERY_REQUIRED" and result["restoration"]=="VERIFIED":
            result["decision"]="CANDIDATE_REVIEW_REQUIRED"
    return result
