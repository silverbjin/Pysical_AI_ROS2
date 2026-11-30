"""Fixed Windows/WSL2 readiness and qualification command binding.

No remote CLI, no install or Broker operation. The local operator must
review the protected baseline and workload census. The writable command
plan is intentionally not dispatched here: actual independent watchdog
lifetime and guest descendant ownership remain prerequisites.
"""
import hashlib
import json
import os
import re
from pathlib import Path
import sys

import remote_qa_recovery_journal as journal
import remote_qa_restore_adapter as restore
import remote_qa_runner as runner

DISTRO=runner.DISTRO
PIN=runner.CANDIDATE_PIN
VENDOR=runner.VENDOR_HASHES
TRANSACTION="scripts/guest_timesyncd_transaction.py"
EXPECTED_PACKAGES={"systemd-timesyncd":"255.4-1ubuntu8.19","wsl-setup":"0.5.10~24.04.2"}

def fixed_paths():
    if os.name!="nt":raise ValueError("WINDOWS_REQUIRED")
    install=journal.safe_dir(Path(os.environ["ProgramData"])/"Ch15RemoteQA")
    root=journal.safe_dir(Path(os.environ["LOCALAPPDATA"])/"Ch15RemoteQA/qualification-readiness")
    system=Path(os.environ["SystemRoot"])/"System32"
    # Readiness uses WSL only. PowerShell 7 is a later collector dependency;
    # do not resolve or execute it at this read-only boundary.
    return install,root,str(journal.plain(system/"wsl.exe"))

def check_bundle(install):
    install=journal.safe_dir(install)
    bundle=journal.safe_dir(install/"bundle")
    manifest=journal.plain(install/"remote_qa_bundle_manifest.json")
    if runner.verify_pinned_bundle(bundle,manifest)!=12:raise ValueError("BUNDLE_COUNT")
    expected=set(json.loads(manifest.read_bytes())["entries"])
    actual=set()
    for p in bundle.rglob("*"):
        journal.plain(p,p.is_dir())
        if p.is_file():actual.add(p.relative_to(bundle).as_posix())
    if actual!=expected:raise ValueError("BUNDLE_FILE_SET")
    if restore.sha(bundle/TRANSACTION)!=restore.TRANSACTION_SHA256:raise ValueError("TRANSACTION_HASH")
    return bundle

def guest_argv(wsl,source,directory,action):
    if action not in ("preflight","prepare","postflight","verify","final","apply","restore"):
        raise ValueError("GUEST_ACTION")
    argv=[wsl,"--distribution",DISTRO]
    if action not in ("preflight","postflight"):argv+=["--user","root"]
    return argv+["--exec","/usr/bin/python3","-I","-B",source,action,directory]

def collector_argv(pwsh,bundle,output):
    return [pwsh,"-NoProfile","-NonInteractive","-File",str(bundle/"scripts/clock_diag_windows.ps1"),
        "-Distro",DISTRO,"-Seconds","620","-OutputRoot",str(output),"-SourcePin",PIN,"-Mode","qualification"]

def restart_argv(wsl):
    return [wsl,"--terminate",DISTRO]

def read_snapshot(guest):
    """Validate prepare output and exact baseline/backup bytes, not just exit0."""
    guest=journal.safe_dir(guest)
    baseline=guest/"original.json"
    raw=journal.plain(baseline).read_bytes()
    base=json.loads(raw)
    if set(base)!={"state","config","instance","protected","provenance","install_links"} or not restore.active_state(base["state"]):
        raise ValueError("BASELINE_SCHEMA")
    c=base["config"]
    if c["fragment"]!=runner.UNIT or c["fragment_record"]["path"]!=runner.UNIT or c["sha256"]!=VENDOR[0]:
        raise ValueError("VENDOR_UNIT")
    if len(c["dropins"])!=1 or c["dropins"][0]["path"]!=runner.DROP or c["dropins"][0]["sha256"]!=VENDOR[1]:
        raise ValueError("VENDOR_DROPIN")
    if c["runtime_links"] or set(c["links"])!=set(base["install_links"]) or not c["links"]:
        raise ValueError("LINKS")
    if set(base["install_links"])!={"sysinit.target.wants/systemd-timesyncd.service","dbus-org.freedesktop.timesync1.service"}:
        raise ValueError("LINK_SET")
    for i,rec in enumerate([c["fragment_record"]]+c["dropins"]):
        if rec["uid"]!=0 or rec["gid"]!=0 or rec["mode"]&0o022 or rec["sha256"]!=VENDOR[i]:
            raise ValueError("VENDOR_PERMISSIONS")
        if restore.sha(guest/("unit-file.backup" if i==0 else "dropin-%d.backup"%i))!=VENDOR[i]:
            raise ValueError("BACKUP_HASH")
    prov=base["provenance"]
    if len(prov)!=2 or {x["package"]:x["version"] for x in prov}!=EXPECTED_PACKAGES:
        raise ValueError("PACKAGE_VERSION")
    for i,x in enumerate(prov):
        if x["package"]!=tuple(EXPECTED_PACKAGES)[i] or x["sha256"]!=VENDOR[i]:
            raise ValueError("PACKAGE_PROVENANCE")
    inv=restore.read_json(guest/"preflight-inventory.json")
    if inv.get("schema")!="ch15.guest.inventory.v2" or inv.get("blockers")!=[] or inv.get("instance")!=base["instance"]:
        raise ValueError("ROOT_INVENTORY")
    checks=inv["checks"]
    if set(checks)!={"state","effective_unit","config","protected","systemd_version","vendor_provenance","install_contract"} or not all(x.get("ok") is True for x in checks.values()):
        raise ValueError("ROOT_INVENTORY_CHECK")
    for key,expected in (("config",c),("protected",base["protected"]),("vendor_provenance",prov),("install_contract",base["install_links"])):
        if checks[key]["result"]!=expected:raise ValueError("INVENTORY_DRIFT")
    if base["protected"].get("hv_timesync_implicit") not in ("1","Y","y"):
        raise ValueError("HYPERV_SYNC")
    pre=restore.read_json(guest/"guest-preflight.json")
    if (pre.get("ok") is not True or pre.get("instance")!=base["instance"]
        or set(pre["checks"])!={"docker_image","no_active_containers","cc","python3","bash","timeout","service","disk_free"}
        or not all(x.get("ok") is True for x in pre["checks"].values())
        or pre["checks"]["no_active_containers"]["result"] is not True
        or pre["checks"]["docker_image"]["result"]["digest"]!=runner.IMAGE):
        raise ValueError("NORMAL_PREFLIGHT")
    return hashlib.sha256(raw).hexdigest(),base

