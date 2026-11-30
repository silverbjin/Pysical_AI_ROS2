"""Root-only guest stage gate, no command dispatch or remote CLI.

The stage process must consume the exact one-use release inside its assigned
systemd service, before exec. The independent supervisor must durably bind
the arm/birth/release to the Windows journal BEFORE authorizing release.
The guest /run state is intentionally boot-local; it is not a substitute for
the durable host recovery journal. No service/clock/Docker write occurs here.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import time
import uuid

import remote_qa_guest_ownership as ownership
import remote_qa_guest_service as service

ROOT=Path("/run/ch15-rqa")
HEX40=re.compile(r"[0-9a-f]{40}")
MAX_RECORD=65536


def digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def canonical(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True,
                       allow_nan=False)+"\n").encode("ascii")


def unique_pairs(pairs):
    obj={}
    for k,v in pairs:
        if k in obj:
            raise ValueError("DUPLICATE_GATE_KEY")
        obj[k]=v
    return obj


def require_root():
    if os.name!="posix" or not hasattr(os,"geteuid") or os.geteuid()!=0 or os.getegid()!=0:
        raise ValueError("ROOT_GATE_REQUIRED")


def safe_dir(path):
    info=path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or info.st_gid!=0 or stat.S_IMODE(info.st_mode)!=0o700:
        raise ValueError("GATE_DIR_PERMISSIONS")
    return path


def open_gate(rid,stage,create=False):
    require_root()
    service.unit_name(rid,stage)
    # ROOT is a fixed trusted /run child. No path is accepted from a request.
    if create:
        ROOT.mkdir(mode=0o700,exist_ok=True)
    root=safe_dir(ROOT)
    request=root/rid
    if create:
        request.mkdir(mode=0o700,exist_ok=True)
    safe_dir(request)
    gate=request/stage
    if create:
        gate.mkdir(mode=0o700,exist_ok=False)
    return safe_dir(gate)


def sync_dir(path):
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def publish(path,name,obj):
    safe_dir(path)
    data=canonical(obj)
    if len(data)>MAX_RECORD:
        raise ValueError("GATE_RECORD_SIZE")
    temp=path/(".pending-"+uuid.uuid4().hex)
    fd=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    try:
        with os.fdopen(fd,"wb") as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        # Exclusive atomic publication. Existing records are never replaced.
        os.link(temp,path/name,follow_symlinks=False)
        sync_dir(path)
    finally:
        temp.unlink(missing_ok=True)
        sync_dir(path)


def read(path,name):
    safe_dir(path)
    fd=os.open(path/name,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as src:
        s=os.fstat(src.fileno())
        if (not stat.S_ISREG(s.st_mode) or s.st_uid!=0 or s.st_gid!=0
                or stat.S_IMODE(s.st_mode)!=0o600 or s.st_size>MAX_RECORD):
            raise ValueError("GATE_RECORD_PERMISSIONS")
        data=src.read(MAX_RECORD+1)
    obj=json.loads(data.decode("ascii"),object_pairs_hook=unique_pairs)
    if len(data)>MAX_RECORD or canonical(obj)!=data:
        raise ValueError("GATE_RECORD_CANONICAL")
    return obj


def validate_arm(arm,rid,stage):
    keys={"scope","request_id","stage","source_pin","baseline_sha256","approval_sha256",
          "command_sha256","anchor","expires_ns"}
    if (not isinstance(arm,dict) or set(arm)!=keys or arm["scope"]!="RQA_GUEST_STAGE_GATE_V1"
            or arm["request_id"]!=rid or arm["stage"]!=stage):
        raise ValueError("GATE_ARM_SCHEMA")
    service.unit_name(rid,stage)
    if not isinstance(arm["source_pin"],str) or not HEX40.fullmatch(arm["source_pin"]):
        raise ValueError("GATE_PIN")
    for k in ("baseline_sha256","approval_sha256","command_sha256"):
        if not isinstance(arm[k],str) or not ownership.HEX64.fullmatch(arm[k]):
            raise ValueError("GATE_HASH")
    anchor=arm["anchor"]
    if (not isinstance(anchor,dict) or anchor.get("request_id")!=rid
            or not ownership.group_empty(dict(anchor,populated=1),anchor)):
        raise ValueError("GATE_ANCHOR")
    if anchor["instance"]!=ownership.guest_instance():
        raise ValueError("GATE_INSTANCE")
    if type(arm["expires_ns"]) is not int or time.monotonic_ns()>=arm["expires_ns"]:
        raise ValueError("GATE_EXPIRED")
    return arm


def prepare(rid,stage,source_pin,baseline_sha256,approval_sha256,command_sha256,ttl=90):
    if type(ttl) is not int or not 1<=ttl<=120:
        raise ValueError("GATE_TTL")
    require_root()
    anchor=ownership.observe_group(rid)
    arm={"scope":"RQA_GUEST_STAGE_GATE_V1","request_id":rid,"stage":stage,
         "source_pin":source_pin,"baseline_sha256":baseline_sha256,"approval_sha256":approval_sha256,
         "command_sha256":command_sha256,"anchor":anchor,
         "expires_ns":time.monotonic_ns()+ttl*1000000000}
    validate_arm(arm,rid,stage)
    path=open_gate(rid,stage,create=True)
    publish(path,"armed.json",arm)
    return arm


def current_arm(path,rid,stage,expected_arm_sha):
    arm=validate_arm(read(path,"armed.json"),rid,stage)
    if digest(arm)!=expected_arm_sha:
        raise ValueError("GATE_ARM_DRIFT")
    return arm


def record_birth(rid,stage,expected_arm_sha):
    path=open_gate(rid,stage)
    arm=current_arm(path,rid,stage,expected_arm_sha)
    witness=service.observe_stage(rid,stage)
    if not service.verify_birth(arm["anchor"],witness):
        raise ValueError("GATE_BIRTH")
    birth={"arm_sha256":expected_arm_sha,"witness":witness}
    publish(path,"birth.json",birth)
    return birth


def current_birth(path,arm,expected_arm_sha,expected_birth_sha):
    birth=read(path,"birth.json")
    if (not isinstance(birth,dict) or set(birth)!={"arm_sha256","witness"}
            or birth["arm_sha256"]!=expected_arm_sha or digest(birth)!=expected_birth_sha
            or not service.verify_birth(arm["anchor"],birth["witness"])
            or service.observe_stage(arm["request_id"],arm["stage"])!=birth["witness"]):
        raise ValueError("GATE_BIRTH_DRIFT")
    return birth


def release(rid,stage,expected_arm_sha,expected_birth_sha):
    """Trusted independent caller only, AFTER its durable host claim."""
    path=open_gate(rid,stage)
    arm=current_arm(path,rid,stage,expected_arm_sha)
    current_birth(path,arm,expected_arm_sha,expected_birth_sha)
    receipt={"arm_sha256":expected_arm_sha,"birth_sha256":expected_birth_sha,
             "command_sha256":arm["command_sha256"]}
    publish(path,"release.json",receipt)
    return receipt


def consume(rid,stage,expected_arm_sha,expected_command_sha):
    """Only the actual systemd MainPID may consume; exclusive before exec."""
    path=open_gate(rid,stage)
    arm=current_arm(path,rid,stage,expected_arm_sha)
    if arm["command_sha256"]!=expected_command_sha:
        raise ValueError("GATE_COMMAND_DRIFT")
    receipt=read(path,"release.json")
    if (not isinstance(receipt,dict) or set(receipt)!={"arm_sha256","birth_sha256","command_sha256"}
            or receipt["arm_sha256"]!=expected_arm_sha or receipt["command_sha256"]!=expected_command_sha):
        raise ValueError("GATE_RELEASE_DRIFT")
    birth=current_birth(path,arm,expected_arm_sha,receipt["birth_sha256"])
    if birth["witness"]["pid"]!=os.getpid():
        raise ValueError("GATE_NOT_MAINPID")
    # Revalidate deadline immediately before consuming the one-use release.
    validate_arm(arm,rid,stage)
    consumed={"release_sha256":digest(receipt),"birth_sha256":receipt["birth_sha256"],
              "command_sha256":expected_command_sha}
    publish(path,"consumed.json",consumed)
    return consumed
