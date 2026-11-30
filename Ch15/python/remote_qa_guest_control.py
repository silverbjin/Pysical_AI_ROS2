"""Fixed local root control for the candidate guest transaction launcher.

No remote Broker operation or install entrypoint is provided. The host
coordinator must durably authorize each operation, verify the protected
manifest before executing this module, and independently supervise recovery.
Fixed transaction and idle evidence stages; Docker remains blocked.
"""
import os
from pathlib import Path
import subprocess
import sys

# Imports are deliberately deferred until protected source verification.
# The trusted host bootstrap must verify the launcher itself before execution.
import importlib


def checked(argv,timeout):
    out=subprocess.run(argv,capture_output=True,timeout=timeout,check=False,
        cwd="/",env={"PATH":"/usr/sbin:/usr/bin:/sbin:/bin","LC_ALL":"C"})
    if out.returncode!=0 or out.stderr.strip() or len(out.stdout)>65536:
        raise RuntimeError("FIXED_SYSTEMD_COMMAND_FAILED")
    return out.stdout.decode("ascii")


def _modules():
    return tuple(importlib.import_module(name) for name in (
        "remote_qa_guest_launch","remote_qa_guest_gate","remote_qa_guest_service","remote_qa_guest_ownership"))


def anchor_name(rid):
    _,_,_,o=_modules()
    return "ch15rqa"+o.request_id(rid)+"-anchor.service"


def anchor_properties(rid):
    _,_,_,o=_modules()
    name=anchor_name(rid)
    raw=checked(["/usr/bin/systemctl","show","--no-pager",
        "--property=Id,ActiveState,SubState,Type,RemainAfterExit,Result,Slice,MainPID","--",name],15)
    rows={}
    for line in raw.splitlines():
        k,sep,v=line.partition("=")
        if not sep or k in rows:
            raise ValueError("ANCHOR_PROPERTIES")
        rows[k]=v
    expected={"Id":name,"ActiveState":"active","SubState":"exited","Type":"oneshot",
              "RemainAfterExit":"yes","Result":"success","Slice":o.group_name(rid),"MainPID":"0"}
    if rows!=expected:
        raise ValueError("ANCHOR_STATE")
    return rows


def create_anchor(rid,instance):
    _,g,_,o=_modules()
    g.require_root();o.request_id(rid)
    if o.guest_instance()!=instance:
        raise ValueError("ANCHOR_INSTANCE")
    g.ROOT.mkdir(mode=0o700,exist_ok=True)
    request=g.safe_dir(g.ROOT)/rid
    request.mkdir(mode=0o700,exist_ok=False)
    g.safe_dir(request)
    claim={"request_id":rid,"instance":instance,"unit":anchor_name(rid)}
    g.publish(request,"anchor-claim.json",claim)
    checked(["/usr/bin/systemd-run","--quiet","--unit="+anchor_name(rid),
             "--slice="+o.group_name(rid),"--property=Type=oneshot",
             "--remain-after-exit","/usr/bin/true"],15)
    props=anchor_properties(rid)
    observed=o.observe_group(rid)
    if observed["instance"]!=instance or observed["populated"]!=0:
        raise ValueError("ANCHOR_NOT_EMPTY")
    result={"claim":claim,"properties":props,"group":observed}
    g.publish(request,"anchor.json",result)
    return result


def observe_anchor(rid,require_empty=True):
    _,g,_,o=_modules()
    request=g.safe_dir(g.safe_dir(g.ROOT)/rid)
    rec=g.read(request,"anchor.json")
    claim=g.read(request,"anchor-claim.json")
    props=anchor_properties(rid)
    if (not isinstance(rec,dict) or set(rec)!={"claim","properties","group"}
            or claim!=rec["claim"] or claim!={"request_id":rid,"instance":o.guest_instance(),"unit":anchor_name(rid)}
            or rec["properties"]!=props):
        raise ValueError("ANCHOR_RECEIPT_DRIFT")
    observed=o.observe_group(rid)
    baseline=rec["group"]
    if (not o.group_empty(dict(baseline,populated=1),baseline)
            or not o.group_empty(dict(observed,populated=1),baseline)
            or (require_empty and observed["populated"]!=0)):
        raise ValueError("ANCHOR_GROUP_DRIFT")
    return observed


