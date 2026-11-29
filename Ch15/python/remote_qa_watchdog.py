"""Independent native recovery arbitration, with trusted restore adapter.

This module does not start WSL or change real services. The eventual
supervisor must independently arm a watcher before mutation, bind its
lifetime to the approved transaction, and prove that all owned children
have exited before granting the restore adapter. A lease is not proof
that WSL descendants are gone.
"""
import contextlib
import errno
import json
import math
import os
import time
import uuid
from pathlib import Path

import remote_qa_recovery_journal as journal

def prepare_lease(path):
    p=journal.safe_dir(path)
    if journal.read(p)["phase"]!="ARMED":
        raise ValueError("LEASE_NOT_ARMED")
    with (p/"worker.lease").open("xb") as f:
        f.write(b"0")
        f.flush()
        os.fsync(f.fileno())
    journal.flush_directory(p)

@contextlib.contextmanager
def try_lease(path):
    p=journal.safe_dir(path)
    lock=journal.plain(p/"worker.lease")
    with lock.open("r+b") as f:
        f.seek(0)
        try:
            if os.name=="nt":
                import msvcrt
                msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError as exc:
            if exc.errno not in (errno.EACCES,errno.EAGAIN,errno.EDEADLK):
                raise
            yield False
            return
        try:
            yield True
        finally:
            f.seek(0)
            if os.name=="nt":
                msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
            else:
                fcntl.flock(f,fcntl.LOCK_UN)

@contextlib.contextmanager
def worker_lease(path):
    with try_lease(path) as acquired:
        if not acquired:
            raise RuntimeError("WORKER_LEASE_BUSY")
        r=journal.read(path)
        if r["phase"]!="ARMED":
            raise RuntimeError("WORKER_PHASE_NOT_ARMED")
        if (Path(path)/"restore-attempt.json").exists():
            raise RuntimeError("RECOVERY_ALREADY_CLAIMED")
        marker(journal.safe_dir(path),"worker-claim.json",binding(r))
        yield

def binding(r):
    return {"request_id":r["request_id"],"baseline_sha256":r["baseline_sha256"],
            "worker_lease":"HELD"}

def marker(p,name,record):
    # Publish a complete exclusive marker; no half-written observer ack.
    tmp=p/("."+uuid.uuid4().hex+".tmp")
    try:
        with tmp.open("xb") as f:
            f.write((json.dumps(record,sort_keys=True)+"\n").encode("ascii"))
            f.flush()
            os.fsync(f.fileno())
        if os.name=="nt":
            # Windows rename refuses an existing destination; avoid a second
            # link removal racing an observer opening the new marker.
            os.rename(tmp,p/name)
        else:
            os.link(tmp,p/name)
        journal.flush_directory(p)
    finally:
        if tmp.exists():tmp.unlink()

def check_binding(p,name,expected):
    found=json.loads(journal.plain(p/name).read_text(encoding="ascii"))
    if found!=expected:raise ValueError("WATCHDOG_BINDING")

def await_watchdog(path,timeout_s=10,poll_s=.05):
    """Call while holding the worker lease, before consumption/mutation.

    This handshake proves observation, not continuous watcher liveness.
    A trusted supervisor must independently supervise the real watcher.
    """
    if (type(timeout_s) not in (int,float) or type(poll_s) not in (int,float)
        or not math.isfinite(timeout_s) or not math.isfinite(poll_s)
        or not 0<timeout_s<=60 or poll_s<=0):
        raise ValueError("WATCHDOG_WAIT_ARGUMENT")
    p=journal.safe_dir(path)
    r=journal.read(p)
    if r["phase"]!="ARMED":raise ValueError("WATCHDOG_PHASE")
    expected=binding(r)
    check_binding(p,"worker-claim.json",expected)
    end=time.monotonic()+timeout_s
    while True:
        try:
            check_binding(p,"watchdog-observed.json",expected)
            return
        except FileNotFoundError:
            pass
        left=end-time.monotonic()
        if left<=0:raise RuntimeError("WATCHDOG_NOT_OBSERVED")
        time.sleep(min(left,poll_s))

