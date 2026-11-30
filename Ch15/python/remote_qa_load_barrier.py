"""Request-owned, root-published start barrier for the three load samplers.

The shared directory is native root-owned and mounted read-only in both
containers. Ready files are normal-user coordination hints, not authority
or clock evidence. The protected controller alone may publish one release.
Raw samples and independent anchor analysis remain the acceptance proof.
"""
import ctypes
import json
import os
from pathlib import Path
import re
import stat
import time
import uuid

ROLES=("host","plain","ros")
READY="ready.json"
RELEASE="release.json"
DURATION=620
WAIT_NS=240_000_000_000
LEAD_NS=5_000_000_000
MAX_LATE_NS=2_000_000_000
MAX_RECORD=4096
HEX32=re.compile(r"[0-9a-f]{32}")
HEX64=re.compile(r"[0-9a-f]{64}")
BOOT=re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


def canonical(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)+"\n").encode("ascii")


def pairs(items):
    result={}
    for k,v in items:
        if k in result:raise ValueError("BARRIER_DUPLICATE_KEY")
        result[k]=v
    return result


def boot_id():
    value=Path("/proc/sys/kernel/random/boot_id").read_text(encoding="ascii").strip()
    if not BOOT.fullmatch(value):raise ValueError("BARRIER_BOOT")
    return value


def _id(rid,boot):
    if not isinstance(rid,str) or not HEX32.fullmatch(rid) or not isinstance(boot,str) or not BOOT.fullmatch(boot):
        raise ValueError("BARRIER_IDENTITY")


def read_record(path,uid,gid,mode):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    with os.fdopen(fd,"rb") as f:
        s=os.fstat(f.fileno())
        if (not stat.S_ISREG(s.st_mode) or s.st_uid!=uid or s.st_gid!=gid
                or stat.S_IMODE(s.st_mode)!=mode or s.st_nlink!=1 or not 0<s.st_size<=MAX_RECORD):
            raise ValueError("BARRIER_RECORD_PERMISSIONS")
        raw=f.read(MAX_RECORD+1)
        after=os.fstat(f.fileno())
    if len(raw)!=s.st_size or (s.st_size,s.st_mtime_ns,s.st_ctime_ns)!=(after.st_size,after.st_mtime_ns,after.st_ctime_ns):
        raise ValueError("BARRIER_RECORD_DRIFT")
    obj=json.loads(raw.decode("ascii"),object_pairs_hook=pairs)
    if raw!=canonical(obj):raise ValueError("BARRIER_RECORD_CANONICAL")
    return obj


