"""Exact-ID guest-side container clock anchor (candidate, no deployed CLI).

Docker exec starts only the fixed read-only sampler in the request's already
running diagnostic container. The bracket is measured in guest MONOTONIC,
not the Windows RPC clock. The local caller must independently establish
the approved spec, durable created/started receipt and live recovery guard.
No name/label discovery, arbitrary executable, Docker mutation or clock write.
"""
import json
import subprocess
import sys
import time

import remote_qa_container_contract as contract
import remote_qa_guest_ownership as ownership
import remote_qa_guest_gate as gate

ANCHOR_CODE='import sys,json;sys.path.insert(0,"/diag");from clock_diag import sample;print(json.dumps(sample(scope="container_idle"),separators=(",",":")))'
MAX_RTT_NS=500_000_000
MAX_BRACKET_NS=5_000_000


def validate_started(created,started):
    cid=contract.checked_receipt(created,created)
    if (not isinstance(started,dict) or set(started)!={"start_sha256","container_id","started_at","inspect_sha256"}
            or started["container_id"]!=cid):
        raise ValueError("CONTAINER_ANCHOR_STARTED")
    import re
    for name in ("start_sha256","inspect_sha256"):
        if not isinstance(started[name],str) or not ownership.HEX64.fullmatch(started[name]):
            raise ValueError("CONTAINER_ANCHOR_STARTED")
    if (not isinstance(started["started_at"],str)
            or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,9})?Z",started["started_at"])
            or started["started_at"].startswith("0001-")):
        raise ValueError("CONTAINER_ANCHOR_STARTED")
    return cid


def anchor_argv(created,started):
    cid=validate_started(created,started)
    p=created["plan"]
    return [*ownership.DOCKER,"container","exec","--user",str(p["uid"])+":"+str(p["gid"]),
            cid,"/usr/bin/python3","-I","-B","-c",ANCHOR_CODE]


def validate_sample(row):
    if (not isinstance(row,dict) or set(row)!={"scope","sim_time","monotonic_ns","reads"}
            or row["scope"]!="container_idle" or row["sim_time"] is not None
            or type(row["monotonic_ns"]) is not int or row["monotonic_ns"]<=0
            or not isinstance(row["reads"],dict)
            or set(row["reads"])!={"realtime","monotonic_raw","boottime"}):
        raise ValueError("CONTAINER_ANCHOR_SAMPLE")
    for x in row["reads"].values():
        if (not isinstance(x,dict) or set(x)!={"m0","m1","value_ns"}
                or any(type(v) is not int for v in x.values())
                or not 0<x["m0"]<=x["m1"]<=row["monotonic_ns"]
                or x["m1"]-x["m0"]>MAX_BRACKET_NS or x["value_ns"]<=0):
            raise ValueError("CONTAINER_ANCHOR_BRACKET")
    return row


def validate_receipt(rec,created,started,instance):
    cid=validate_started(created,started)
    keys={"scope","request_id","role","engine","container_id","started_at","instance",
          "qpc_before_ns","qpc_after_ns","guest","error"}
    p=created["plan"]
    if (not isinstance(rec,dict) or set(rec)!=keys
            or rec["scope"]!="RQA_GUEST_CONTAINER_ANCHOR_V1" or rec["request_id"]!=p["request_id"]
            or rec["role"]!=p["role"] or rec["engine"]!=p["engine"] or rec["container_id"]!=cid
            or rec["started_at"]!=started["started_at"] or rec["instance"]!=instance
            or rec["error"] is not None
            or any(type(rec[k]) is not int for k in ("qpc_before_ns","qpc_after_ns"))
            or not 0<rec["qpc_before_ns"]<=rec["qpc_after_ns"]):
        raise ValueError("CONTAINER_ANCHOR_RECEIPT")
    validate_sample(rec["guest"])
    return rec


