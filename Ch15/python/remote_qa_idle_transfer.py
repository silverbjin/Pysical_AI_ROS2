"""Host side fixed idle evidence transfer. No generic file fetching."""
import base64
import hashlib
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
