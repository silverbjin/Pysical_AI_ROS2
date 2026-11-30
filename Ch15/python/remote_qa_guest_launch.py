"""Candidate immutable guest launcher boundary; not an installed service.

The protected bootstrap must independently pin the manifest digest and install
this module and all dependencies in root-owned native Linux storage. No
download, install, sudo, arbitrary argv, or remote Broker operation here.
Idle collector is candidate-only; Docker stage remains blocked.
"""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import time

INSTALL=Path("/opt/ch15-rqa")
STATE=Path("/var/lib/ch15-rqa/requests")
MANIFEST="production-manifest.json"
HEX40=re.compile(r"[0-9a-f]{40}")
HEX32=re.compile(r"[0-9a-f]{32}")
HEX64=re.compile(r"[0-9a-f]{64}")
SOURCE_FILES=(
    "python/remote_qa_guest_launch.py",
    "python/remote_qa_guest_control.py",
    "python/remote_qa_clock_anchor.py",
    "python/clock_diag.py",
    "python/remote_qa_guest_idle.py",
    "python/remote_qa_guest_load_host.py",
    "python/remote_qa_load_barrier.py",
    "python/remote_qa_container_sample.py",
    "python/remote_qa_load_spec.py",
    "python/remote_qa_container_contract.py",
    "python/remote_qa_container_anchor.py",
    "python/remote_qa_guest_docker.py",
    "python/remote_qa_phase_export.py",
    "python/guest_stability_guard.py",
    "python/clock_timex_read.c",
    "python/remote_qa_guest_gate.py",
    "python/remote_qa_guest_service.py",
    "python/remote_qa_guest_ownership.py",
    "scripts/guest_timesyncd_transaction.py",
)
TRANSACTION_SHA="b61f58567766d79eccd14eae70d86dbb7815f8a69dcc58ffc8f81ae004c7edbc"
TRANSACTION_STAGES=("apply","verify","postflight","final")
LAUNCH_STAGES=TRANSACTION_STAGES+("idle",)
TIMEOUTS={"apply":120,"verify":120,"postflight":180,"final":120,"idle":800,"docker":1500}


def hash_bytes(b):
    return hashlib.sha256(b).hexdigest()


def canonical(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)+"\n").encode("ascii")


def unique_pairs(pairs):
    result={}
    for k,v in pairs:
        if k in result:
            raise ValueError("MANIFEST_DUPLICATE_KEY")
        result[k]=v
    return result


def hex_value(v,pattern):
    if not isinstance(v,str) or not pattern.fullmatch(v):
        raise ValueError("LAUNCH_IDENTITY")
    return v


def protected_dir(path):
    path=Path(path)
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError("SOURCE_PATH")
    for p in reversed((path,*path.parents)):
        s=p.lstat()
        if not stat.S_ISDIR(s.st_mode) or s.st_uid!=0 or s.st_gid!=0 or s.st_mode&0o022:
            raise ValueError("SOURCE_DIRECTORY_UNPROTECTED")
    return path


def protected_bytes(path,limit=1048576):
    protected_dir(path.parent)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        s=os.fstat(f.fileno())
        if (not stat.S_ISREG(s.st_mode) or s.st_uid!=0 or s.st_gid!=0
                or s.st_mode&0o022 or s.st_nlink!=1 or s.st_size>limit):
            raise ValueError("SOURCE_FILE_UNPROTECTED")
        data=f.read(limit+1)
        if len(data)!=s.st_size or len(data)>limit:
            raise ValueError("SOURCE_FILE_SIZE")
        return data


def validate_manifest(obj,pin):
    hex_value(pin,HEX40)
    if (not isinstance(obj,dict) or set(obj)!={"schema","source_pin","entries"}
            or obj["schema"]!="ch15.rqa-production-guest.v1" or obj["source_pin"]!=pin
            or not isinstance(obj["entries"],dict) or set(obj["entries"])!=set(SOURCE_FILES)):
        raise ValueError("PRODUCTION_MANIFEST_SCHEMA")
    for name,entry in obj["entries"].items():
        if (not isinstance(entry,dict) or set(entry)!={"sha256","bytes"}
                or type(entry["bytes"]) is not int or not 0<entry["bytes"]<=1048576):
            raise ValueError("PRODUCTION_MANIFEST_ENTRY")
        hex_value(entry["sha256"],HEX64)
    if obj["entries"]["scripts/guest_timesyncd_transaction.py"]["sha256"]!=TRANSACTION_SHA:
        raise ValueError("LEGACY_TRANSACTION_DRIFT")
    legacy={"python/clock_diag.py":"c6ee266b655763f20a39fce748df75ab2433d0668e7ddd281ea524164a74fc89",
            "python/guest_stability_guard.py":"dd3bedafe111ac4ce2ad053da311f34ad29283ec3b7030fe2f6910578408dfff",
            "python/clock_timex_read.c":"681ae894cce1fdc6b7a44e12f810ede8a3ff4c5d1a1137bc70c3d3798554e776"}
    for name,sha in legacy.items():
        if obj["entries"][name]["sha256"]!=sha:raise ValueError("LEGACY_COLLECTOR_DRIFT")
    return obj


