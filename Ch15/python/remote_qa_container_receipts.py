"""Durable exact-ID Docker lifecycle for the host's authorized docker stage.

No transport, no CLI, no real Docker operation. Trusted coordinator must
obtain fresh local daemon inspect/census and persist each claim BEFORE the
matching command. A lost create response or unfinished command is HOLD,
never a reason to discover ownership from a generic name or label.
"""
import os
import re
from pathlib import PurePosixPath

import remote_qa_container_contract as contract
import remote_qa_guest_gate as gate
import remote_qa_guest_ownership as ownership
import remote_qa_host_stage_gate as host
import remote_qa_recovery_journal as journal
import remote_qa_watchdog as watchdog

KINDS=("create-claim","created","start-claim","started","exited","remove-claim","removed")
COMPLETE="host-docker-complete.json"


def filename(role,kind):
    if role not in contract.ROLES or kind not in KINDS:
        raise ValueError("CONTAINER_RECORD_NAME")
    return "host-container-"+role+"."+kind+".json"


def spec_hash(spec):
    """This exact canonical spec is the approved docker-stage command hash."""
    if isinstance(spec,dict) and spec.get("scope")=="RQA_OWNED_DOCKER_STAGE_V2":
        import remote_qa_load_spec as load_spec
        return load_spec.spec_hash(spec)
    keys={"scope","request_id","source_pin","duration_s","baseline","plans"}
    if (not isinstance(spec,dict) or set(spec)!=keys or spec["scope"]!="RQA_OWNED_DOCKER_STAGE_V1"
            or type(spec["duration_s"]) is not int or spec["duration_s"]!=620):
        raise ValueError("DOCKER_SPEC")
    rid=ownership.request_id(spec["request_id"])
    host.hexfield(spec["source_pin"],40)
    base=spec["baseline"]
    if not ownership.docker_residual_free(base,base) or base["request_id"]!=rid:
        raise ValueError("DOCKER_BASELINE")
    plans=spec["plans"]
    if not isinstance(plans,dict) or set(plans)!=set(contract.ROLES):
        raise ValueError("DOCKER_PLANS")
    for role,p in plans.items():
        contract.validate_plan(p)
        if p["request_id"]!=rid or p["role"]!=role or p["engine"]!=base["engine"]:
            raise ValueError("DOCKER_PLAN_BINDING")
    a,b=(plans[r] for r in contract.ROLES)
    if any(a[k]!=b[k] for k in ("engine","image_id","diag","uid","gid")):
        raise ValueError("DOCKER_PLAN_DRIFT")
    pa,pb=(PurePosixPath(p["output"]) for p in (a,b))
    if pa==pb or pa in pb.parents or pb in pa.parents:
        raise ValueError("DOCKER_OUTPUT_OVERLAP")
    return gate.digest(spec)


def _bound(p,r,execution_sha,spec):
    e=host._bound(p,r,execution_sha)
    sha=spec_hash(spec)
    if (spec["request_id"]!=r["request_id"] or spec["source_pin"]!=e["production_pin"]
            or e["stage_command_sha256"]["docker"]!=sha):
        raise ValueError("DOCKER_APPROVAL_DRIFT")
    arm,_,expected=host._consumed(p,r,e,"docker")
    if (arm["command_sha256"]!=sha or host.read(p,host.stage_file("docker","consume"))!=expected
            or os.path.lexists(p/host.stage_file("docker","done"))):
        raise ValueError("DOCKER_STAGE_NOT_ACTIVE")
    return sha


def _create_claim(spec,sha,role):
    return {"spec_sha256":sha,"role":role,"plan":spec["plans"][role]}


def _created(spec,sha,role,record):
    if not isinstance(record,dict) or set(record)!={"claim_sha256","receipt","inspect_sha256"}:
        raise ValueError("DOCKER_CREATED_RECORD")
    claim=_create_claim(spec,sha,role)
    rec=record["receipt"]
    if record["claim_sha256"]!=gate.digest(claim) or rec.get("plan")!=claim["plan"]:
        raise ValueError("DOCKER_CREATED_BINDING")
    contract.checked_receipt(rec,rec)
    host.hexfield(record["inspect_sha256"],64)
    return rec