def prepare(plan,baseline_sha,approval_sha):
    l,g,_,_=_modules()
    sha=l.command_hash(plan)
    anchor=observe_anchor(plan["request_id"])
    l.check_request(plan,{"baseline_sha256":baseline_sha})
    arm=g.prepare(plan["request_id"],plan["stage"],plan["source_pin"],baseline_sha,approval_sha,sha)
    if arm["anchor"]!=anchor:
        raise ValueError("ANCHOR_CHANGED")
    return arm


def _arm(plan,arm_sha,live=True):
    l,g,_,_=_modules()
    sha=l.command_hash(plan)
    l.hex_value(arm_sha,l.HEX64)
    path=g.open_gate(plan["request_id"],plan["stage"])
    arm=(g.current_arm(path,plan["request_id"],plan["stage"],arm_sha)
         if live else g.read(path,"armed.json"))
    if (g.digest(arm)!=arm_sha or arm["request_id"]!=plan["request_id"]
            or arm["stage"]!=plan["stage"] or arm["source_pin"]!=plan["source_pin"]
            or arm["command_sha256"]!=sha):
        raise ValueError("CONTROL_ARM_DRIFT")
    return path,arm


def start(plan,arm_sha):
    l,g,_,_=_modules()
    path,arm=_arm(plan,arm_sha)
    l.check_request(plan,arm)
    if observe_anchor(plan["request_id"])!=arm["anchor"]:
        raise ValueError("CONTROL_ANCHOR_DRIFT")
    argv=l.service_argv(plan,arm_sha)
    claim={"arm_sha256":arm_sha,"command_sha256":l.command_hash(plan),"argv_sha256":g.digest(argv)}
    g.publish(path,"launch-claim.json",claim)
    checked(argv,15)
    g.publish(path,"launch-done.json",claim)
    return claim


def _launched(plan,arm_sha,live=True):
    l,g,_,_=_modules()
    path,arm=_arm(plan,arm_sha,live)
    expected={"arm_sha256":arm_sha,"command_sha256":l.command_hash(plan),
              "argv_sha256":g.digest(l.service_argv(plan,arm_sha))}
    if g.read(path,"launch-claim.json")!=expected or g.read(path,"launch-done.json")!=expected:
        raise ValueError("CONTROL_LAUNCH_NOT_VERIFIED")
    return path,arm


def birth(plan,arm_sha):
    _,g,_,_=_modules()
    _launched(plan,arm_sha)
    return g.record_birth(plan["request_id"],plan["stage"],arm_sha)


def release(plan,arm_sha,birth_sha):
    _,g,_,_=_modules()
    _launched(plan,arm_sha)
    return g.release(plan["request_id"],plan["stage"],arm_sha,birth_sha)


def consumed(plan,arm_sha):
    _,g,s,_=_modules()
    path,arm=_launched(plan,arm_sha,live=False)
    b=g.read(path,"birth.json")
    if (not isinstance(b,dict) or set(b)!={"arm_sha256","witness"}
            or b["arm_sha256"]!=arm_sha or not s.verify_birth(arm["anchor"],b["witness"])):
        raise ValueError("CONTROL_BIRTH_DRIFT")
    expected={"arm_sha256":arm_sha,"birth_sha256":g.digest(b),"command_sha256":arm["command_sha256"]}
    if g.read(path,"release.json")!=expected:
        raise ValueError("CONTROL_RELEASE_DRIFT")
    receipt={"release_sha256":g.digest(expected),"birth_sha256":g.digest(b),"command_sha256":arm["command_sha256"]}
    if g.read(path,"consumed.json")!=receipt:
        raise ValueError("CONTROL_CONSUME_DRIFT")
    return receipt


