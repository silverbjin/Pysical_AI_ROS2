"""Local-only fixed WSL restoration transport. Not a remote request operation.

The supervisor must supply an independently verified owned-child census and
a protected state directory. No CLI or remote-configured argv exists here.
No deployment until actual owner qualification readiness and approval.
"""
import hashlib
import json
import ntpath
import os
from pathlib import Path, PurePosixPath
import re

import remote_qa_recovery_journal as journal
from remote_qa_runner import verify_pinned_bundle, run_fixed
from remote_qa_watchdog import marker

DISTRO="Ubuntu-24.04"
TRANSACTION_SHA256="b61f58567766d79eccd14eae70d86dbb7815f8a69dcc58ffc8f81ae004c7edbc"
ACTIVE={"LoadState":"loaded","ActiveState":"active","SubState":"running","UnitFileState":"enabled"}

def sha(p):
    return hashlib.sha256(journal.plain(p).read_bytes()).hexdigest()

def read_json(p):
    return json.loads(journal.plain(p).read_bytes())

def active_state(s):
    return (isinstance(s,dict) and all(s.get(k)==v for k,v in ACTIVE.items())
            and isinstance(s.get("MainPID"),str) and s["MainPID"].isdigit()
            and int(s["MainPID"])>0)

def checked_transport(transport,args,timeout,label):
    r=transport(args,timeout)
    if (not isinstance(r,dict) or r.get("returncode")!=0
            or r.get("timed_out") is not False or r.get("truncated") is not False
            or not isinstance(r.get("stdout"),str) or not isinstance(r.get("stderr"),str)
            or r["stderr"].strip()):
        raise RuntimeError(label)
    return r["stdout"]

def translate(wsl,path,transport):
    # Require the known standard drive mount mapping. No custom mount or
    # user-controlled Linux path. The POSIX fixture path is for native CI only.
    drive,tail=ntpath.splitdrive(str(path))
    if drive:
        if not re.fullmatch(r"[A-Za-z]:",drive):
            raise ValueError("WSL_PATH_DRIVE")
        expected="/mnt/"+drive[0].lower()+"/"+tail.replace("\\","/").lstrip("/")
    elif os.name!="nt":
        expected="/mnt/c/"+tail.replace("\\","/").lstrip("/")
    else:
        raise ValueError("WSL_PATH_DRIVE")
    raw=checked_transport(transport,[wsl,"--distribution",DISTRO,"--exec",
        "/usr/bin/wslpath","-a","-u",str(path)],30,"WSL_PATH_TRANSPORT")
    actual=raw.rstrip("\r\n")
    if (actual!=expected or any(ord(c)<32 for c in actual)
            or ".." in PurePosixPath(actual).parts
            or not actual.startswith("/mnt/")):
        raise ValueError("WSL_PATH_MISMATCH")
    return actual

def verify_baseline(p,record):
    guest=journal.safe_dir(p/"guest")
    original=guest/"original.json"
    if sha(original)!=record["baseline_sha256"]:
        raise ValueError("BASELINE_HASH_MISMATCH")
    base=read_json(original)
    if (not isinstance(base,dict) or set(base)!={"state","config","instance","protected","provenance","install_links"}
            or not active_state(base["state"])):
        raise ValueError("BASELINE_SCHEMA")
    c=base["config"]
    if not isinstance(c,dict) or not isinstance(c.get("dropins"),list):
        raise ValueError("BASELINE_CONFIG")
    for i,rec in enumerate([c["fragment_record"]]+c["dropins"]):
        name="unit-file.backup" if i==0 else "dropin-%d.backup"%i
        if not journal.hexstr(rec.get("sha256"),64) or sha(guest/name)!=rec["sha256"]:
            raise ValueError("BACKUP_HASH_MISMATCH")
    attempt=read_json(guest/"apply-attempt.json")
    if attempt!={"attempted":True,"instance":base["instance"]}:
        raise ValueError("OWNED_MUTATION_NOT_PROVED")
    return guest,base