def watch(path,restore,timeout_s=1200,poll_s=.25,*,pre_restore=None):
    """Restore at most once, only after worker lease release.

    The trusted restore adapter must verify child-process quiescence,
    original baseline and protected state, and produce genuine evidence.
    On uncertain restore leave the exclusive attempt marker for review.
    A trusted read-only pre_restore guard runs under the released worker lease
    before consuming the exclusive restore claim. Failure to prove quiescence
    leaves the transaction blocked but does not claim a write that never began.
    An existing attempt marker always blocks automatic retry. The adapter
    must still recheck quiescence immediately before its actual dispatch.
    A live worker at deadline is HOLD; never kill an unidentified PID or
    restore concurrently. Production supervisor deadline/termination is
    a separate mandatory integration boundary.
    """
    result={"scope":"OWNER_REMOTE_QA_WATCHDOG_ARBITRATION_ONLY",
            "decision":"RECOVERY_REQUIRED","owner_environment_acceptance":False,
            "main_merge_authorized":False,"actual_lab_verified":False}
    try:
        if (type(timeout_s) not in (int,float) or type(poll_s) not in (int,float)
            or not math.isfinite(timeout_s) or not math.isfinite(poll_s)
            or timeout_s<=0 or poll_s<=0 or timeout_s>3600 or not callable(restore)
            or (pre_restore is not None and not callable(pre_restore))):
            raise ValueError("WATCHDOG_ARGUMENT")
        p=journal.safe_dir(path)
        deadline=time.monotonic()+timeout_s
        while True:
            with try_lease(p) as acquired:
                if acquired:
                    r=journal.read(p)
                    phase=r["phase"]
                    if phase in ("ARMED","APPROVAL_CONSUMED"):
                        result["decision"]="HOLD_NO_RETRY"
                        return result
                    if phase in ("RESTORED","CLOSED"):
                        result["decision"]="RESTORED_REVIEW_REQUIRED"
                        result["restore_evidence_sha256"]=r["restore_evidence_sha256"]
                        return result
                    claim=p/"restore-attempt.json"
                    if claim.exists() or claim.is_symlink():
                        raise ValueError("PREVIOUS_RESTORE_REVIEW_REQUIRED")
                    if pre_restore is not None:
                        if pre_restore(dict(r)) is not True:
                            raise ValueError("OWNED_CHILDREN_NOT_QUIESCENT")
                        if journal.read(p)!=r:
                            raise ValueError("PRE_RESTORE_JOURNAL_DRIFT")
                    # Claim before calling the adapter. A killed watchdog or
                    # failed restore is uncertain, never an automatic retry.
                    marker(p,"restore-attempt.json",{
                        "request_id":r["request_id"],"baseline_sha256":r["baseline_sha256"]})
                    witness=restore(dict(r))
                    if (not isinstance(witness,dict) or witness.get("restoration")!="VERIFIED"
                        or witness.get("protected_preserved") is not True
                        or witness.get("baseline_sha256")!=r["baseline_sha256"]
                        or not journal.hexstr(witness.get("evidence_sha256"),64)):
                        raise ValueError("RESTORE_WITNESS_INVALID")
                    journal.record_restore(p,witness["evidence_sha256"],True)
                    result["decision"]="RESTORED_REVIEW_REQUIRED"
                    result["restore_evidence_sha256"]=witness["evidence_sha256"]
                    return result
                expected=binding(journal.read(p))
                try:
                    check_binding(p,"worker-claim.json",expected)
                except FileNotFoundError:
                    # Worker holds the lease but has not published its claim.
                    pass
                else:
                    try:
                        marker(p,"watchdog-observed.json",expected)
                    except FileExistsError:
                        check_binding(p,"watchdog-observed.json",expected)
            remaining=deadline-time.monotonic()
            if remaining<=0:
                result["decision"]="WORKER_ACTIVE_REVIEW_REQUIRED"
                return result
            time.sleep(min(poll_s,remaining))
    except Exception as exc:
        result["error"]=type(exc).__name__+":"+str(exc)
        return result