def _timestamp(value):
    if (not isinstance(value,str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,9})?Z",value)
            or value.startswith("0001-")):
        raise ValueError("DOCKER_TIMESTAMP")
    return value


def _history(p,spec,sha):
    """Validate exclusive ordered receipt chains; no inferred completion."""
    result={}
    ids=set()
    for role in contract.ROLES:
        records={}
        missing=False
        for kind in KINDS:
            path=p/filename(role,kind)
            if not os.path.lexists(path):
                missing=True
                continue
            if missing:
                raise ValueError("DOCKER_RECEIPT_ORDER")
            records[kind]=host.read(p,filename(role,kind))
        claim=_create_claim(spec,sha,role)
        if "create-claim" in records and records["create-claim"]!=claim:
            raise ValueError("DOCKER_CREATE_CLAIM_DRIFT")
        if "created" in records:
            rec=_created(spec,sha,role,records["created"])
            cid=rec["container_id"]
            if cid in ids or cid in spec["baseline"]["all"]:
                raise ValueError("DOCKER_ID_REUSED")
            ids.add(cid)
            start={"created_sha256":gate.digest(records["created"]),"container_id":cid}
            if "start-claim" in records and records["start-claim"]!=start:
                raise ValueError("DOCKER_START_CLAIM_DRIFT")
            if "started" in records:
                started=records["started"]
                if (not isinstance(started,dict) or set(started)!={"start_sha256","container_id","started_at","inspect_sha256"}
                        or started["start_sha256"]!=gate.digest(start) or started["container_id"]!=cid):
                    raise ValueError("DOCKER_STARTED_RECORD")
                _timestamp(started["started_at"]);host.hexfield(started["inspect_sha256"],64)
            if "exited" in records:
                ex=records["exited"]
                if (not isinstance(ex,dict) or set(ex)!={"started_sha256","container_id","exitcode","finished_at","inspect_sha256"}
                        or ex["started_sha256"]!=gate.digest(records["started"]) or ex["container_id"]!=cid
                        or type(ex["exitcode"]) is not int or not 0<=ex["exitcode"]<=255):
                    raise ValueError("DOCKER_EXIT_RECORD")
                host.hexfield(ex["inspect_sha256"],64)
                _timestamp(ex["finished_at"])
                remove={"exit_sha256":gate.digest(ex),"container_id":cid}
                if "remove-claim" in records and records["remove-claim"]!=remove:
                    raise ValueError("DOCKER_REMOVE_CLAIM_DRIFT")
                if "removed" in records:
                    rm=records["removed"]
                    if (not isinstance(rm,dict) or set(rm)!={"remove_sha256","container_id","census_sha256"}
                            or rm["remove_sha256"]!=gate.digest(remove) or rm["container_id"]!=cid):
                        raise ValueError("DOCKER_REMOVE_RECORD")
                    host.hexfield(rm["census_sha256"],64)
        result[role]=records
    if any("start-claim" in x for x in result.values()) and not all("created" in x for x in result.values()):
        raise ValueError("DOCKER_BOTH_CREATED_REQUIRED")
    return result


def _census(spec,hist,current,extra=(),omit=()):
    """Require exact full IDs including stopped containers and same daemon."""
    base=spec["baseline"]
    # Validates exact schema/IDs and set inclusion; a mismatch of equality is
    # expected while our two containers exist.
    ownership.docker_residual_free(base,current)
    owned=set(extra)
    may_run=set()
    for records in hist.values():
        if "created" not in records or "removed" in records:
            continue
        cid=records["created"]["receipt"]["container_id"]
        owned.add(cid)
        if "start-claim" in records and "exited" not in records:
            may_run.add(cid)
    owned-=set(omit)
    if (current["engine"]!=base["engine"] or current["request_id"]!=base["request_id"]
            or set(current["all"])!=set(base["all"])|owned
            or set(current["request"])!=owned or set(current["legacy"])!=owned
            or not set(current["active"]).issubset(may_run & owned)):
        raise ValueError("DOCKER_CENSUS_UNEXPECTED")


