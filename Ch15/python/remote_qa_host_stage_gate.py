"""Host-side durable stage gate chain, not a production dispatcher.

Trusted local callers must verify private ACL, immutable production source,
fresh workload approval, and independent watchdog liveness before calling.
No CLI, no remote input, no service/clock/Docker action. The legacy journal
and qualification PINs are retained; a separate execution approval binds a
future production PIN and workload receipt. Neither fixture nor old consent
alone grants actual dispatch.
"""
import json
import os

import remote_qa_guest_gate as gate
import remote_qa_guest_service as service
import remote_qa_guest_ownership as ownership
import remote_qa_qualification as qualification
import remote_qa_recovery_journal as journal
import remote_qa_watchdog as watchdog

ORDER=("apply","terminate","verify","postflight","idle","docker","final")
APPROVAL="execution-approval.json"


def read(p,name):
    data=journal.plain(p/name).read_bytes()
    if len(data)>gate.MAX_RECORD:
        raise ValueError("HOST_RECORD_SIZE")
    obj=json.loads(data.decode("ascii"),object_pairs_hook=gate.unique_pairs)
    # watchdog.marker's exact stable representation (different from guest).
    if data!=(json.dumps(obj,sort_keys=True)+"\n").encode("ascii"):
        raise ValueError("HOST_RECORD_CANONICAL")
    return obj


def hexfield(v,n):
    if not journal.hexstr(v,n):
        raise ValueError("HOST_HASH")
    return v


def stage_file(stage,kind):
    if stage not in ORDER or kind not in ("arm","birth","release-claim","release","consume","done","claim"):
        raise ValueError("HOST_STAGE_FILE")
    return "host-stage-"+stage+"."+kind+".json"


def bind_approval(p,ready,approval,execution):
    """Persist exact new execution approval before advancing journal state.

    execution must already be reviewed by a trusted local caller; this
    function checks binding, NOT the human approval provenance or ACL.
    """
    qualification.validate(ready,approval)
    keys={"scope","request_id","baseline_sha256","production_pin",
          "workload_receipt_sha256","readiness_sha256","legacy_approval_sha256",
          "initial_instance","stage_command_sha256"}
    if (not isinstance(execution,dict) or set(execution)!=keys
            or execution["scope"]!="OWNER_REMOTE_QA_EXECUTION_V1"
            or execution["request_id"]!=approval["request_id"]
            or execution["baseline_sha256"]!=ready["baseline_sha256"]
            or execution["readiness_sha256"]!=gate.digest(ready)
            or execution["legacy_approval_sha256"]!=gate.digest(approval)):
        raise ValueError("EXECUTION_APPROVAL_BINDING")
    hexfield(execution["production_pin"],40)
    hexfield(execution["workload_receipt_sha256"],64)
    _execution_plan(execution)
    p=journal.safe_dir(p)
    with journal.locked(p):
        r=journal._read_unlocked(p)
        if (r["phase"]!="ARMED" or r["request_id"]!=execution["request_id"]
                or r["baseline_sha256"]!=execution["baseline_sha256"]):
            raise ValueError("EXECUTION_JOURNAL")
        expected=watchdog.binding(r)
        watchdog.check_binding(p,"worker-claim.json",expected)
        watchdog.check_binding(p,"watchdog-observed.json",expected)
        record={"ready":ready,"approval":approval,"execution":execution}
        watchdog.marker(p,APPROVAL,record)
        r["phase"]="APPROVAL_CONSUMED"
        journal.publish(p,r)
    return gate.digest(execution)


def _bound(p,r,execution_sha):
    if r["phase"]!="MUTATION_POSSIBLE":
        raise ValueError("HOST_MUTATION_PHASE")
    record=read(p,APPROVAL)
    if not isinstance(record,dict) or set(record)!={"ready","approval","execution"}:
        raise ValueError("EXECUTION_RECORD_SCHEMA")
    ready,approval,e=record["ready"],record["approval"],record["execution"]
    qualification.validate(ready,approval)
    if (not isinstance(e,dict) or set(e)!={"scope","request_id","baseline_sha256","production_pin",
            "workload_receipt_sha256","readiness_sha256","legacy_approval_sha256",
          "initial_instance","stage_command_sha256"}
            or e["scope"]!="OWNER_REMOTE_QA_EXECUTION_V1"
            or e["request_id"]!=r["request_id"] or approval["request_id"]!=r["request_id"]
            or e["baseline_sha256"]!=r["baseline_sha256"] or ready["baseline_sha256"]!=r["baseline_sha256"]
            or e["readiness_sha256"]!=gate.digest(ready)
            or e["legacy_approval_sha256"]!=gate.digest(approval)
            or gate.digest(e)!=execution_sha):
        raise ValueError("EXECUTION_RECORD_DRIFT")
    hexfield(e["production_pin"],40)
    hexfield(e["workload_receipt_sha256"],64)
    _execution_plan(e)
    if any(os.path.lexists(p/name) for name in ("restore-attempt.json","restore-dispatch.json","worker-result.json")):
        raise ValueError("HOST_DISPATCH_SEALED")
    expected=watchdog.binding(r)
    watchdog.check_binding(p,"worker-claim.json",expected)
    watchdog.check_binding(p,"watchdog-observed.json",expected)
    return e