def terminal(plan,arm_sha):
    _,g,s,_=_modules()
    consumed(plan,arm_sha)
    path,_=_launched(plan,arm_sha,live=False)
    b=g.read(path,"birth.json")
    witness=s.observe_completion(b["witness"])
    if observe_anchor(plan["request_id"])!=witness["group"]:
        raise ValueError("CONTROL_TERMINAL_DRIFT")
    return witness


def progress(plan,arm_sha):
    """Read-only poll; only exact live birth or exact natural exit is valid.

    A missing consume while the recorded MainPID is still alive is pending,
    not permission to release again. Unknown process state fails closed.
    """
    _,g,s,_=_modules()
    path,arm=_launched(plan,arm_sha,live=False)
    b=g.read(path,"birth.json")
    if (b.get("arm_sha256")!=arm_sha
            or not s.verify_birth(arm["anchor"],b["witness"])):
        raise ValueError("CONTROL_BIRTH_DRIFT")
    release=g.read(path,"release.json")
    if release!={"arm_sha256":arm_sha,"birth_sha256":g.digest(b),"command_sha256":arm["command_sha256"]}:
        raise ValueError("CONTROL_RELEASE_DRIFT")
    # Successful natural completion is possible even before the first poll.
    try:
        witness=terminal(plan,arm_sha)
    except (FileNotFoundError,ValueError,RuntimeError):
        witness=None
    if witness is not None:
        return {"state":"EXITED","consume":consumed(plan,arm_sha),"terminal":witness}
    try:
        live=s.observe_stage(plan["request_id"],plan["stage"])
    except (FileNotFoundError,ValueError,RuntimeError):
        # Read-only race: the exact invocation may have exited between
        # observations. Require full terminal proof, not inferred success.
        witness=terminal(plan,arm_sha)
        return {"state":"EXITED","consume":consumed(plan,arm_sha),"terminal":witness}
    if live!=b["witness"]:
        raise ValueError("CONTROL_PROGRESS_IDENTITY")
    try:
        receipt=consumed(plan,arm_sha)
    except FileNotFoundError:
        # Revalidate the one-use gate deadline while waiting for consumption.
        g.validate_arm(arm,plan["request_id"],plan["stage"])
        receipt=None
    return {"state":"RUNNING" if receipt else "WAIT_CONSUME","consume":receipt,"terminal":None}


def seal_idle(plan,arm_sha):
    l,g,_,_=_modules()
    import remote_qa_phase_export as export
    export.check_plan(plan)
    witness=terminal(plan,arm_sha)
    request=l.protected_dir(l.STATE/plan["request_id"])
    for p in (request,request/"idle"):
        l.native_root_device(p)
    return export._seal(request/"idle",request/"idle-export",plan,arm_sha,g.digest(witness))


def idle_chunk(plan,arm_sha,terminal_sha,archive_sha,offset):
    l,g,_,_=_modules()
    import remote_qa_phase_export as export
    export.check_plan(plan)
    if g.digest(terminal(plan,arm_sha))!=terminal_sha:
        raise ValueError("EXPORT_TERMINAL_DRIFT")
    request=l.protected_dir(l.STATE/plan["request_id"])
    dest=g.safe_dir(request/"idle-export")
    l.native_root_device(dest)
    return export.chunk(dest,plan,arm_sha,terminal_sha,archive_sha,offset)