def verify_bundle(pin,manifest_sha):
    """Verify exact pinned bytes and protected native path; no code import."""
    hex_value(manifest_sha,HEX64)
    root=protected_dir(INSTALL/hex_value(pin,HEX40))
    raw=protected_bytes(root/MANIFEST)
    if hash_bytes(raw)!=manifest_sha:
        raise ValueError("PRODUCTION_MANIFEST_HASH")
    obj=validate_manifest(json.loads(raw.decode("ascii"),object_pairs_hook=unique_pairs),pin)
    if raw!=canonical(obj):
        raise ValueError("PRODUCTION_MANIFEST_CANONICAL")
    files=set()
    dirs=set()
    for p in root.rglob("*"):
        rel=p.relative_to(root).as_posix()
        if stat.S_ISDIR(p.lstat().st_mode):
            protected_dir(p);dirs.add(rel)
        else:
            data=protected_bytes(p)
            files.add(rel)
            if rel!=MANIFEST:
                entry=obj["entries"].get(rel)
                if entry!={"sha256":hash_bytes(data),"bytes":len(data)}:
                    raise ValueError("PRODUCTION_SOURCE_HASH")
    if files!=set(SOURCE_FILES)|{MANIFEST} or dirs!={"python","scripts"}:
        raise ValueError("PRODUCTION_SOURCE_SET")
    return root


def fixed_plan(pin,manifest_sha,rid,stage,uid,gid,*,load_spec=None):
    """Hashable immutable transaction and request-owned idle argv/environment."""
    hex_value(pin,HEX40);hex_value(manifest_sha,HEX64);hex_value(rid,HEX32)
    if stage=="docker":
        if load_spec is None:raise ValueError("LOAD_SPEC_REQUIRED")
        import remote_qa_load_spec as spec
        spec.bind(load_spec,pin,manifest_sha,rid,uid,gid)
    elif stage not in LAUNCH_STAGES or load_spec is not None:
        raise ValueError("COLLECTOR_NOT_RELEASED")
    if any(type(v) is not int or not 1<=v<=2147483647 for v in (uid,gid)):
        raise ValueError("NORMAL_USER_ID")
    root=PurePosixPath(INSTALL.as_posix())/pin
    request=PurePosixPath(STATE.as_posix())/rid
    out=request/(stage if stage in ("postflight","idle") else "guest")
    if stage in ("idle","docker"):
        script="remote_qa_guest_idle.py" if stage=="idle" else "remote_qa_guest_load_host.py"
        argv=["/usr/bin/python3","-I","-B",str(root/"python"/script),pin,manifest_sha,rid]
    else:
        argv=["/usr/bin/python3","-I","-B",str(root/"scripts/guest_timesyncd_transaction.py"),stage,str(out)]
    if stage in ("postflight","idle","docker"):
        argv=["/usr/bin/setpriv","--reuid="+str(uid),"--regid="+str(gid),"--init-groups",
              "--no-new-privs","--",*argv]
    result={"scope":{"idle":"RQA_FIXED_GUEST_IDLE_V1","docker":"RQA_FIXED_GUEST_LOAD_HOST_V1"}.get(stage,"RQA_FIXED_GUEST_TRANSACTION_V1"),"request_id":rid,"stage":stage,
            "source_pin":pin,"manifest_sha256":manifest_sha,"uid":uid,"gid":gid,
            "argv":argv,"timeout_s":TIMEOUTS[stage],
            "env":{"PATH":"/usr/sbin:/usr/bin:/sbin:/bin","LC_ALL":"C",
                   "WSL_DISTRO_NAME":"Ubuntu-24.04","HOME":"/nonexistent"}}
    if stage=="docker":result["load_spec"]=load_spec
    return result