def process_census(wsl,transport):
    # No args, env, cwd or user files. Report process identities privately.
    # A census is NOT an assertion that every process can be interrupted.
    raw=restore.checked_transport(transport,[wsl,"--distribution",DISTRO,"--user","root","--exec",
        "/usr/bin/ps","-e","-o","pid=,ppid=,uid=,comm="],30,"PROCESS_CENSUS")
    rows=[]
    for line in raw.splitlines():
        parts=line.split(None,3)
        if len(parts)!=4 or not all(x.isdecimal() for x in parts[:3]) or any(ord(x)<32 for x in parts[3]):
            raise ValueError("PROCESS_CENSUS_FORMAT")
        rows.append(dict(pid=int(parts[0]),ppid=int(parts[1]),uid=int(parts[2]),comm=parts[3]))
    if len({x["pid"] for x in rows})!=len(rows) or not any(x["pid"]==1 and x["comm"]=="systemd" for x in rows):
        raise ValueError("PROCESS_CENSUS_INCOMPLETE")
    running=restore.checked_transport(transport,[wsl,"--distribution",DISTRO,"--exec","/usr/bin/docker","ps","-q"],30,"DOCKER_CENSUS")
    ids=running.split()
    if any(not re.fullmatch(r"[0-9a-f]{12,64}",x) for x in ids):raise ValueError("DOCKER_CENSUS_FORMAT")
    return {"processes":rows,"active_containers":len(ids),"workload_census_verified":False,
        "unrelated_guest_workloads":None,"decision":"OPERATOR_REVIEW_REQUIRED"}

def prepare_readonly(install,root,request_id,wsl,transport):
    """Run only the pinned normal preflight and root prepare actions.

    No system service writes. Writes only a new private snapshot directory.
    Caller must provision and verify ACLs before invoking on real Windows.
    """
    if not journal.hexstr(request_id,32):raise ValueError("REQUEST_ID")
    root=journal.safe_dir(root)
    bundle=check_bundle(install)
    p=root/request_id
    p.mkdir(exist_ok=False)
    guest=p/"guest";guest.mkdir()
    source=restore.translate(wsl,bundle/TRANSACTION,transport)
    out=restore.translate(wsl,guest,transport)
    before=process_census(wsl,transport)
    if before["active_containers"]:raise ValueError("ACTIVE_CONTAINERS")
    for action in ("preflight","prepare"):
        restore.checked_transport(transport,guest_argv(wsl,source,out,action),120,"READONLY_"+action.upper())
    check_bundle(install)
    digest,base=read_snapshot(guest)
    after=process_census(wsl,transport)
    if after["active_containers"]:raise ValueError("ACTIVE_CONTAINERS_AFTER_PREPARE")
    result={"scope":"OWNER_REMOTE_QA_READINESS_ONLY","candidate_pin":PIN,"baseline_sha256":digest,
        "instance":base["instance"],"before":before,"after":after,"decision":"HOLD_OPERATOR_REVIEW",
        "mutation_authorized":False,"watchdog_verified":False,"owner_environment_acceptance":False,
        "main_merge_authorized":False}
    from remote_qa_watchdog import marker
    marker(p,"readiness.json",result)
    return result
