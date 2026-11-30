"""Independent read-only systemd stage birth witness for RQA-06.

No launch/stop command, no CLI, no service mutation. The production worker
must wait inside its assigned service until the separate supervisor records
this witness and releases the exact one-use dispatch gate.
"""
import re
from pathlib import Path
import subprocess
import sys

import remote_qa_guest_ownership as ownership

STAGES=("apply","verify","postflight","final","idle","docker")
PROPERTIES=("Id","ControlGroup","ActiveState","SubState","MainPID",
            "InvocationID","Type","KillMode","Delegate")


def unit_name(rid,stage):
    ownership.request_id(rid)
    if stage not in STAGES:
        raise ValueError("STAGE_NAME")
    return "ch15rqa"+rid+"-"+stage+".service"


def group_path(rid,stage):
    return "/"+ownership.group_name(rid)+"/"+unit_name(rid,stage)


def parse_unit(raw,rid,stage):
    props={}
    for line in raw.splitlines():
        k,sep,v=line.partition("=")
        if not sep or k not in PROPERTIES or k in props:
            raise ValueError("UNIT_PROPERTIES")
        props[k]=v
    if set(props)!=set(PROPERTIES):
        raise ValueError("UNIT_PROPERTIES")
    expected={"Id":unit_name(rid,stage),"ControlGroup":group_path(rid,stage),
              "ActiveState":"active","SubState":"running","Type":"exec",
              "KillMode":"control-group","Delegate":"no"}
    if any(props[k]!=v for k,v in expected.items()):
        raise ValueError("UNIT_CONTAINMENT")
    if (not re.fullmatch(r"[1-9][0-9]*",props["MainPID"])
            or not ownership.HEX32.fullmatch(props["InvocationID"])
            or props["InvocationID"]=="0"*32):
        raise ValueError("UNIT_PROCESS_IDENTITY")
    return props


def _read_unit(rid,stage):
    if sys.platform!="linux":
        raise ValueError("LINUX_REQUIRED")
    args=["/usr/bin/systemctl","show","--no-pager",
          *("--property="+p for p in PROPERTIES),"--",unit_name(rid,stage)]
    out=subprocess.run(args,capture_output=True,timeout=15,check=False,
                       env={"PATH":"/usr/bin:/bin","LC_ALL":"C"})
    if out.returncode!=0 or out.stderr.strip() or len(out.stdout)>8192:
        raise RuntimeError("UNIT_QUERY_FAILED")
    return parse_unit(out.stdout.decode("ascii"),rid,stage)


def _read_process(pid,rid,stage):
    proc=Path("/proc")/str(pid)
    before=ownership.process_start_ticks((proc/"stat").read_text(encoding="utf-8"),pid)
    cgroup=(proc/"cgroup").read_text(encoding="ascii").strip()
    after=ownership.process_start_ticks((proc/"stat").read_text(encoding="utf-8"),pid)
    if before!=after or cgroup!="0::"+group_path(rid,stage):
        raise ValueError("PROCESS_CGROUP_DRIFT")
    return before


def observe_stage(rid,stage):
    """Two independent systemd/procfs/cgroup reads; race/exit => HOLD."""
    first=_read_unit(rid,stage)
    pid=int(first["MainPID"])
    start=_read_process(pid,rid,stage)
    group=ownership.observe_group(rid)
    if group["populated"]!=1:
        raise ValueError("STAGE_NOT_POPULATED")
    if (_read_unit(rid,stage)!=first or _read_process(pid,rid,stage)!=start
            or ownership.observe_group(rid)!=group):
        raise ValueError("STAGE_BIRTH_DRIFT")
    return {"request_id":rid,"stage":stage,"unit":first["Id"],
            "invocation_id":first["InvocationID"],"pid":pid,"start_ticks":start,
            "cgroup":first["ControlGroup"],"group":group}


def verify_birth(anchor,witness):
    """Match a live unit witness to its prelaunch retained slice identity.

    This is necessary, not sufficient for authorization: the root gate and
    journal still must bind the witness to the exact immutable stage command.
    """
    keys={"request_id","stage","unit","invocation_id","pid","start_ticks","cgroup","group"}
    if not isinstance(witness,dict) or set(witness)!=keys:
        raise ValueError("STAGE_WITNESS")
    rid,stage=witness["request_id"],witness["stage"]
    if (witness["unit"]!=unit_name(rid,stage)
            or witness["cgroup"]!=group_path(rid,stage)
            or not isinstance(witness["invocation_id"],str)
            or not ownership.HEX32.fullmatch(witness["invocation_id"])
            or witness["invocation_id"]=="0"*32
            or any(type(witness[k]) is not int or witness[k]<=0 for k in ("pid","start_ticks"))):
        raise ValueError("STAGE_WITNESS_IDENTITY")
    group=witness["group"]
    if not isinstance(group,dict) or not isinstance(anchor,dict):
        raise ValueError("STAGE_GROUP_RECEIPT")
    # Reuse the strict schema validator; no assumption that the group is
    # quiescent until the actual post-stop read.
    if not ownership.group_empty(group,dict(group,populated=0)):
        return False
    return (anchor.get("populated")==0 and group.get("request_id")==rid
            and ownership.group_empty(group,anchor))