def command_hash(plan):
    if not isinstance(plan,dict):
        raise ValueError("FIXED_PLAN")
    expected=fixed_plan(plan["source_pin"],plan["manifest_sha256"],plan["request_id"],
                        plan["stage"],plan["uid"],plan["gid"],load_spec=plan.get("load_spec"))
    if canonical(plan)!=canonical(expected):
        raise ValueError("FIXED_PLAN_DRIFT")
    if plan["stage"]=="docker":
        import remote_qa_load_spec as spec
        return spec.spec_hash(expected["load_spec"])
    return hash_bytes(canonical(expected))


def service_argv(plan,arm_sha):
    """Only the fixed launcher path, not the transaction itself, is started."""
    command_hash(plan);hex_value(arm_sha,HEX64)
    rid=plan["request_id"];stage=plan["stage"];root=PurePosixPath(INSTALL.as_posix())/plan["source_pin"]
    return ["/usr/bin/systemd-run","--quiet","--unit=ch15rqa"+rid+"-"+stage+".service",
            "--slice=ch15rqa"+rid+".slice","--property=Type=exec",
            "--property=KillMode=control-group","--property=Delegate=no",
            "--property=TimeoutStopSec=5s","--property=RuntimeMaxSec="+str(plan["timeout_s"]+120)+"s",
            "--remain-after-exit","/usr/bin/python3","-I","-B",
            str(root/"python/remote_qa_guest_launch.py"),
            plan["source_pin"],plan["manifest_sha256"],rid,stage,
            str(plan["uid"]),str(plan["gid"]),arm_sha]


def native_root_device(path):
    # WSL production must not execute privileged source from DrvFs/9p.
    # Require the native root ext4 device, not a foreign nested mount.
    root=Path("/")
    matches=[]
    for line in Path("/proc/self/mountinfo").read_text().splitlines():
        left,sep,right=line.partition(" - ")
        fields=left.split()
        if sep and len(fields)>=6:
            mount=fields[4]
            if mount=="/" or str(path)==mount or str(path).startswith(mount+"/"):
                matches.append((len(mount),mount,fields[2],right.split()[0]))
    if not matches:
        raise ValueError("NATIVE_MOUNT_UNKNOWN")
    selected=max(matches)
    root_mount=[v for v in matches if v[1]=="/"]
    if len(root_mount)!=1 or selected[2:]!=root_mount[0][2:] or selected[3]!="ext4" or path.stat().st_dev!=root.stat().st_dev:
        raise ValueError("NATIVE_EXT4_REQUIRED")


def check_platform():
    """Guest Linux checks; exact distro selection is a separate host proof."""
    if sys.platform!="linux" or os.geteuid()!=0 or os.getegid()!=0:
        raise ValueError("ROOT_WSL_REQUIRED")
    if "microsoft-standard-wsl2" not in os.uname().release.lower():
        raise ValueError("WSL2_REQUIRED")
    if Path("/proc/1/comm").read_text().strip()!="systemd":
        raise ValueError("SYSTEMD_REQUIRED")
    release=dict(x.split("=",1) for x in Path("/etc/os-release").read_text().splitlines() if "=" in x)
    if release.get("ID")!="ubuntu" or release.get("VERSION_ID","").strip('"')!="24.04":
        raise ValueError("UBUNTU_24_04_REQUIRED")