def _guard(p,execution_sha,spec,role,kind,fn):
    filename(role,kind)
    p=journal.safe_dir(p)
    with journal.locked(p):
        r=journal._read_unlocked(p)
        sha=_bound(p,r,execution_sha,spec)
        if os.path.lexists(p/COMPLETE):
            raise ValueError("DOCKER_LIFECYCLE_SEALED")
        hist=_history(p,spec,sha)
        if kind in hist[role]:
            raise FileExistsError("DOCKER_EXCLUSIVE_RECORD")
        result=fn(sha,hist)
        watchdog.marker(p,filename(role,kind),result)
        return result


def claim_create(p,execution_sha,spec,role,current):
    def build(sha,hist):
        if any("start-claim" in v or ("create-claim" in v and "created" not in v) for v in hist.values()):
            raise ValueError("DOCKER_UNCERTAIN_CREATE_OR_START")
        _census(spec,hist,current)
        return _create_claim(spec,sha,role)
    return _guard(p,execution_sha,spec,role,"create-claim",build)


def record_created(p,execution_sha,spec,role,stdout,engine,inspect,current):
    def build(sha,hist):
        claim=hist[role].get("create-claim")
        if claim!=_create_claim(spec,sha,role):
            raise ValueError("DOCKER_CREATE_CLAIM_REQUIRED")
        cid=contract.parse_created_id(stdout)
        receipt=contract.inspect_receipt(claim["plan"],cid,engine,inspect)
        contract.checked_receipt(receipt,receipt)
        if cid in spec["baseline"]["all"] or any(v.get("created",{}).get("receipt",{}).get("container_id")==cid for v in hist.values()):
            raise ValueError("DOCKER_ID_REUSED")
        _census(spec,hist,current,extra=(cid,))
        return {"claim_sha256":gate.digest(claim),"receipt":receipt,"inspect_sha256":gate.digest(inspect)}
    return _guard(p,execution_sha,spec,role,"created",build)


def _fresh(spec,hist,role,engine,inspect):
    record=hist[role]["created"]
    created=record["receipt"]
    fresh=contract.inspect_receipt(spec["plans"][role],created["container_id"],engine,inspect)
    contract.checked_receipt(created,fresh)
    return created,fresh


def claim_start(p,execution_sha,spec,role,engine,inspect,current):
    def build(sha,hist):
        if (not all("created" in v for v in hist.values()) or any("remove-claim" in v for v in hist.values())
                or any("start-claim" in v and "started" not in v for v in hist.values())):
            raise ValueError("DOCKER_BOTH_CREATED_REQUIRED")
        created,fresh=_fresh(spec,hist,role,engine,inspect)
        contract.lifecycle_argv(created,fresh,"start")
        _census(spec,hist,current)
        return {"created_sha256":gate.digest(hist[role]["created"]),"container_id":created["container_id"]}
    return _guard(p,execution_sha,spec,role,"start-claim",build)


def record_started(p,execution_sha,spec,role,engine,inspect,current):
    def build(sha,hist):
        start=hist[role]["start-claim"]
        created,fresh=_fresh(spec,hist,role,engine,inspect)
        if (fresh["status"] not in ("running","exited")
                or (created["container_id"] in current["active"])!=(fresh["status"]=="running")):
            raise ValueError("DOCKER_START_NOT_VERIFIED")
        _census(spec,hist,current)
        return {"start_sha256":gate.digest(start),"container_id":created["container_id"],
                "started_at":_timestamp(inspect["State"].get("StartedAt")),"inspect_sha256":gate.digest(inspect)}
    return _guard(p,execution_sha,spec,role,"started",build)