TERMINAL_PROPERTIES=("Id","InvocationID","ActiveState","SubState","MainPID",
                     "ExecMainPID","ExecMainCode","ExecMainStatus","Result",
                     "Type","KillMode","Delegate","RemainAfterExit")


def parse_completion(raw,birth):
    """Require natural successful exit of the exact observed invocation."""
    rid,stage=birth["request_id"],birth["stage"]
    if not verify_birth(dict(birth["group"],populated=0),birth):
        raise ValueError("TERMINAL_BIRTH")
    props={}
    for line in raw.splitlines():
        k,sep,v=line.partition("=")
        if not sep or k not in TERMINAL_PROPERTIES or k in props:
            raise ValueError("TERMINAL_PROPERTIES")
        props[k]=v
    if set(props)!=set(TERMINAL_PROPERTIES):
        raise ValueError("TERMINAL_PROPERTIES")
    expected={"Id":unit_name(rid,stage),"InvocationID":birth["invocation_id"],
              "ActiveState":"active","SubState":"exited","MainPID":"0",
              "ExecMainPID":str(birth["pid"]),"ExecMainCode":"1","ExecMainStatus":"0",
              "Result":"success","Type":"exec","KillMode":"control-group","Delegate":"no",
              "RemainAfterExit":"yes"}
    if props!=expected:
        raise ValueError("TERMINAL_NOT_NATURAL_EXIT0")
    return props


def _read_completion(birth):
    if sys.platform!="linux":
        raise ValueError("LINUX_REQUIRED")
    args=["/usr/bin/systemctl","show","--no-pager",
          *("--property="+p for p in TERMINAL_PROPERTIES),"--",
          unit_name(birth["request_id"],birth["stage"])]
    out=subprocess.run(args,capture_output=True,timeout=15,check=False,
                       env={"PATH":"/usr/bin:/bin","LC_ALL":"C"})
    if out.returncode!=0 or out.stderr.strip() or len(out.stdout)>8192:
        raise RuntimeError("TERMINAL_QUERY_FAILED")
    return parse_completion(out.stdout.decode("ascii"),birth)


def observe_completion(birth):
    """Read-only witness. A stop/kill/timeout is not natural stage success."""
    first=_read_completion(birth)
    group=ownership.observe_group(birth["request_id"])
    if not ownership.group_empty(birth["group"],group):
        raise ValueError("TERMINAL_GROUP_NOT_EMPTY")
    if _read_completion(birth)!=first or ownership.observe_group(birth["request_id"])!=group:
        raise ValueError("TERMINAL_DRIFT")
    return {"request_id":birth["request_id"],"stage":birth["stage"],
            "invocation_id":birth["invocation_id"],"exitcode":0,
            "properties":first,"group":group}


def validate_completion(birth,witness):
    """Pure receipt validation on either native host; not a live observation."""
    keys={"request_id","stage","invocation_id","exitcode","properties","group"}
    if (not isinstance(witness,dict) or set(witness)!=keys
            or witness["request_id"]!=birth["request_id"]
            or witness["stage"]!=birth["stage"]
            or witness["invocation_id"]!=birth["invocation_id"]
            or type(witness["exitcode"]) is not int or witness["exitcode"]!=0):
        raise ValueError("TERMINAL_RECEIPT_BINDING")
    props=witness["properties"]
    if (not isinstance(props,dict) or set(props)!=set(TERMINAL_PROPERTIES)
            or any(not isinstance(v,str) or "\n" in v or "\r" in v for v in props.values())):
        raise ValueError("TERMINAL_RECEIPT_PROPERTIES")
    parse_completion("\n".join(k+"="+props[k] for k in TERMINAL_PROPERTIES),birth)
    if not ownership.group_empty(birth["group"],witness["group"]):
        raise ValueError("TERMINAL_GROUP_NOT_EMPTY")
    return witness