def _restore(install,p,record,wsl,quiescent,transport):
    """Internal native test seam; production uses only fixed paths/transport."""
    p=journal.safe_dir(p)
    install=journal.safe_dir(install)
    if journal.read(p)!=record or record["phase"]!="MUTATION_POSSIBLE":
        raise ValueError("JOURNAL_NOT_OWNED_MUTATION")
    claim=read_json(p/"restore-attempt.json")
    if claim!={"request_id":record["request_id"],"baseline_sha256":record["baseline_sha256"]}:
        raise ValueError("RESTORE_CLAIM_MISMATCH")
    if quiescent() is not True:
        raise ValueError("OWNED_CHILDREN_NOT_QUIESCENT")
    source=install/"bundle/scripts/guest_timesyncd_transaction.py"
    journal.safe_dir(source.parent)
    if sha(source)!=TRANSACTION_SHA256:
        raise ValueError("TRANSACTION_HASH_MISMATCH")
    manifest=journal.plain(install/"remote_qa_bundle_manifest.json")
    verify_pinned_bundle(install/"bundle",manifest)
    guest,base=verify_baseline(p,record)
    for q in (p/"restore-dispatch.json",guest/"restored.json",guest/"restore-attempt.json"):
        if q.exists() or q.is_symlink():
            raise ValueError("PREVIOUS_RESTORE_REVIEW_REQUIRED")
    linux_source=translate(wsl,source,transport)
    linux_guest=translate(wsl,guest,transport)
    # Recheck immediately before issuing the sole writable operation.
    if quiescent() is not True:
        raise ValueError("OWNED_CHILDREN_NOT_QUIESCENT")
    if journal.read(p)!=record or sha(source)!=TRANSACTION_SHA256:
        raise ValueError("PRE_DISPATCH_DRIFT")
    verify_pinned_bundle(install/"bundle",manifest)
    verify_baseline(p,record)
    marker(p,"restore-dispatch.json",{"request_id":record["request_id"],
        "baseline_sha256":record["baseline_sha256"],"source_sha256":TRANSACTION_SHA256})
    checked_transport(transport,[wsl,"--distribution",DISTRO,"--user","root","--exec",
        "/usr/bin/python3","-I","-B",linux_source,"restore",linux_guest],120,"RESTORE_TRANSPORT_FAILED")
    if sha(source)!=TRANSACTION_SHA256:
        raise ValueError("TRANSACTION_HASH_CHANGED")
    verify_pinned_bundle(install/"bundle",manifest)
    verify_baseline(p,record)
    receipt=read_json(guest/"restored.json")
    state=receipt.get("state",{})
    if (receipt.get("restoration")!="VERIFIED" or not active_state(state)
        or {k:v for k,v in state.items() if k!="MainPID"}!={k:v for k,v in base["state"].items() if k!="MainPID"}
        or receipt.get("config")!=base["config"] or receipt.get("protected")!=base["protected"]):
        raise ValueError("RESTORE_RECEIPT_MISMATCH")
    return {"restoration":"VERIFIED","protected_preserved":True,
        "baseline_sha256":record["baseline_sha256"],"evidence_sha256":sha(guest/"restored.json")}

def restore_owned_transaction(record,quiescent):
    """Trusted local supervisor only. Not exposed in the installed Broker.

    No arbitrary path/command supplied by a remote request. Supervisor
    authorization, ACL verification and actual child-quiescence witness
    remain mandatory before connecting this function to a real transaction.
    """
    if os.name!="nt" or not isinstance(record,dict) or not journal.hexstr(record.get("request_id"),32):
        raise ValueError("LOCAL_WINDOWS_TRANSACTION_REQUIRED")
    install=Path(os.environ["ProgramData"])/"Ch15RemoteQA"
    p=Path(os.environ["LOCALAPPDATA"])/"Ch15RemoteQA/qualification"/record["request_id"]
    wsl=str(Path(os.environ["SystemRoot"])/"System32/wsl.exe")
    return _restore(install,p,record,wsl,quiescent,run_fixed)
