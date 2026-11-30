"""Host side fixed idle evidence transfer. No generic file fetching."""
import base64
import hashlib
import json
import os
from pathlib import Path

import remote_qa_phase_export as export
import remote_qa_guest_gate as gate
import remote_qa_recovery_journal as journal
import remote_qa_watchdog as watchdog


def decode_chunk(obj,rec,offset):
    keys={"archive_sha256","offset","bytes","chunk_sha256","data"}
    expected=min(export.CHUNK,rec["archive_bytes"]-offset)
    if (not isinstance(obj,dict) or set(obj)!=keys
            or obj["archive_sha256"]!=rec["archive_sha256"]
            or type(obj["offset"]) is not int or obj["offset"]!=offset
            or type(obj["bytes"]) is not int or obj["bytes"]!=expected
            or not isinstance(obj["data"],str) or len(obj["data"])>4*((expected+2)//3)):
        raise ValueError("IDLE_CHUNK_SCHEMA")
    data=base64.b64decode(obj["data"],validate=True)
    if len(data)!=expected or base64.b64encode(data).decode("ascii")!=obj["data"] or export.sha(data)!=obj["chunk_sha256"]:
        raise ValueError("IDLE_CHUNK_HASH")
    return data


def transfer(phase_dir,plan,arm_sha,terminal,call,*,fixture=False):
    """call(op,args) is the trusted fixed controller transport.

    Download once with exact ordered offsets and independently verify the
    ZIP and every member before writing any extracted evidence. A partial
    attempt stays visible; never replay a seal or overwrite phase files.
    """
    p=journal.safe_dir(phase_dir)
    if p.name!="idle":
        raise ValueError("IDLE_TRANSFER_DIR")
    allowed={"windows.jsonl","anchors.jsonl","windows-capture.json"}
    if set(x.name for x in p.iterdir())!=allowed:
        raise ValueError("IDLE_TRANSFER_INITIAL_SET")
    for name in allowed:journal.plain(p/name)
    tsha=gate.digest(terminal)
    rec=call("seal-idle",[arm_sha])
    export.validate_receipt(rec,plan,arm_sha,tsha,fixture=fixture)
    watchdog.marker(p,"guest-seal.json",rec)
    raw=bytearray()
    for offset in range(0,rec["archive_bytes"],export.CHUNK):
        obj=call("idle-chunk",[arm_sha,tsha,rec["archive_sha256"],str(offset)])
        raw.extend(decode_chunk(obj,rec,offset))
    data=export.verify_archive(bytes(raw),rec,fixture=fixture)
    with (p/"guest-idle.zip").open("xb") as f:
        f.write(raw);f.flush();os.fsync(f.fileno())
    # Extract exact enumerated regular files only; no archive-provided path.
    (p/"host").mkdir(exist_ok=False)
    for name in export.FILES:
        out=p/name
        journal.safe_dir(out.parent)
        with out.open("xb") as f:
            f.write(data[name]);f.flush();os.fsync(f.fileno())
    result={"scope":"RQA_IDLE_TRANSFER_FIXTURE" if fixture else "RQA_IDLE_TRANSFER_V1",
            "request_id":plan["request_id"],"terminal_sha256":tsha,"seal_sha256":gate.digest(rec),
            "archive_sha256":rec["archive_sha256"],"entries_sha256":rec["entries_sha256"],
            "files":len(data),"owner_environment_acceptance":False}
    watchdog.marker(p,"guest-transfer.json",result)
    return result


HOST_EVIDENCE="host-idle-evidence.json"


def _raw(p,name):
    data=journal.plain(p/name).read_bytes()
    if len(data)>export.MAX_TOTAL:raise ValueError("IDLE_RAW_LIMIT")
    return data


def _jsonlines(raw):
    if not raw.endswith(b"\n"):raise ValueError("IDLE_RAW_FORMAT")
    return [json.loads(line,object_pairs_hook=gate.unique_pairs) for line in raw.splitlines()]


def verify_windows_capture(phase,rec,rid,instance):
    from remote_qa_windows_capture import MAX_GAP_NS,MAX_BRACKET_NS,MIN_VALID_NS,MAX_ANCHOR_RTT_NS,validate_guest_anchor
    import remote_qa_host_stage_gate as host
    p=journal.safe_dir(phase)
    if (not isinstance(rec,dict) or set(rec)!={"scope","request_id","instance","phase","samples",
                    "anchor_elapsed_lower_ns","anchors_sha256","coverage_candidate","owner_environment_acceptance"}
            or rec["scope"]!="RQA_WINDOWS_PHASE_CAPTURE_ONLY" or rec["request_id"]!=rid
            or rec["instance"]!=instance or rec["phase"]!="idle"
            or rec["coverage_candidate"] is not True or rec["owner_environment_acceptance"] is not False
            or host.read(p,"windows-capture.json")!=rec):
        raise ValueError("IDLE_WINDOWS_CAPTURE_BINDING")
    samples=rec["samples"];raw=_raw(p,"windows.jsonl")
    if (not isinstance(samples,dict) or set(samples)!={"samples","first_qpc_ns","last_qpc_ns",
                 "duration_ns","gaps","wide_brackets","sha256"} or samples["sha256"]!=export.sha(raw)):
        raise ValueError("IDLE_WINDOWS_SAMPLE_HASH")
    rows=_jsonlines(raw)
    previous=None;first=None
    for row in rows:
        if (not isinstance(row,dict) or set(row)!={"scope","sim_time","monotonic_ns","reads"}
                or row["scope"]!="windows" or row["sim_time"] is not None
                or type(row["monotonic_ns"]) is not int or row["monotonic_ns"]<=0
                or not isinstance(row["reads"],dict) or set(row["reads"])!={"realtime"}):
            raise ValueError("IDLE_WINDOWS_ROW")
        clock=row["reads"]["realtime"];m=row["monotonic_ns"]
        if (not isinstance(clock,dict) or set(clock)!={"m0","m1","value_ns"}
                or any(type(v) is not int for v in clock.values())
                or not 0<clock["m0"]<=clock["m1"]<=m
                or clock["m1"]-clock["m0"]>MAX_BRACKET_NS or clock["value_ns"]<=0
                or (previous is not None and not 0<m-previous<=MAX_GAP_NS)):
            raise ValueError("IDLE_WINDOWS_COVERAGE")
        if first is None:first=m
        previous=m
    if first is None or previous-first<MIN_VALID_NS or samples!={"samples":len(rows),"first_qpc_ns":first,
         "last_qpc_ns":previous,"duration_ns":previous-first,"gaps":0,"wide_brackets":0,"sha256":export.sha(raw)}:
        raise ValueError("IDLE_WINDOWS_COVERAGE")
    anchor_raw=_raw(p,"anchors.jsonl")
    if rec["anchors_sha256"]!=export.sha(anchor_raw):
        raise ValueError("IDLE_ANCHOR_HASH")
    anchors=_jsonlines(anchor_raw)
    if len(anchors)!=10 or [x.get("phase") for x in anchors]!=["before"]*5+["after"]*5:
        raise ValueError("IDLE_ANCHOR_SET")
    valid={}
    for row in anchors:
        if (set(row)!={"phase","qpc_before_ns","qpc_after_ns","guest","exit"}
                or type(row["exit"]) is not int or row["exit"]!=0
                or any(type(row[k]) is not int for k in ("qpc_before_ns","qpc_after_ns"))
                or not first<=row["qpc_before_ns"]<=row["qpc_after_ns"]<=previous+MAX_GAP_NS):
            raise ValueError("IDLE_ANCHOR_ROW")
        validate_guest_anchor({"scope":"RQA_GUEST_CLOCK_ANCHOR_V1","request_id":rid,
                               "instance":instance,"sample":row["guest"]},rid,instance)
        rtt=row["qpc_after_ns"]-row["qpc_before_ns"]
        if rtt<=MAX_ANCHOR_RTT_NS:
            if row["phase"] not in valid or rtt<valid[row["phase"]]["qpc_after_ns"]-valid[row["phase"]]["qpc_before_ns"]:
                valid[row["phase"]]=row
    if set(valid)!={"before","after"}:
        raise ValueError("IDLE_ANCHOR_RTT")
    elapsed=valid["after"]["qpc_before_ns"]-valid["before"]["qpc_after_ns"]
    if elapsed<MIN_VALID_NS or elapsed!=rec["anchor_elapsed_lower_ns"]:
        raise ValueError("IDLE_ANCHOR_COVERAGE")
    return gate.digest(rec)


def seal_host_evidence(p,plan,arm_sha,terminal,windows,transferred):
    import remote_qa_host_stage_gate as host
    p=journal.safe_dir(p);phase=journal.safe_dir(p/"collector/idle")
    rid=plan["request_id"];instance=terminal["group"]["instance"]
    win_sha=verify_windows_capture(phase,windows,rid,instance)
    tsha=gate.digest(terminal)
    rec=host.read(phase,"guest-seal.json")
    export.validate_receipt(rec,plan,arm_sha,tsha)
    expected={"scope":"RQA_IDLE_TRANSFER_V1","request_id":rid,"terminal_sha256":tsha,
              "seal_sha256":gate.digest(rec),"archive_sha256":rec["archive_sha256"],
              "entries_sha256":rec["entries_sha256"],"files":len(export.FILES),
              "owner_environment_acceptance":False}
    if transferred!=expected or host.read(phase,"guest-transfer.json")!=expected:
        raise ValueError("IDLE_TRANSFER_RECEIPT")
    raw=_raw(phase,"guest-idle.zip")
    data=export.verify_archive(raw,rec)
    export.verify_guest_phase(data,instance=instance)
    if any(_raw(phase,name)!=data[name] for name in export.FILES):
        raise ValueError("IDLE_EXTRACTED_BYTES_DRIFT")
    result={"scope":"RQA_HOST_IDLE_EVIDENCE_V1","request_id":rid,"instance":instance,
            "arm_sha256":arm_sha,"terminal_sha256":tsha,"command_sha256":export.launch.command_hash(plan),
            "windows_capture_sha256":win_sha,"guest_transfer_sha256":gate.digest(transferred),
            "guest_archive_sha256":rec["archive_sha256"],"coverage_candidate":True,
            "owner_environment_acceptance":False}
    watchdog.marker(p,HOST_EVIDENCE,result)
    return result


def validate_host_evidence(p,e,arm,terminal):
    import remote_qa_host_stage_gate as host
    rec=host.read(p,HOST_EVIDENCE)
    keys={"scope","request_id","instance","arm_sha256","terminal_sha256","command_sha256",
          "windows_capture_sha256","guest_transfer_sha256","guest_archive_sha256",
          "coverage_candidate","owner_environment_acceptance"}
    if (not isinstance(rec,dict) or set(rec)!=keys or rec["scope"]!="RQA_HOST_IDLE_EVIDENCE_V1"
            or rec["request_id"]!=e["request_id"] or rec["instance"]!=arm["anchor"]["instance"]
            or rec["arm_sha256"]!=gate.digest(arm) or rec["terminal_sha256"]!=gate.digest(terminal)
            or rec["command_sha256"]!=e["stage_command_sha256"]["idle"]
            or rec["coverage_candidate"] is not True or rec["owner_environment_acceptance"] is not False):
        raise ValueError("HOST_IDLE_EVIDENCE_BINDING")
    for name in ("windows_capture_sha256","guest_transfer_sha256","guest_archive_sha256"):
        host.hexfield(rec[name],64)
    return gate.digest(rec)