def _instance(v):
    if not isinstance(v,dict) or set(v)!={"boot_id","pid1_start_ticks"}:
        raise ValueError("HOST_INSTANCE")
    if (not isinstance(v["boot_id"],str) or not ownership.BOOT.fullmatch(v["boot_id"])
            or not isinstance(v["pid1_start_ticks"],str)
            or not v["pid1_start_ticks"].isascii() or not v["pid1_start_ticks"].isdigit()
            or int(v["pid1_start_ticks"])<=0 or v["pid1_start_ticks"].startswith("0")):
        raise ValueError("HOST_INSTANCE")
    return v


def _execution_plan(e):
    _instance(e["initial_instance"])
    hashes=e["stage_command_sha256"]
    if not isinstance(hashes,dict) or set(hashes)!=set(service.STAGES):
        raise ValueError("HOST_COMMAND_PLAN")
    for h in hashes.values():
        hexfield(h,64)


def _prior(p,r,e,stage):
    """Revalidate all completed receipts rather than trust a done marker."""
    index=ORDER.index(stage)
    previous=None
    for s in ORDER[:index]:
        done=read(p,stage_file(s,"done"))
        if not isinstance(done,dict):
            raise ValueError("HOST_PRIOR_STAGE")
        if s=="terminate":
            claim=read(p,stage_file(s,"claim"))
            expected=_restart_claim(previous)
            if claim!=expected or _instance(done["instance"])==previous["instance"]:
                raise ValueError("HOST_RESTART_HISTORY")
            expected_done={"stage":s,"exit":0,"instance":done["instance"],
                           "claim_sha256":gate.digest(claim),"evidence_sha256":hexfield(done["evidence_sha256"],64)}
        else:
            arm=read(p,stage_file(s,"arm"))
            _validate_arm(r,e,s,arm,e["stage_command_sha256"][s],previous)
            birth=_birth(p,s,arm,read(p,stage_file(s,"birth")))
            claim=_release_expected(arm,birth)
            if read(p,stage_file(s,"release-claim"))!=claim or read(p,stage_file(s,"release"))!=claim:
                raise ValueError("HOST_RELEASE_HISTORY")
            consume={"release_sha256":gate.digest(claim),"birth_sha256":gate.digest(birth),
                     "command_sha256":arm["command_sha256"]}
            if read(p,stage_file(s,"consume"))!=consume:
                raise ValueError("HOST_CONSUME_HISTORY")
            if not ownership.group_empty(birth["witness"]["group"],done["group"]):
                raise ValueError("HOST_QUIESCENCE_HISTORY")
            expected_done={"stage":s,"exit":0,"instance":arm["anchor"]["instance"],
                           "consume_sha256":gate.digest(consume),"group":done["group"],
                           "evidence_sha256":hexfield(done["evidence_sha256"],64)}
            terminal=service.validate_completion(birth["witness"],done["terminal"])
            if terminal["group"]!=done["group"]:
                raise ValueError("HOST_TERMINAL_GROUP_DRIFT")
            expected_done["terminal"]=terminal
            if s=="idle" and (_fixed_idle(p) or "idle_evidence_sha256" in done):
                import remote_qa_idle_transfer as transfer
                idle_sha=transfer.validate_host_evidence(p,e,arm,terminal)
                if done["evidence_sha256"]!=idle_sha:raise ValueError("HOST_IDLE_EVIDENCE_DRIFT")
                expected_done["idle_evidence_sha256"]=idle_sha
            if s=="docker":
                import remote_qa_container_receipts as containers
                expected_done["docker_receipt_sha256"]=containers.verify_sealed_locked(p,e,arm)
        if done!=expected_done or type(done["exit"]) is not int:
            raise ValueError("HOST_PRIOR_STAGE")
        previous=done
    for s in ORDER[index+1:]:
        if any(os.path.lexists(p/stage_file(s,k)) for k in
               ("arm","birth","release-claim","release","consume","done","claim")):
            raise ValueError("HOST_FUTURE_STAGE")
    return previous