def record_exit(p,execution_sha,spec,role,engine,inspect,current):
    def build(sha,hist):
        started=hist[role]["started"]
        created,fresh=_fresh(spec,hist,role,engine,inspect)
        status=inspect["State"].get("ExitCode")
        if (fresh["status"]!="exited" or type(status) is not int or not 0<=status<=255
                or created["container_id"] in current["active"]
                or inspect["State"].get("StartedAt")!=started["started_at"]):
            raise ValueError("DOCKER_EXIT_NOT_VERIFIED")
        _census(spec,hist,current)
        return {"started_sha256":gate.digest(started),"container_id":created["container_id"],
                "exitcode":status,"finished_at":_timestamp(inspect["State"].get("FinishedAt")),
                "inspect_sha256":gate.digest(inspect)}
    return _guard(p,execution_sha,spec,role,"exited",build)


def claim_remove(p,execution_sha,spec,role,engine,inspect,current):
    def build(sha,hist):
        ex=hist[role]["exited"]
        created,fresh=_fresh(spec,hist,role,engine,inspect)
        if (fresh["status"]!="exited" or inspect["State"].get("ExitCode")!=ex["exitcode"]
                or inspect["State"].get("StartedAt")!=hist[role]["started"]["started_at"]
                or inspect["State"].get("FinishedAt")!=ex["finished_at"]):
            raise ValueError("DOCKER_EXIT_DRIFT")
        contract.lifecycle_argv(created,fresh,"remove")
        _census(spec,hist,current)
        return {"exit_sha256":gate.digest(ex),"container_id":created["container_id"]}
    return _guard(p,execution_sha,spec,role,"remove-claim",build)


def record_removed(p,execution_sha,spec,role,current):
    def build(sha,hist):
        remove=hist[role]["remove-claim"]
        _census(spec,hist,current,omit=(remove["container_id"],))
        return {"remove_sha256":gate.digest(remove),"container_id":remove["container_id"],
                "census_sha256":gate.digest(current)}
    return _guard(p,execution_sha,spec,role,"removed",build)


def _complete(p,spec,sha,current):
    hist=_history(p,spec,sha)
    if not all("removed" in v and v["exited"]["exitcode"]==0 for v in hist.values()):
        raise ValueError("DOCKER_LIFECYCLE_INCOMPLETE")
    if not ownership.docker_residual_free(spec["baseline"],current):
        raise ValueError("DOCKER_RESIDUAL")
    return {"spec_sha256":sha,"records_sha256":gate.digest(hist),
            "census_sha256":gate.digest(current),"exit0":True,
            "residual_zero":True,"owner_environment_acceptance":False}


def verify_complete(p,execution_sha,spec,current):
    p=journal.safe_dir(p)
    with journal.locked(p):
        sha=_bound(p,journal._read_unlocked(p),execution_sha,spec)
        return _complete(p,spec,sha,current)


def seal_complete(p,execution_sha,spec,current):
    """Exclusive durable completion witness; still requires fresh final census."""
    p=journal.safe_dir(p)
    with journal.locked(p):
        sha=_bound(p,journal._read_unlocked(p),execution_sha,spec)
        receipt=_complete(p,spec,sha,current)
        sealed={"spec":spec,"census":current,"receipt":receipt}
        watchdog.marker(p,COMPLETE,sealed)
        return gate.digest(sealed)


def verify_sealed_locked(p,e,arm,fresh=None):
    """Called with host journal lock held; no nested journal or prior recursion.

    Historical revalidation uses the stored full census; live stage completion
    must also supply a newly observed full census from the same daemon.
    """
    sealed=host.read(p,COMPLETE)
    if not isinstance(sealed,dict) or set(sealed)!={"spec","census","receipt"}:
        raise ValueError("DOCKER_COMPLETE_SCHEMA")
    spec=sealed["spec"]
    sha=spec_hash(spec)
    if (spec["request_id"]!=e["request_id"] or spec["source_pin"]!=e["production_pin"]
            or sha!=e["stage_command_sha256"]["docker"] or arm["command_sha256"]!=sha):
        raise ValueError("DOCKER_COMPLETE_BINDING")
    if sealed["receipt"]!=_complete(p,spec,sha,sealed["census"]):
        raise ValueError("DOCKER_COMPLETE_DRIFT")
    if fresh is not None and not ownership.docker_residual_free(sealed["census"],fresh):
        raise ValueError("DOCKER_FRESH_RESIDUAL")
    return gate.digest(sealed)