def docker_operation(plan,arm_sha,op,role):
    """Fixed candidate RPC; only a consumed, exact protected V2 stage."""
    l,g,_,o=_modules()
    import remote_qa_guest_docker as docker
    import remote_qa_load_spec as spec
    if plan["stage"]!="docker":raise ValueError("CONTROL_DOCKER_STAGE")
    path,arm=_launched(plan,arm_sha,live=False)
    if spec.read_protected(plan["source_pin"],plan["manifest_sha256"],plan["request_id"],
                           plan["uid"],plan["gid"])!=plan["load_spec"]:
        raise ValueError("CONTROL_DOCKER_SPEC_DRIFT")
    def guard(operation):
        if o.guest_instance()!=arm["anchor"]["instance"]:raise ValueError("CONTROL_DOCKER_INSTANCE")
        consumed(plan,arm_sha)
        state=progress(plan,arm_sha)["state"]
        if state not in ("RUNNING","EXITED") or (operation in ("preflight","create","start","anchor","sampler-ready","release-sampling") and state!="RUNNING"):
            raise ValueError("CONTROL_DOCKER_HOST_STAGE_STATE")
        return True
    guard(op)
    result=docker.GuestDocker(path,plan["load_spec"],guard).operation(op,role)
    return {"spec_sha256":l.command_hash(plan),"operation":op,"role":role,"result":result}


def main():
    # Isolated interpreter cannot import sibling source before verifying it.
    # Bootstrap must use the exact protected path and verified manifest.
    if len(sys.argv)<9 or not sys.flags.isolated or not sys.dont_write_bytecode:
        raise ValueError("FIXED_CONTROL_ARGUMENTS")
    pin,manifest_sha,rid,stage,uid,gid,op=sys.argv[1:8]
    args=sys.argv[8:]
    import re
    if (not re.fullmatch(r"[0-9a-f]{40}",pin)
            or not re.fullmatch(r"[0-9a-f]{64}",manifest_sha)
            or not all(re.fullmatch(r"[1-9][0-9]{0,9}",v) for v in (uid,gid))):
        raise ValueError("FIXED_CONTROL_IDENTITY")
    root=Path("/opt/ch15-rqa")/pin
    if Path(__file__).resolve()!=root/"python/remote_qa_guest_control.py":
        raise ValueError("CONTROL_PATH")
    sys.path.insert(0,str(root/"python"))
    import remote_qa_guest_launch as l
    l.check_platform()
    if os.environ.get("WSL_DISTRO_NAME")!="Ubuntu-24.04":
        raise ValueError("CONTROL_DISTRO")
    if l.verify_bundle(pin,manifest_sha)!=root:
        raise ValueError("CONTROL_BUNDLE")
    for p in (root,*root.rglob("*")):
        l.native_root_device(p)
    load_spec=None
    if stage=="docker":
        import remote_qa_load_spec as spec
        load_spec=spec.read_protected(pin,manifest_sha,rid,int(uid),int(gid))
        # Do not open the production stage until the full collector and
        # independent recovery coordinator are integrated.
        if op!="docker-operation":raise ValueError("LOAD_CAPTURE_PATH_REQUIRED")
    plan=l.fixed_plan(pin,manifest_sha,rid,stage,int(uid),int(gid),load_spec=load_spec)
    for p in (l.STATE/rid,l.STATE/rid/"guest"):
        l.native_root_device(p)
    _,g,_,o=_modules()
    # No arbitrary executable, path, or free-form JSON arguments.
    if op=="anchor" and args==["new"]:
        result=create_anchor(rid,o.guest_instance())
    elif op=="prepare" and len(args)==2:
        result=prepare(plan,*args)
    elif op in ("start","birth","consumed","terminal","progress") and len(args)==1:
        result={"start":start,"birth":birth,"consumed":consumed,"terminal":terminal,"progress":progress}[op](plan,*args)
    elif op=="release" and len(args)==2:
        result=release(plan,*args)
    elif op=="docker-operation" and len(args)==3 and args[2] in ("none","plain","ros"):
        result=docker_operation(plan,args[0],args[1],None if args[2]=="none" else args[2])
    elif op=="seal-idle" and len(args)==1:
        result=seal_idle(plan,*args)
    elif op=="idle-chunk" and len(args)==4 and re.fullmatch(r"0|[1-9][0-9]{0,7}",args[3]):
        result=idle_chunk(plan,*args[:3],int(args[3]))
    else:
        raise ValueError("FIXED_CONTROL_OPERATION")
    sys.stdout.buffer.write(g.canonical(result))


if __name__=="__main__":
    main()
