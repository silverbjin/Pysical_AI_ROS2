"""Fixed native Guest phase evidence seal/export, no arbitrary file access.

Root copies only exact idle collector files from the request's normal-user
output after independent natural exit0. Never follow symlinks or hardlinks.
The host receives bounded canonical chunks and verifies the complete archive.
No remote Broker operation; no deployment or service/clock mutation.
"""
import base64
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import zipfile

import remote_qa_guest_gate as gate
import remote_qa_guest_launch as launch

FILES=("guest-phase.json","host.log","host/samples.jsonl","host/summary.json",
       "service-guard.jsonl","service-guard.log","status.txt",
       "timex-build.log","timex-samples.jsonl")
MAX_FILE=16*1024*1024
MAX_TOTAL=32*1024*1024
CHUNK=384*1024
ARCHIVE="idle-evidence.zip"
RECEIPT="seal.json"
MANIFEST="manifest.json"


def sha(data):return hashlib.sha256(data).hexdigest()


def check_plan(plan):
    launch.command_hash(plan)
    if plan["stage"]!="idle":
        raise ValueError("EXPORT_PHASE")


def expected_entries():
    return set(FILES)


def validate_receipt(rec,plan,arm_sha,terminal_sha,*,fixture=False):
    check_plan(plan)
    launch.hex_value(arm_sha,launch.HEX64);launch.hex_value(terminal_sha,launch.HEX64)
    scope="RQA_IDLE_EXPORT_FIXTURE" if fixture else "RQA_IDLE_EXPORT_V1"
    keys={"scope","request_id","source_pin","manifest_sha256","arm_sha256",
          "terminal_sha256","archive_sha256","archive_bytes","entries_sha256"}
    if (not isinstance(rec,dict) or set(rec)!=keys or rec["scope"]!=scope
            or rec["request_id"]!=plan["request_id"] or rec["source_pin"]!=plan["source_pin"]
            or rec["manifest_sha256"]!=plan["manifest_sha256"]
            or rec["arm_sha256"]!=arm_sha or rec["terminal_sha256"]!=terminal_sha
            or type(rec["archive_bytes"]) is not int or not 0<rec["archive_bytes"]<=MAX_TOTAL):
        raise ValueError("EXPORT_RECEIPT_BINDING")
    for key in ("archive_sha256","entries_sha256"):
        launch.hex_value(rec[key],launch.HEX64)
    return rec


def _normal_dir(fd,uid,gid):
    s=os.fstat(fd)
    if not stat.S_ISDIR(s.st_mode) or s.st_uid!=uid or s.st_gid!=gid or s.st_mode&0o022:
        raise ValueError("EXPORT_OUTPUT_DIR")