def _validate_arm(r,e,stage,arm,command_sha,prior):
    keys={"scope","request_id","stage","source_pin","baseline_sha256","approval_sha256",
          "command_sha256","anchor","expires_ns"}
    if (not isinstance(arm,dict) or set(arm)!=keys or arm["scope"]!="RQA_GUEST_STAGE_GATE_V1"
            or arm["request_id"]!=r["request_id"] or arm["stage"]!=stage
            or arm["source_pin"]!=e["production_pin"] or arm["baseline_sha256"]!=r["baseline_sha256"]
            or arm["approval_sha256"]!=gate.digest(e) or arm["command_sha256"]!=command_sha
            or command_sha!=e["stage_command_sha256"][stage]
            or type(arm["expires_ns"]) is not int or arm["expires_ns"]<=0):
        raise ValueError("HOST_ARM_BINDING")
    hexfield(command_sha,64)
    anchor=arm["anchor"]
    if (not isinstance(anchor,dict) or anchor.get("request_id")!=r["request_id"]
            or not ownership.group_empty(dict(anchor,populated=1),anchor)):
        raise ValueError("HOST_ANCHOR")
    instance=_instance(anchor["instance"])
    if (prior["instance"] if prior is not None else e["initial_instance"])!=instance:
        raise ValueError("HOST_INSTANCE_DRIFT")
    # Guest monotonic deadline is not comparable to Windows monotonic.
    # The actual guest gate checks expiry on every read/consume.
    return arm


def _check_arm(p,r,e,stage,arm,command_sha):
    return _validate_arm(r,e,stage,arm,command_sha,_prior(p,r,e,stage))


def record_arm(p,execution_sha,stage,arm,command_sha):
    if stage not in service.STAGES:
        raise ValueError("HOST_GUEST_STAGE")
    p=journal.safe_dir(p)
    with journal.locked(p):
        r=journal._read_unlocked(p)
        e=_bound(p,r,execution_sha)
        _check_arm(p,r,e,stage,arm,command_sha)
        watchdog.marker(p,stage_file(stage,"arm"),arm)
    return gate.digest(arm)


def _arm(p,r,e,stage):
    arm=read(p,stage_file(stage,"arm"))
    return _check_arm(p,r,e,stage,arm,arm["command_sha256"])


def _birth(p,stage,arm,birth):
    if (not isinstance(birth,dict) or set(birth)!={"arm_sha256","witness"}
            or birth["arm_sha256"]!=gate.digest(arm)
            or birth["witness"].get("stage")!=stage
            or not service.verify_birth(arm["anchor"],birth["witness"])):
        raise ValueError("HOST_BIRTH_BINDING")
    return birth


def record_birth(p,execution_sha,stage,birth):
    p=journal.safe_dir(p)
    with journal.locked(p):
        r=journal._read_unlocked(p);e=_bound(p,r,execution_sha)
        arm=_arm(p,r,e,stage)
        _birth(p,stage,arm,birth)
        watchdog.marker(p,stage_file(stage,"birth"),birth)
    return gate.digest(birth)


def _release_expected(arm,birth):
    return {"arm_sha256":gate.digest(arm),"birth_sha256":gate.digest(birth),
            "command_sha256":arm["command_sha256"]}


def claim_release(p,execution_sha,stage):
    """Exclusive durable claim BEFORE calling guest release, never retry."""
    p=journal.safe_dir(p)
    with journal.locked(p):
        r=journal._read_unlocked(p);e=_bound(p,r,execution_sha)
        arm=_arm(p,r,e,stage)
        birth=_birth(p,stage,arm,read(p,stage_file(stage,"birth")))
        claim=_release_expected(arm,birth)
        watchdog.marker(p,stage_file(stage,"release-claim"),claim)
    return claim


def _claimed(p,r,e,stage):
    arm=_arm(p,r,e,stage)
    birth=_birth(p,stage,arm,read(p,stage_file(stage,"birth")))
    claim=read(p,stage_file(stage,"release-claim"))
    if claim!=_release_expected(arm,birth):
        raise ValueError("HOST_RELEASE_CLAIM_DRIFT")
    return arm,birth,claim


def record_release(p,execution_sha,stage,receipt):
    p=journal.safe_dir(p)
    with journal.locked(p):
        r=journal._read_unlocked(p);e=_bound(p,r,execution_sha)
        _,_,claim=_claimed(p,r,e,stage)
        if receipt!=claim:
            raise ValueError("HOST_RELEASE_RECEIPT")
        watchdog.marker(p,stage_file(stage,"release"),receipt)
    return gate.digest(receipt)


