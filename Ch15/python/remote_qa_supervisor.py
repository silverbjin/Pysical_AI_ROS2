"""Local process supervisor integrating RQA qualification and recovery.

Trusted local Python backend only; never load a backend or a command from
remote JSON. No live WSL backend or remote CLI is registered. The native
integration tests use a disposable service fixture and the fixed restore
adapter's test transport. Direct child handles are not a WSL child census.
"""
import math
import os
import threading
from multiprocessing.connection import wait
import multiprocessing as mp
import time
from pathlib import Path

import remote_qa_qualification as qualification
import remote_qa_recovery_journal as journal
import remote_qa_watchdog as watchdog
from remote_qa_restore_adapter import read_json

POLL=.05

def wait_until(predicate,seconds):
    deadline=time.monotonic()+seconds
    while True:
        if predicate():return True
        left=deadline-time.monotonic()
        if left<=0:return False
        time.sleep(min(POLL,left))

def stop_worker_on_supervisor_loss():
    """The spawned worker owns only itself; never signal a recycled PID.

    A parent sentinel is an OS process/pipe handle, not a heartbeat or a
    guessed PID. If the native supervisor dies, stop this worker even while
    its Python control flow is blocked. The independent watchdog must still
    prove guest descendants quiescent before restoration. This does not
    prove survival of a shared Windows Task Scheduler job or power loss.
    """
    parent=mp.parent_process()
    if parent is None:raise RuntimeError("WORKER_PARENT_HANDLE_REQUIRED")
    sentinel=parent.sentinel
    def monitor():
        try:
            wait([sentinel])
        except Exception:
            # Unverifiable supervision is unsafe for this worker too.
            os._exit(72)
        os._exit(71)
    threading.Thread(target=monitor,name="rqa-parent-sentinel",daemon=True).start()

def worker_main(p,ready,approval,backend,start_gate,recovery_timeout):
    stop_worker_on_supervisor_loss()
    p=Path(p)
    lease=watchdog.worker_lease(p)
    lease.__enter__()
    held=True
    def release():
        nonlocal held
        if held:
            held=False
            lease.__exit__(None,None,None)
    def arm():
        watchdog.await_watchdog(p,timeout_s=10)
        if not start_gate.wait(10):raise RuntimeError("SUPERVISOR_START_GATE_TIMEOUT")
        return {"ok":True,"independent":True}
    def consume():
        journal.advance(p,"APPROVAL_CONSUMED")
        return {"ok":True,"durable":True}
    def apply():
        journal.advance(p,"MUTATION_POSSIBLE")
        return backend.apply(p)
    def restore():
        # The independent watcher is the sole restoration dispatcher.
        # Release only after the worker has returned from its owned work.
        release()
        f=p/"watchdog-result.json"
        if not wait_until(f.exists,recovery_timeout):
            raise RuntimeError("WATCHDOG_RESULT_TIMEOUT")
        r=read_json(f)
        state=journal.read(p)
        if (r.get("decision")!="RESTORED_REVIEW_REQUIRED" or state["phase"]!="RESTORED"
            or r.get("restore_evidence_sha256")!=state["restore_evidence_sha256"]):
            raise RuntimeError("WATCHDOG_RESTORE_NOT_VERIFIED")
        return {"ok":True,"restoration":"VERIFIED","protected_preserved":True}
    adapters={"arm":arm,"consume_approval":consume,
        "recheck":lambda:backend.recheck(p),"apply":apply,
        "restart":lambda:backend.restart(p),"collect":lambda:backend.collect(p),
        "restore":restore,"disarm":lambda:{"ok":True}}
    try:
        result=qualification.run_protocol(ready,approval,adapters)
        watchdog.marker(p,"worker-result.json",result)
    finally:
        release()

def watcher_main(p,backend,timeout):
    p=Path(p)
    def restore(record):
        if backend.quiescent(p) is not True:
            raise ValueError("OWNED_CHILDREN_NOT_QUIESCENT")
        # The live backend must bind this to the fixed restore-only adapter;
        # fixture tests execute that same adapter with a fake transport.
        return backend.restore(p,record)
    # Test-only native binding: do not consume a restore attempt while a
    # descendant is still live. Recheck again inside restore before dispatch.
    r=watchdog.watch(p,restore,timeout_s=timeout,poll_s=POLL,
                     pre_restore=lambda record:backend.quiescent(p) is True)
    watchdog.marker(p,"watchdog-result.json",r)

def owned_stop(proc):
    """Only the process handle this invocation actually created."""
    if proc is None:return
    if proc.pid is not None and proc.is_alive():
        proc.kill()
        proc.join(5)
        if proc.is_alive():raise RuntimeError("OWNED_PROCESS_STOP_UNVERIFIED")
    elif proc.pid is not None:
        proc.join()

def prior_clear(root):
    # Keep prior evidence. Any uncertain or nonterminal request blocks a new
    # transaction, even if a different approval ID is presented.
    for p in root.iterdir():
        if p.name=="state.lock":continue
        if not journal.hexstr(p.name,32):raise ValueError("UNREVIEWED_STATE_ENTRY")
        if journal.read(p)["phase"]!="CLOSED":
            raise ValueError("PRIOR_TRANSACTION_REVIEW_REQUIRED")