def _normal_file(rootfd,name,uid,gid):
    if name not in FILES:
        raise ValueError("EXPORT_FILE")
    parts=PurePosixPath(name).parts
    dirs=[]
    parent=rootfd
    try:
        for part in parts[:-1]:
            fd=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=parent)
            dirs.append(fd);_normal_dir(fd,uid,gid);parent=fd
        fd=os.open(parts[-1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=parent)
        with os.fdopen(fd,"rb") as f:
            a=os.fstat(f.fileno())
            if (not stat.S_ISREG(a.st_mode) or a.st_uid!=uid or a.st_gid!=gid
                    or a.st_mode&0o022 or a.st_nlink!=1 or not 0<=a.st_size<=MAX_FILE):
                raise ValueError("EXPORT_OUTPUT_FILE")
            data=f.read(MAX_FILE+1)
            b=os.fstat(f.fileno())
        def ident(s):return (s.st_dev,s.st_ino,s.st_uid,s.st_gid,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
        if len(data)!=a.st_size or len(data)>MAX_FILE or ident(a)!=ident(b) or ident(a)!=ident(os.stat(parts[-1],dir_fd=parent,follow_symlinks=False)):
            raise ValueError("EXPORT_FILE_DRIFT")
        return data
    finally:
        for fd in reversed(dirs):os.close(fd)


def _snapshot(out,uid,gid):
    fd=os.open(out,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        _normal_dir(fd,uid,gid)
        if set(os.listdir(fd))!=set(x.split("/")[0] for x in FILES):
            raise ValueError("EXPORT_FILE_SET")
        h=os.open("host",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
        try:
            _normal_dir(h,uid,gid)
            if set(os.listdir(h))!={"samples.jsonl","summary.json"}:
                raise ValueError("EXPORT_HOST_FILE_SET")
        finally:os.close(h)
        data={};total=0
        for name in FILES:
            value=_normal_file(fd,name,uid,gid);total+=len(value)
            if total>MAX_TOTAL:raise ValueError("EXPORT_TOTAL_SIZE")
            data[name]=value
        return data
    finally:os.close(fd)


def verify_guest_phase(data,*,fixture=False,instance=None):
    if set(data)!=set(FILES):
        raise ValueError("EXPORT_FILE_SET")
    obj=json.loads(data["guest-phase.json"],object_pairs_hook=gate.unique_pairs)
    keys={"scope","requested_seconds","guard_mode","host_samples","guard_samples","timex_samples",
          "host_duration_ns","owner_environment_acceptance","qualification_duration_candidate"}
    if (not isinstance(obj,dict) or set(obj)!=keys or obj["scope"]!="RQA_IDLE_PHASE_EVIDENCE_ONLY"
            or obj["owner_environment_acceptance"] is not False
            or data["status.txt"]!=b"EXIT=0\nREVIEW_REQUIRED\n"):
        raise ValueError("EXPORT_PHASE_RECEIPT")
    decoded={}
    for field,file in (("host_samples","host/samples.jsonl"),("guard_samples","service-guard.jsonl"),
                       ("timex_samples","timex-samples.jsonl")):
        lines=data[file].splitlines()
        if (type(obj[field]) is not int or obj[field]!=len(lines) or len(lines)<2
                or not data[file].endswith(b"\n")):
            raise ValueError("EXPORT_SAMPLE_COUNT")
        values=[json.loads(line,object_pairs_hook=gate.unique_pairs) for line in lines]
        if any(not isinstance(x,dict) or type(x.get("monotonic_ns")) is not int or x["monotonic_ns"]<=0 for x in values):
            raise ValueError("EXPORT_RAW_MONOTONIC")
        if any(b["monotonic_ns"]<=a["monotonic_ns"] for a,b in zip(values,values[1:])):
            raise ValueError("EXPORT_RAW_MONOTONIC")
        decoded[field]=values
    hosts,guards,timex=(decoded[k] for k in ("host_samples","guard_samples","timex_samples"))
    a,b=hosts[0]["monotonic_ns"],hosts[-1]["monotonic_ns"]
    if (type(obj["host_duration_ns"]) is not int or obj["host_duration_ns"]!=b-a
            or any(x.get("scope")!="wsl_host" for x in hosts)
            or any(x.get("ok") is not True or x.get("mode")!=obj["guard_mode"] for x in guards)
            or any(type(x.get("modes")) is not int or x["modes"]!=0 for x in timex)
            or guards[0]["monotonic_ns"]>a or guards[-1]["monotonic_ns"]<b
            or timex[0]["monotonic_ns"]>a or timex[-1]["monotonic_ns"]<b):
        raise ValueError("EXPORT_RAW_WINDOW")
    if not fixture and obj["guard_mode"]=="qualification":
        from remote_qa_guest_ownership import BOOT
        actual=guards[0].get("instance")
        if (not isinstance(actual,dict) or set(actual)!={"boot_id","pid1_start_ticks"}
                or not isinstance(actual["boot_id"],str) or not BOOT.fullmatch(actual["boot_id"])
                or not isinstance(actual["pid1_start_ticks"],str) or not re.fullmatch(r"[1-9][0-9]*",actual["pid1_start_ticks"])
                or (instance is not None and actual!=instance)
                or any(x.get("instance")!=actual or x.get("state")!={"ActiveState":"inactive","SubState":"dead","UnitFileState":"disabled","MainPID":"0"} for x in guards)
                or any(y["monotonic_ns"]-x["monotonic_ns"]>10_000_000_000 for seq in (guards,timex) for x,y in zip(seq,seq[1:]))):
            raise ValueError("EXPORT_RAW_GUARD_TIMEX")
    if fixture:
        if obj["qualification_duration_candidate"] is not False or obj["guard_mode"]!="fixture":
            raise ValueError("EXPORT_FIXTURE_RECEIPT")
    elif (obj["requested_seconds"]!=620 or obj["guard_mode"]!="qualification"
          or obj["qualification_duration_candidate"] is not True
          or type(obj["host_duration_ns"]) is not int or obj["host_duration_ns"]<600_000_000_000
          or obj["timex_samples"]<120):
        raise ValueError("EXPORT_QUALIFICATION_COVERAGE")
    return obj


def _seal(out,dest,plan,arm_sha,terminal_sha,*,fixture=False):
    """Root local internal test seam. Production caller checks terminal first."""
    gate.require_root()
    check_plan(plan)
    launch.hex_value(arm_sha,launch.HEX64);launch.hex_value(terminal_sha,launch.HEX64)
    out=Path(out);dest=Path(dest)
    launch.protected_dir(out.parent)
    launch.protected_dir(dest.parent)
    dest.mkdir(mode=0o700,exist_ok=False)
    gate.safe_dir(dest)
    data=_snapshot(out,plan["uid"],plan["gid"])
    verify_guest_phase(data,fixture=fixture)
    entries={name:{"sha256":sha(value),"bytes":len(value)} for name,value in data.items()}
    manifest={"schema":"ch15.rqa-idle-evidence.v1","entries":entries}
    raw_manifest=gate.canonical(manifest)
    with (dest/ARCHIVE).open("xb") as f:
        with zipfile.ZipFile(f,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for name in sorted(data):z.writestr(name,data[name])
            z.writestr(MANIFEST,raw_manifest)
        f.flush();os.fsync(f.fileno())
    (dest/ARCHIVE).chmod(0o600)
    raw=launch.protected_bytes(dest/ARCHIVE,MAX_TOTAL)
    rec={"scope":"RQA_IDLE_EXPORT_FIXTURE" if fixture else "RQA_IDLE_EXPORT_V1",
         "request_id":plan["request_id"],"source_pin":plan["source_pin"],
         "manifest_sha256":plan["manifest_sha256"],"arm_sha256":arm_sha,
         "terminal_sha256":terminal_sha,"archive_sha256":sha(raw),
         "archive_bytes":len(raw),"entries_sha256":sha(raw_manifest)}
    validate_receipt(rec,plan,arm_sha,terminal_sha,fixture=fixture)
    gate.publish(dest,RECEIPT,rec)
    return rec


def chunk(dest,plan,arm_sha,terminal_sha,archive_sha,offset,*,fixture=False):
    gate.require_root()
    dest=gate.safe_dir(dest)
    rec=validate_receipt(gate.read(dest,RECEIPT),plan,arm_sha,terminal_sha,fixture=fixture)
    if archive_sha!=rec["archive_sha256"] or type(offset) is not int or not 0<=offset<rec["archive_bytes"] or offset%CHUNK:
        raise ValueError("EXPORT_CHUNK_BINDING")
    raw=launch.protected_bytes(dest/ARCHIVE,MAX_TOTAL)
    if len(raw)!=rec["archive_bytes"] or sha(raw)!=archive_sha:
        raise ValueError("EXPORT_ARCHIVE_DRIFT")
    part=raw[offset:offset+CHUNK]
    return {"archive_sha256":archive_sha,"offset":offset,"bytes":len(part),
            "chunk_sha256":sha(part),"data":base64.b64encode(part).decode("ascii")}


def verify_archive(raw,rec,*,fixture=False):
    """Independent host bytes/file set and manifest validation; no extraction."""
    if not isinstance(raw,bytes) or len(raw)!=rec["archive_bytes"] or sha(raw)!=rec["archive_sha256"]:
        raise ValueError("EXPORT_ARCHIVE_HASH")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist()
        names=[i.filename for i in infos]
        if len(names)!=len(set(names)) or set(names)!=set(FILES)|{MANIFEST}:
            raise ValueError("EXPORT_ARCHIVE_FILE_SET")
        if any(i.is_dir() or i.flag_bits&1 or i.file_size>MAX_FILE
               or stat.S_IFMT(i.external_attr>>16) not in (0,stat.S_IFREG) for i in infos):
            raise ValueError("EXPORT_ARCHIVE_ENTRY")
        if sum(i.file_size for i in infos)>MAX_TOTAL:
            raise ValueError("EXPORT_TOTAL_SIZE")
        manifest_raw=z.read(MANIFEST)
        if sha(manifest_raw)!=rec["entries_sha256"]:
            raise ValueError("EXPORT_MANIFEST_HASH")
        obj=json.loads(manifest_raw,object_pairs_hook=gate.unique_pairs)
        if (manifest_raw!=gate.canonical(obj) or not isinstance(obj,dict)
                or set(obj)!={"schema","entries"} or obj["schema"]!="ch15.rqa-idle-evidence.v1"
                or set(obj["entries"])!=set(FILES)):
            raise ValueError("EXPORT_MANIFEST_SCHEMA")
        data={}
        for name in FILES:
            value=z.read(name)
            if obj["entries"][name]!={"sha256":sha(value),"bytes":len(value)}:
                raise ValueError("EXPORT_MEMBER_HASH")
            data[name]=value
    verify_guest_phase(data,fixture=fixture)
    return data