def observe(created,started,read,instance_reader=ownership.guest_instance,clock=time.monotonic_ns):
    """Read function executes exact generated local Docker argv, bounded.

    The read-only exec bracket excludes inspection overhead. Inspect and
    daemon/boot identity are checked before and after the exact sample.
    """
    cid=validate_started(created,started);p=created["plan"]
    instance=instance_reader()
    def running():
        engine=read([*ownership.DOCKER,"info","--format","{{.ID}}"]).strip()
        raw=read([*ownership.DOCKER,"container","inspect",cid])
        if not isinstance(raw,str) or len(raw)>1048576:
            raise ValueError("CONTAINER_ANCHOR_INSPECT")
        obj=json.loads(raw,object_pairs_hook=gate.unique_pairs)
        if not isinstance(obj,list) or len(obj)!=1:raise ValueError("CONTAINER_ANCHOR_INSPECT")
        fresh=contract.inspect_receipt(p,cid,engine,obj[0])
        contract.checked_receipt(created,fresh)
        if fresh["status"]!="running" or obj[0]["State"].get("StartedAt")!=started["started_at"]:
            raise ValueError("CONTAINER_ANCHOR_IDENTITY")
    running()
    q0=clock()
    raw=read(anchor_argv(created,started))
    q1=clock()
    if not isinstance(raw,str) or len(raw)>8192:raise ValueError("CONTAINER_ANCHOR_OUTPUT")
    sample=validate_sample(json.loads(raw,object_pairs_hook=gate.unique_pairs))
    running()
    if instance_reader()!=instance:raise ValueError("CONTAINER_ANCHOR_INSTANCE")
    rec={"scope":"RQA_GUEST_CONTAINER_ANCHOR_V1","request_id":p["request_id"],"role":p["role"],
         "engine":p["engine"],"container_id":cid,"started_at":started["started_at"],"instance":instance,
         "qpc_before_ns":q0,"qpc_after_ns":q1,"guest":sample,"error":None}
    return validate_receipt(rec,created,started,instance)


def select(rows,created,started,instance):
    """Five before/after receipts, choose minimum RTT per phase.

    Slow reads are retained but cannot be selected. Return conservative
    overlap in guest monotonic; never interpret it as clock-rate PASS.
    """
    if not isinstance(rows,list) or len(rows)!=10:
        raise ValueError("CONTAINER_ANCHOR_COUNT")
    selected={}
    previous=0
    for i,row in enumerate(rows):
        phase="before" if i<5 else "after"
        if not isinstance(row,dict) or set(row)!={"phase","receipt"} or row["phase"]!=phase:
            raise ValueError("CONTAINER_ANCHOR_ORDER")
        rec=validate_receipt(row["receipt"],created,started,instance)
        a,b=rec["qpc_before_ns"],rec["qpc_after_ns"]
        if a<previous:raise ValueError("CONTAINER_ANCHOR_ORDER")
        previous=b
        if b-a<=MAX_RTT_NS and (phase not in selected or b-a<selected[phase]["qpc_after_ns"]-selected[phase]["qpc_before_ns"]):
            selected[phase]=rec
    if set(selected)!={"before","after"}:raise ValueError("CONTAINER_ANCHOR_RTT")
    lo=selected["before"]["qpc_after_ns"];hi=selected["after"]["qpc_before_ns"]
    if hi<=lo:raise ValueError("CONTAINER_ANCHOR_ORDER")
    return {"lower_start_ns":lo,"upper_end_ns":hi,"duration_lower_ns":hi-lo,
            "before":selected["before"],"after":selected["after"]}


def common_window(plain,ros):
    """Conservative simultaneously bracketed guest-clock window."""
    lo=max(plain["lower_start_ns"],ros["lower_start_ns"])
    hi=min(plain["upper_end_ns"],ros["upper_end_ns"])
    return {"start_ns":lo,"end_ns":hi,"duration_lower_ns":max(0,hi-lo),
            "coverage_candidate":hi-lo>=600_000_000_000,"owner_environment_acceptance":False}


def observe_local(created,started):
    if sys.platform!="linux":
        raise ValueError("GUEST_LINUX_REQUIRED")
    def read(argv):
        result=subprocess.run(argv,capture_output=True,check=False,timeout=5,
                              cwd="/",env={"PATH":"/usr/bin:/bin","LC_ALL":"C"})
        if result.returncode!=0 or result.stderr.strip() or len(result.stdout)>1048576:
            raise RuntimeError("CONTAINER_ANCHOR_READ_FAILED")
        return result.stdout.decode("ascii")
    return observe(created,started,read)


def analyzer_rows(rows,created,started,instance):
    """Only validated exact-ID anchor rows enter the existing analyzer."""
    select(rows,created,started,instance)
    return [{"phase":row["phase"],**{k:row["receipt"][k] for k in
            ("qpc_before_ns","qpc_after_ns","guest","error")}} for row in rows]
