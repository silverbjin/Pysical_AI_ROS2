"""Durable RQA-05 state journal, not a watchdog or a service mutator.

A trusted local supervisor owns the directory. Never expose it as a remote
writable path. A separate watchdog can observe the journal after process loss.
An observer must not turn a missing or malformed marker into permission to retry.
"""
import contextlib
import errno
import json
import os
from pathlib import Path
import re
import stat
import time
import uuid

SCHEMA="ch15.rqa-recovery-journal.v1"
PIN="e9ca48d2a83aabe2bdd185f90f565aeeba4fc3f4"
CANDIDATE="0816a5d116063fd0816c3de50d3a00a4fe0043cb"
PHASES=("ARMED","APPROVAL_CONSUMED","MUTATION_POSSIBLE","RESTORED","CLOSED")

def hexstr(x,n):
    return isinstance(x,str) and re.fullmatch("[0-9a-f]{%d}"%n,x) is not None

def plain(path,directory=False):
    p=Path(path)
    s=p.lstat()
    if p.is_symlink() or getattr(s,"st_file_attributes",0)&1024:
        raise ValueError("REPARSE_POINT")
    if not (stat.S_ISDIR(s.st_mode) if directory else stat.S_ISREG(s.st_mode)):
        raise ValueError("UNSAFE_PATH_TYPE")
    return p

def safe_dir(path):
    p=Path(path).absolute()
    for q in reversed((p,*p.parents)):
        plain(q,True)
    return p

def flush_directory(p):
    # Windows does not provide a portable Python directory fsync.
    # Process-crash durability is tested; sudden power-loss durability is not.
    if os.name!="nt":
        fd=os.open(str(p),os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)

def publish(p,record):
    tmp=p/("."+uuid.uuid4().hex+".tmp")
    try:
        with tmp.open("xb") as f:
            f.write((json.dumps(record,sort_keys=True)+"\n").encode("ascii"))
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp,p/"state.json")
        flush_directory(p)
    finally:
        if tmp.exists():tmp.unlink()

def _read_unlocked(p):
    p=safe_dir(p)
    r=json.loads(plain(p/"state.json").read_text(encoding="ascii"))
    if not isinstance(r,dict) or set(r)!={"schema","request_id","baseline_sha256","runner_pin","candidate_pin","phase","restore_evidence_sha256","protected_preserved"}:
        raise ValueError("JOURNAL_FIELDS")
    if (r["schema"]!=SCHEMA or not hexstr(p.name,32) or r["request_id"]!=p.name
        or not hexstr(r["baseline_sha256"],64) or r["runner_pin"]!=PIN
        or r["candidate_pin"]!=CANDIDATE or r["phase"] not in PHASES):
        raise ValueError("JOURNAL_IDENTITY")
    if r["phase"] in ("RESTORED","CLOSED"):
        if not hexstr(r["restore_evidence_sha256"],64) or r["protected_preserved"] is not True:
            raise ValueError("RESTORE_WITNESS_MISSING")
    elif r["restore_evidence_sha256"] is not None or r["protected_preserved"] is not None:
        raise ValueError("PREMATURE_RESTORE_WITNESS")
    return r

@contextlib.contextmanager
def locked(p):
    # Windows replacement of an open file can fail with WinError 5/32.
    # Readers and writers use the SAME bounded lock, not a blind retry of
    # the state transition. An outside uncooperative reader still fails closed.
    p=safe_dir(p)
    lock=plain(p/"state.lock")
    deadline=time.monotonic()+5
    with lock.open("r+b") as f:
        while True:
            f.seek(0)
            try:
                if os.name=="nt":
                    import msvcrt
                    msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
                else:
                    import fcntl
                    fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
                break
            except OSError as exc:
                if exc.errno not in (errno.EACCES,errno.EAGAIN,errno.EDEADLK):raise
                left=deadline-time.monotonic()
                if left<=0:raise TimeoutError("JOURNAL_LOCK_TIMEOUT") from exc
                time.sleep(min(.025,left))
        try:yield
        finally:
            f.seek(0)
            if os.name=="nt":msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
            else:fcntl.flock(f,fcntl.LOCK_UN)

def read(p):
    p=safe_dir(p)
    with locked(p):
        return _read_unlocked(p)

def arm(root,request_id,baseline_sha256):
    root=safe_dir(root)
    if not hexstr(request_id,32) or not hexstr(baseline_sha256,64):
        raise ValueError("JOURNAL_REQUEST")
    p=root/request_id
    # Never delete an incomplete prior claim or reuse a terminal request ID.
    p.mkdir(mode=0o700,exist_ok=False)
    flush_directory(root)
    with (p/"state.lock").open("xb") as f:
        f.write(b"0")
        f.flush()
        os.fsync(f.fileno())
    publish(p,{"schema":SCHEMA,"request_id":request_id,"baseline_sha256":baseline_sha256,
               "runner_pin":PIN,"candidate_pin":CANDIDATE,"phase":"ARMED",
               "restore_evidence_sha256":None,"protected_preserved":None})
    return p

def advance(p,phase):
    p=safe_dir(p)
    with locked(p):
        r=_read_unlocked(p)
        if {"ARMED":"APPROVAL_CONSUMED","APPROVAL_CONSUMED":"MUTATION_POSSIBLE","RESTORED":"CLOSED"}.get(r["phase"])!=phase:
            raise ValueError("JOURNAL_TRANSITION")
        r["phase"]=phase
        publish(p,r)

def record_restore(p,evidence_sha256,protected_preserved):
    """Caller must independently verify restoration before providing witness."""
    if not hexstr(evidence_sha256,64) or protected_preserved is not True:
        raise ValueError("RESTORE_NOT_VERIFIED")
    p=safe_dir(p)
    with locked(p):
        r=_read_unlocked(p)
        if r["phase"]!="MUTATION_POSSIBLE":raise ValueError("JOURNAL_TRANSITION")
        r.update(phase="RESTORED",restore_evidence_sha256=evidence_sha256,protected_preserved=True)
        publish(p,r)

def inspect(p):
    result={"scope":"OWNER_REMOTE_QA_RECOVERY_JOURNAL_ONLY","decision":"RECOVERY_REQUIRED",
            "owner_environment_acceptance":False,"main_merge_authorized":False}
    try:
        r=read(p)
        result["phase"]=r["phase"]
        result["decision"]={"ARMED":"HOLD_NO_RETRY","APPROVAL_CONSUMED":"HOLD_NO_RETRY",
             "MUTATION_POSSIBLE":"RECOVERY_REQUIRED","RESTORED":"RESTORED_REVIEW_REQUIRED",
             "CLOSED":"CLOSED_REVIEW_REQUIRED"}[r["phase"]]
    except (OSError,ValueError,TypeError,KeyError) as exc:
        result["error"]=type(exc).__name__
    return result