def _consumed(p,r,e,stage):
    arm,birth,claim=_claimed(p,r,e,stage)
    release=read(p,stage_file(stage,"release"))
    if release!=claim:
        raise ValueError("HOST_RELEASE_RECEIPT")
    expected={"release_sha256":gate.digest(release),"birth_sha256":gate.digest(birth),
              "command_sha256":arm["command_sha256"]}
    return arm,birth,expected


def record_consume(p,execution_sha,stage,receipt):
    p=journal.safe_dir(p)
    with journal.locked(p):
        r=journal._read_unlocked(p);e=_bound(p,r,execution_sha)
        _,_,expected=_consumed(p,r,e,stage)
        if receipt!=expected:
            raise ValueError("HOST_CONSUME_RECEIPT")
        watchdog.marker(p,stage_file(stage,"consume"),receipt)
    return gate.digest(receipt)


def _fixed_idle(p):
    # Legacy native receipt fixtures do not use the fixed controller.
    # Any fixed-controller idle attempt or host evidence marker requires
    # the full raw evidence seal; actual production must use this path.
    return any(os.path.lexists(p/name) for name in ("host-control-idle-prepare.claim.json","host-idle-evidence.json"))


def finish_stage(p,execution_sha,stage,observed,exitcode,evidence_sha,*,terminal=None,docker_census=None):
    """A successful stage needs exact consumption AND fresh empty group.

    This is not a recovery quiescence proof: caller must seal dispatch and
    independently verify Docker and Windows descendants as well.
    """
    p=journal.safe_dir(p)
    with journal.locked(p):
        r=journal._read_unlocked(p);e=_bound(p,r,execution_sha)
        arm,birth,expected=_consumed(p,r,e,stage)
        if read(p,stage_file(stage,"consume"))!=expected:
            raise ValueError("HOST_CONSUME_RECEIPT")
        if type(exitcode) is not int or exitcode!=0:
            raise ValueError("HOST_STAGE_EXIT")
        if not ownership.group_empty(birth["witness"]["group"],observed):
            raise ValueError("HOST_STAGE_NOT_QUIESCENT")
        terminal=service.validate_completion(birth["witness"],terminal)
        if terminal["group"]!=observed:
            raise ValueError("HOST_TERMINAL_GROUP_DRIFT")
        hexfield(evidence_sha,64)
        done={"stage":stage,"exit":0,"instance":arm["anchor"]["instance"],
              "consume_sha256":gate.digest(expected),"group":observed,"evidence_sha256":evidence_sha,
              "terminal":terminal}
        if stage=="idle" and _fixed_idle(p):
            import remote_qa_idle_transfer as transfer
            idle_sha=transfer.validate_host_evidence(p,e,arm,terminal)
            if evidence_sha!=idle_sha:raise ValueError("HOST_IDLE_EVIDENCE_DRIFT")
            done["idle_evidence_sha256"]=idle_sha
        if stage=="docker":
            if docker_census is None:
                raise ValueError("DOCKER_FRESH_CENSUS_REQUIRED")
            import remote_qa_container_receipts as containers
            done["docker_receipt_sha256"]=containers.verify_sealed_locked(p,e,arm,docker_census)
        elif docker_census is not None:
            raise ValueError("UNEXPECTED_DOCKER_CENSUS")
        watchdog.marker(p,stage_file(stage,"done"),done)
    return done


def _restart_claim(prev):
    return {"stage":"terminate","target":"Ubuntu-24.04",
            "apply_done_sha256":gate.digest(prev),"old_instance":prev["instance"]}


def claim_restart(p,execution_sha):
    """Only exact Ubuntu-24.04 target, after apply has completed."""
    p=journal.safe_dir(p)
    with journal.locked(p):
        r=journal._read_unlocked(p);e=_bound(p,r,execution_sha)
        prev=_prior(p,r,e,"terminate")
        claim=_restart_claim(prev)
        watchdog.marker(p,stage_file("terminate","claim"),claim)
    return claim


def finish_restart(p,execution_sha,instance,evidence_sha):
    p=journal.safe_dir(p)
    with journal.locked(p):
        r=journal._read_unlocked(p);e=_bound(p,r,execution_sha)
        prev=_prior(p,r,e,"terminate")
        claim=read(p,stage_file("terminate","claim"))
        if claim!=_restart_claim(prev):
            raise ValueError("HOST_RESTART_CLAIM")
        if _instance(instance)==prev["instance"]:
            raise ValueError("HOST_RESTART_INSTANCE")
        hexfield(evidence_sha,64)
        done={"stage":"terminate","exit":0,"instance":instance,
              "claim_sha256":gate.digest(claim),"evidence_sha256":evidence_sha}
        watchdog.marker(p,stage_file("terminate","done"),done)
    return done