def run_supervisor(root,ready,approval,backend,worker_timeout_s=1800,recovery_timeout_s=180):
    result={"scope":"RQA_SUPERVISOR_NATIVE_INTEGRATION_ONLY","decision":"HOLD",
        "owner_environment_acceptance":False,"main_merge_authorized":False,
        "actual_lab_verified":False,"worker_timed_out":False}
    try:
        qualification.validate(ready,approval)
        for value in (worker_timeout_s,recovery_timeout_s):
            if type(value) not in (int,float) or not math.isfinite(value) or not 0<value<=3000:
                raise ValueError("SUPERVISOR_TIMEOUT")
        if worker_timeout_s+recovery_timeout_s>3500:raise ValueError("SUPERVISOR_TOTAL_TIMEOUT")
        root=journal.safe_dir(root)
        try:
            with (root/"state.lock").open("xb") as f:f.write(b"0")
        except FileExistsError:pass
        # This root is dedicated private state, not a remote writable path.
        with journal.locked(root):
            prior_clear(root)
            p=journal.arm(root,approval["request_id"],ready["baseline_sha256"])
            watchdog.prepare_lease(p)
            backend.prepare(p)
            return _run(p,ready,approval,backend,worker_timeout_s,recovery_timeout_s,result)
    except Exception as exc:
        result["error"]=type(exc).__name__+":"+str(exc)
        return result

def _run(p,ready,approval,backend,worker_timeout,recovery_timeout,result):
    ctx=mp.get_context("spawn")
    gate=ctx.Event()
    worker=ctx.Process(target=worker_main,args=(p,ready,approval,backend,gate,recovery_timeout))
    watcher=None
    deadline=time.monotonic()+worker_timeout
    try:
        worker.start()
        result["worker_pid"]=worker.pid
        claim=p/"worker-claim.json"
        if not wait_until(lambda:claim.exists() or not worker.is_alive(),min(10,worker_timeout)):
            raise RuntimeError("WORKER_CLAIM_TIMEOUT")
        if not claim.exists() or not worker.is_alive():
            raise RuntimeError("WORKER_NOT_READY")
        watcher=ctx.Process(target=watcher_main,args=(p,backend,worker_timeout+recovery_timeout+5))
        watcher.start()
        result["watchdog_pid"]=watcher.pid
        observed=p/"watchdog-observed.json"
        if not wait_until(lambda:observed.exists() or not watcher.is_alive() or not worker.is_alive(),min(10,worker_timeout)):
            raise RuntimeError("WATCHDOG_HANDSHAKE_TIMEOUT")
        if not observed.exists() or not watcher.is_alive() or not worker.is_alive():
            raise RuntimeError("WATCHDOG_NOT_LIVE")
        watchdog.check_binding(p,"watchdog-observed.json",watchdog.binding(journal.read(p)))
        gate.set()
        # Monitor actual handles, not recycled PID numbers or stale ack files.
        while worker.is_alive():
            if not watcher.is_alive():
                # Normal restore may have completed before worker reads result.
                if (p/"watchdog-result.json").exists() and journal.read(p)["phase"]=="RESTORED":
                    pass
                elif journal.read(p)["phase"] in ("ARMED","APPROVAL_CONSUMED") and (p/"worker-result.json").exists():
                    pass
                else:
                    result["watchdog_lost"]=True
                    owned_stop(worker)
                    break
            if time.monotonic()>=deadline:
                result["worker_timed_out"]=True
                owned_stop(worker)
                break
            worker.join(POLL)
        worker.join(5)
        if worker.is_alive():raise RuntimeError("WORKER_EXIT_UNVERIFIED")
        result["worker_exitcode"]=worker.exitcode
        # A crash releases the worker lease. Allow the independent watcher
        # its own recovery interval, rather than killing it with the worker.
        watcher.join(recovery_timeout)
        if watcher.is_alive():
            result["watchdog_timed_out"]=True
            # This supervisor is currently native fixture only. A live
            # service recovery task needs its own independent durable lifetime.
            owned_stop(watcher)
            result["decision"]="RECOVERY_REQUIRED"
            return result
        result["watchdog_exitcode"]=watcher.exitcode
        r=journal.read(p)
        if r["phase"]=="RESTORED" and watcher.exitcode==0:
            witness=read_json(p/"watchdog-result.json")
            if witness.get("decision")!="RESTORED_REVIEW_REQUIRED" or witness.get("restore_evidence_sha256")!=r["restore_evidence_sha256"]:
                raise RuntimeError("WATCHDOG_WITNESS_MISMATCH")
            if backend.quiescent(p) is not True:
                raise RuntimeError("OWNED_CHILDREN_NOT_QUIESCENT")
            journal.advance(p,"CLOSED")
            result["restoration"]="VERIFIED"
            if (worker.exitcode==0 and not result["worker_timed_out"] and not result.get("watchdog_lost")
                and (p/"worker-result.json").exists()):
                wr=read_json(p/"worker-result.json")
                result["worker_decision"]=wr.get("decision")
                if wr.get("decision")=="CANDIDATE_REVIEW_REQUIRED":
                    result["decision"]="CANDIDATE_REVIEW_REQUIRED"
        elif r["phase"]=="MUTATION_POSSIBLE":
            result["decision"]="RECOVERY_REQUIRED"
        return result
    except Exception as exc:
        result["error"]=type(exc).__name__+":"+str(exc)
        try:
            owned_stop(worker)
            # Let the watcher finish recovery when possible.
            if watcher is not None and watcher.pid is not None:
                watcher.join(recovery_timeout)
                if watcher.is_alive():owned_stop(watcher)
        except Exception as stop_error:
            result["stop_error"]=str(stop_error)
        result["decision"]="RECOVERY_REQUIRED" if journal.inspect(p).get("phase") in ("MUTATION_POSSIBLE","RESTORED") else "HOLD"
        return result
    finally:
        for proc in (worker,watcher):
            if proc is not None and proc.pid is not None and not proc.is_alive():proc.close()