def _write(directory,name,obj,mode):
    raw=canonical(obj)
    if len(raw)>MAX_RECORD:raise ValueError("BARRIER_RECORD_SIZE")
    directory=Path(directory)
    tmp=directory/(".pending-"+uuid.uuid4().hex)
    fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(raw);f.flush();os.fchmod(f.fileno(),mode);os.fsync(f.fileno())
        # Atomic no-replace publication without a transient two-link file.
        # Native Linux only; unsupported renameat2 fails closed.
        rename=ctypes.CDLL(None,use_errno=True).renameat2
        rename.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint]
        rename.restype=ctypes.c_int
        if rename(-100,os.fsencode(tmp),-100,os.fsencode(directory/name),1)!=0:
            err=ctypes.get_errno();raise OSError(err,os.strerror(err),str(directory/name))
        d=os.open(directory,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:os.fsync(d)
        finally:os.close(d)
    finally:
        tmp.unlink(missing_ok=True)


def shared_dir(path):
    path=Path(path)
    s=path.lstat()
    if not stat.S_ISDIR(s.st_mode) or s.st_uid!=0 or s.st_gid!=0 or stat.S_IMODE(s.st_mode)!=0o755:
        raise ValueError("BARRIER_DIRECTORY")
    return path


def validate_ready(row,rid,role,boot,now):
    _id(rid,boot)
    if (role not in ROLES or not isinstance(row,dict)
            or set(row)!={"scope","request_id","role","boot_id","ready_ns"}
            or row["scope"]!="RQA_LOAD_READY_HINT_V1" or row["request_id"]!=rid
            or row["role"]!=role or row["boot_id"]!=boot
            or type(row["ready_ns"]) is not int or not 0<=now-row["ready_ns"]<WAIT_NS):
        raise ValueError("BARRIER_READY_HINT")
    return row


def ready_hints(outputs,rid,uid,gid):
    if set(outputs)!=set(ROLES):raise ValueError("BARRIER_ROLE_SET")
    boot=boot_id();rows={}
    for role in ROLES:
        out=Path(outputs[role]);s=out.lstat()
        if (not stat.S_ISDIR(s.st_mode) or s.st_uid!=uid or s.st_gid!=gid
                or stat.S_IMODE(s.st_mode)!=0o700):
            raise ValueError("BARRIER_OUTPUT_DIRECTORY")
        rows[role]=validate_ready(read_record(out/READY,uid,gid,0o600),rid,role,boot,time.monotonic_ns())
    return rows


def validate_release(rec,rid,boot):
    _id(rid,boot)
    if (not isinstance(rec,dict) or set(rec)!={"scope","request_id","boot_id","spec_sha256",
              "issued_ns","start_ns","duration_s","ready"}
            or rec["scope"]!="RQA_LOAD_START_V1" or rec["request_id"]!=rid or rec["boot_id"]!=boot
            or not isinstance(rec["spec_sha256"],str) or not HEX64.fullmatch(rec["spec_sha256"])
            or type(rec["duration_s"]) is not int or rec["duration_s"]!=DURATION
            or type(rec["issued_ns"]) is not int or rec["issued_ns"]<=0
            or type(rec["start_ns"]) is not int or rec["start_ns"]-rec["issued_ns"]!=LEAD_NS
            or not isinstance(rec["ready"],dict) or set(rec["ready"])!=set(ROLES)):
        raise ValueError("BARRIER_RELEASE_BINDING")
    for role in ROLES:validate_ready(rec["ready"][role],rid,role,boot,rec["issued_ns"])
    return rec


def publish_release(directory,outputs,rid,spec_sha,uid,gid,guard):
    """Trusted root caller has already checked host consume and both live IDs."""
    if os.geteuid()!=0 or os.getegid()!=0:raise ValueError("BARRIER_ROOT")
    directory=shared_dir(directory)
    if any(directory.iterdir()):raise FileExistsError("BARRIER_ALREADY_ATTEMPTED")
    if guard() is not True:raise ValueError("BARRIER_GUARD")
    ready=ready_hints(outputs,rid,uid,gid)
    now=time.monotonic_ns();boot=boot_id()
    rec={"scope":"RQA_LOAD_START_V1","request_id":rid,"boot_id":boot,
         "spec_sha256":spec_sha,"issued_ns":now,"start_ns":now+LEAD_NS,
         "duration_s":DURATION,"ready":ready}
    validate_release(rec,rid,boot)
    if guard() is not True:raise ValueError("BARRIER_GUARD")
    if time.monotonic_ns()>=rec["start_ns"]:raise TimeoutError("BARRIER_RELEASE_TOO_LATE")
    _write(directory,RELEASE,rec,0o444)
    return rec


def wait(directory,out,rid,role,tick=lambda:None):
    """Normal user only. No shell, mutable command or adjustable duration."""
    if os.getuid()==0 or os.getgid()==0 or 0 in os.getgroups():raise ValueError("BARRIER_NORMAL_USER")
    directory=shared_dir(directory);out=Path(out)
    boot=boot_id();_id(rid,boot)
    if role not in ROLES:raise ValueError("BARRIER_ROLE")
    now=time.monotonic_ns()
    ready={"scope":"RQA_LOAD_READY_HINT_V1","request_id":rid,"role":role,
           "boot_id":boot,"ready_ns":now}
    validate_ready(ready,rid,role,boot,now)
    _write(out,READY,ready,0o600)
    deadline=now+WAIT_NS
    release=None
    while time.monotonic_ns()<deadline:
        tick()
        if release is None:
            try:release=validate_release(read_record(directory/RELEASE,0,0,0o444),rid,boot)
            except FileNotFoundError:pass
            if release is not None and release["ready"][role]!=ready:
                raise ValueError("BARRIER_READY_DRIFT")
        now=time.monotonic_ns()
        if release is not None and now>=release["start_ns"]:
            if now-release["start_ns"]>MAX_LATE_NS:raise TimeoutError("BARRIER_LATE_START")
            if read_record(directory/RELEASE,0,0,0o444)!=release:
                raise ValueError("BARRIER_RELEASE_DRIFT")
            return release
        time.sleep(.05)
    raise TimeoutError("BARRIER_WAIT_DEADLINE")