def check_request(plan,arm):
    """Root-only transaction storage, distinct non-root postflight output."""
    import pwd
    import grp
    uid,gid=plan["uid"],plan["gid"]
    user=pwd.getpwuid(uid)
    if user.pw_gid!=gid or 0 in os.getgrouplist(user.pw_name,gid) or grp.getgrgid(gid).gr_gid!=gid:
        raise ValueError("NORMAL_USER_DRIFT")
    request=protected_dir(STATE/plan["request_id"])
    # Parent may be traversed by the approved non-root user; never writable.
    guest=protected_dir(request/"guest")
    if stat.S_IMODE(guest.stat().st_mode)!=0o700:
        raise ValueError("PRIVATE_BASELINE_PERMISSIONS")
    for p in guest.iterdir():
        protected_bytes(p)
    if hash_bytes(protected_bytes(guest/"original.json"))!=arm["baseline_sha256"]:
        raise ValueError("BASELINE_HASH_DRIFT")
    stage=plan["stage"]
    markers={"apply":("apply-attempt.json","applied.json"),
             "verify":("verify.json",),"final":("final.json",)}
    if any(os.path.lexists(guest/name) for name in markers.get(stage,())):
        raise ValueError("STAGE_ALREADY_ATTEMPTED")
    if stage=="docker":
        import remote_qa_load_spec as spec
        if spec.read_protected(plan["source_pin"],plan["manifest_sha256"],plan["request_id"],uid,gid)!=plan["load_spec"]:
            raise ValueError("LOAD_PROTECTED_SPEC_DRIFT")
        import remote_qa_load_barrier as barrier
        shared=protected_dir(request/"load-barrier")
        native_root_device(shared)
        barrier.shared_dir(shared)
        if any(shared.iterdir()):raise ValueError("LOAD_BARRIER_NOT_EMPTY")
        docker=protected_dir(request/"docker")
        native_root_device(docker)
        if set(p.name for p in docker.iterdir())!={"plain","ros"}:raise ValueError("LOAD_OUTPUT_SET")
        outputs=[request/"docker-host",docker/"plain",docker/"ros"]
    else:
        outputs=[request/stage] if stage in ("postflight","idle") else []
    for out in outputs:
        s=out.lstat()
        native_root_device(out)
        if (not stat.S_ISDIR(s.st_mode) or s.st_uid!=uid or s.st_gid!=gid
                or stat.S_IMODE(s.st_mode)!=0o700 or any(out.iterdir())):
            raise ValueError("POSTFLIGHT_DIRECTORY_UNSAFE" if stage=="postflight" else "IDLE_DIRECTORY_UNSAFE" if stage=="idle" else "LOAD_DIRECTORY_UNSAFE")


def exec_after_gate(plan,arm_sha):
    """Wait inside the assigned MainPID; only fixed transaction argv can exec.

    This is a candidate local root entrypoint, not a deployed/released
    coordinator. The independent host must bind and persist release first.
    """
    check_platform()
    sha=command_hash(plan)
    hex_value(arm_sha,HEX64)
    root=verify_bundle(plan["source_pin"],plan["manifest_sha256"])
    for p in (root,*root.rglob("*"),STATE/plan["request_id"],STATE/plan["request_id"]/"guest"):
        native_root_device(p)
    if Path(__file__).resolve()!=root/"python/remote_qa_guest_launch.py":
        raise ValueError("LAUNCHER_PATH_DRIFT")
    # Python -I -B is required by the fixed launch argv. Never import from
    # the working directory, user site, or an unverified mounted host path.
    if not sys.flags.isolated or not sys.dont_write_bytecode:
        raise ValueError("ISOLATED_PYTHON_REQUIRED")
    sys.path.insert(0,str(root/"python"))
    import remote_qa_guest_gate as gate
    rid,stage=plan["request_id"],plan["stage"]
    path=gate.open_gate(rid,stage)
    arm=gate.current_arm(path,rid,stage,arm_sha)
    if arm["source_pin"]!=plan["source_pin"] or arm["command_sha256"]!=sha:
        raise ValueError("LAUNCH_ARM_DRIFT")
    check_request(plan,arm)
    while not os.path.lexists(path/"release.json"):
        gate.validate_arm(arm,rid,stage)
        time.sleep(.05)
    verify_bundle(plan["source_pin"],plan["manifest_sha256"])
    for p in (root,*root.rglob("*"),STATE/plan["request_id"],STATE/plan["request_id"]/"guest"):
        native_root_device(p)
    check_request(plan,arm)
    gate.consume(rid,stage,arm_sha,sha)
    # No shell and no inherited Python, Docker, PATH or WSL environment.
    os.chdir("/")
    os.execve(plan["argv"][0],plan["argv"],plan["env"])


def main():
    if len(sys.argv)!=8:
        raise ValueError("FIXED_LAUNCH_ARGUMENTS")
    pin,manifest_sha,rid,stage,uid,gid,arm_sha=sys.argv[1:]
    if not all(re.fullmatch(r"[1-9][0-9]{0,9}",v) for v in (uid,gid)):
        raise ValueError("NORMAL_USER_ID")
    load_spec=None
    if stage=="docker":
        check_platform()
        root=verify_bundle(pin,manifest_sha)
        if Path(__file__).resolve()!=root/"python/remote_qa_guest_launch.py":raise ValueError("LAUNCHER_PATH_DRIFT")
        for p in (root,*root.rglob("*")):native_root_device(p)
        sys.path.insert(0,str(root/"python"))
        import remote_qa_load_spec as spec
        load_spec=spec.read_protected(pin,manifest_sha,rid,int(uid),int(gid))
    exec_after_gate(fixed_plan(pin,manifest_sha,rid,stage,int(uid),int(gid),load_spec=load_spec),arm_sha)


if __name__=="__main__":
    main()
