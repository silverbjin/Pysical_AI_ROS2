#!/usr/bin/env python3
"""R10 guest transaction. Only the explicitly approved timesyncd unit is writable."""
import argparse, hashlib, json, os, re, subprocess, sys, time, fcntl
from pathlib import Path

SERVICE="systemd-timesyncd.service"
FIELDS=("LoadState","ActiveState","SubState","UnitFileState","MainPID","FragmentPath","DropInPaths")
IMAGE="ros@sha256:5147d3ae250ce754afd399f6bfec15b33dd4e473ca357e30432a3182031bfad6"
def cmd(args,timeout=30,check=True):
    p=subprocess.run(args,text=True,capture_output=True,timeout=timeout)
    if check and p.returncode:raise RuntimeError(f"{args[:3]} exit={p.returncode}: {p.stderr}")
    return p
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def save(path,obj):
    path=Path(path);tmp=path.with_suffix(path.suffix+".tmp")
    tmp.write_text(json.dumps(obj,indent=2)+"\n");os.replace(tmp,path)
def fingerprint():
    # Kernel boot_id can survive a distro-only restart; PID1 start time is independent.
    return {"boot_id":Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
            "pid1_start_ticks":Path("/proc/1/stat").read_text().rsplit(")",1)[1].split()[19]}
def state(unit=SERVICE):
    p=cmd(["systemctl","show",unit,"--no-pager",*[x for k in FIELDS for x in ("-p",k)]])
    s=dict(x.split("=",1) for x in p.stdout.splitlines() if "=" in x)
    if not set(FIELDS)<=s.keys():raise RuntimeError("SERVICE_STATE_INCOMPLETE")
    return s
def links(unit,base=Path("/etc/systemd/system")):
    paths={}
    if not base.exists():return paths
    for p in base.rglob("*"):
        if p.is_symlink() and (p.name==unit or p.resolve().name==unit):
            paths[str(p.relative_to(base))]=os.readlink(p)
    return paths
def file_record(path):
    p=Path(path)
    if not p.is_absolute() or not p.is_file():raise RuntimeError("UNIT_FILE_MISSING")
    s=p.stat()
    return {"path":str(p),"resolved":str(p.resolve()),"sha256":sha(p),
            "mode":s.st_mode&0o7777,"uid":s.st_uid,"gid":s.st_gid}
def config(unit=SERVICE):
    s=state(unit);fragment=file_record(s["FragmentPath"])
    # systemctl show emits space-separated paths. System package unit names
    # contain no whitespace. Fail closed on unrecognized escape formats.
    raw=s["DropInPaths"]
    if "\\" in raw or '"' in raw:raise RuntimeError("UNSUPPORTED_DROPIN_PATH_ENCODING")
    drops=[file_record(p) for p in raw.split()]
    if len({p["resolved"] for p in drops})!=len(drops):raise RuntimeError("DUPLICATE_DROPIN")
    return {"fragment":fragment["path"],"sha256":fragment["sha256"],"fragment_record":fragment,
            "dropins":drops,"links":links(unit),"runtime_links":links(unit,Path("/run/systemd/system")),
            "unit_file_state":s["UnitFileState"]}
def package_record(rec,package):
    # Verify exact installed package file provenance (merged-/usr aliases
    # resolve to the same inode), not merely a familiar basename.
    p=Path(rec["path"])
    if rec["uid"]!=0 or rec["gid"]!=0 or rec["mode"]&0o022 or p.is_symlink():
        raise RuntimeError("VENDOR_FILE_PERMISSIONS_OR_SYMLINK")
    q=cmd(["dpkg-query","-W","-f=${db:Status-Status}\\t${Version}\\t${Architecture}",package]).stdout.strip().split("\t")
    if len(q)!=3 or q[0]!="installed" or not q[1]:raise RuntimeError("VENDOR_PACKAGE_NOT_INSTALLED")
    listed=cmd(["dpkg-query","-L",package]).stdout.splitlines()
    aliases=[x for x in listed if x.startswith("/") and Path(x).resolve()==p.resolve()]
    if len(aliases)!=1:raise RuntimeError("VENDOR_PACKAGE_PATH_UNCONFIRMED")
    sums=Path("/var/lib/dpkg/info")/(package+".md5sums")
    if not sums.is_file():sums=Path("/var/lib/dpkg/info")/(package+":"+q[2]+".md5sums")
    if not sums.is_file():raise RuntimeError("VENDOR_PACKAGE_CHECKSUM_MISSING")
    expected=[x.split(None,1)[0] for x in sums.read_text().splitlines() if len(x.split(None,1))==2 and x.split(None,1)[1]==aliases[0].lstrip("/")]
    if len(expected)!=1 or hashlib.md5(p.read_bytes(),usedforsecurity=False).hexdigest()!=expected[0]:
        raise RuntimeError("VENDOR_PACKAGE_CONTENT_MISMATCH")
    return {"package":package,"version":q[1],"architecture":q[2],"package_path":aliases[0],"sha256":rec["sha256"]}
def vendor_provenance(c,unit):
    if unit!=SERVICE:return []
    standard=Path("/usr/lib/systemd/system")/SERVICE
    if Path(c["fragment"]).resolve()!=standard.resolve():raise RuntimeError("NONVENDOR_FRAGMENT")
    out=[package_record(c["fragment_record"],"systemd-timesyncd")]
    for d in c["dropins"]:
        if Path(d["path"]).resolve()!=(standard.parent/(SERVICE+".d")/"wsl.conf").resolve():
            raise RuntimeError("UNREVIEWED_DROPIN")
        out.append(package_record(d,"wsl-setup"))
    return out
def install_contract(c,unit):
    # Derive enable targets from the real unit and drop-ins. Refuse Install
    # constructs that could change other services, rather than guessing links.
    values={"WantedBy":[],"Alias":[]}
    for p in [c["fragment"]]+[x["path"] for x in c["dropins"]]:
        section=""
        for line in Path(p).read_text().splitlines():
            line=line.strip()
            if not line or line.startswith(("#",";")):continue
            if line.startswith("[") and line.endswith("]"):section=line[1:-1];continue
            if section!="Install":continue
            if "=" not in line or line.endswith("\\"):raise RuntimeError("UNSUPPORTED_INSTALL_SYNTAX")
            key,val=(x.strip() for x in line.split("=",1))
            if key not in values:raise RuntimeError("UNREVIEWED_INSTALL_DIRECTIVE:"+key)
            if not val:values[key]=[];continue
            for word in val.split():
                if not re.fullmatch(r"[A-Za-z0-9_.@-]+",word):raise RuntimeError("UNSAFE_INSTALL_TARGET")
                values[key].append(word)
    targets={x+".wants/"+unit for x in values["WantedBy"]}|set(values["Alias"])
    if not targets:raise RuntimeError("NO_INSTALL_TARGET")
    if unit==SERVICE and not targets<={"sysinit.target.wants/"+unit,"dbus-org.freedesktop.timesync1.service"}:
        raise RuntimeError("UNREVIEWED_TIMESYNCD_INSTALL_TARGET")
    return sorted(targets)
def validate_links(c,unit,expected_links=None):
    expected=set(install_contract(c,unit))
    if expected_links is not None and expected!=set(expected_links):raise RuntimeError("INSTALL_CONTRACT_MISMATCH")
    if set(c["links"])!=expected or c["runtime_links"]:raise RuntimeError("ENABLE_LINK_SET_NOT_REVERSIBLE")
    fragment=Path(c["fragment"]).resolve()
    for rel,target in c["links"].items():
        p=Path("/etc/systemd/system")/rel
        if (p.parent/target).resolve()!=fragment:raise RuntimeError("FOREIGN_ENABLE_LINK_TARGET")
    return sorted(expected)
def active(s):return (s["LoadState"],s["ActiveState"],s["SubState"],s["UnitFileState"])==("loaded","active","running","enabled") and int(s["MainPID"])>0
def disabled(s):return (s["LoadState"],s["ActiveState"],s["SubState"],s["UnitFileState"],s["MainPID"])==("loaded","inactive","dead","disabled","0")
def same_fragment(a,b):
    return all(a[k]==b[k] for k in ("fragment","sha256","fragment_record","dropins"))
def prepare(unit=SERVICE,expected_links=None):
    s=state(unit);c=config(unit)
    if not active(s):raise RuntimeError("ORIGINAL_ACTIVE_ENABLED_REQUIRED")
    provenance=vendor_provenance(c,unit)
    expected=validate_links(c,unit,expected_links)
    return {"state":s,"config":c,"instance":fingerprint(),"provenance":provenance,"install_links":expected}
def apply(original,unit=SERVICE,before_mutation=None):
    if fingerprint()!=original["instance"] or not active(state(unit)) or config(unit)!=original["config"]:raise RuntimeError("BASELINE_CHANGED")
    if vendor_provenance(original["config"],unit)!=original["provenance"]:raise RuntimeError("VENDOR_PROVENANCE_CHANGED")
    validate_links(original["config"],unit,original["install_links"])
    if before_mutation:before_mutation()
    cmd(["systemctl","disable","--now",unit],timeout=60)
    s=state(unit);c=config(unit)
    if not disabled(s) or c["links"] or c["runtime_links"] or not same_fragment(c,original["config"]):raise RuntimeError("DISABLE_NOT_VERIFIED")
    return s
def restore(original,unit=SERVICE):
    s=state(unit);c=config(unit)
    if not same_fragment(c,original["config"]):raise RuntimeError("UNIT_CHANGED_NO_AUTOMATIC_RESTORE")
    if s["UnitFileState"] not in ("enabled","disabled") or s["ActiveState"] not in ("active","inactive","failed"):raise RuntimeError("UNEXPECTED_STATE_NO_AUTOMATIC_RESTORE")
    if c["runtime_links"] or any(k not in original["config"]["links"] or v!=original["config"]["links"][k] for k,v in c["links"].items()):
        raise RuntimeError("FOREIGN_LINK_NO_AUTOMATIC_RESTORE")
    if vendor_provenance(c,unit)!=original["provenance"]:raise RuntimeError("VENDOR_PROVENANCE_CHANGED")
    if not active(s) or c!=original["config"]:
        cmd(["systemctl","enable","--now",unit],timeout=60)
    s=state(unit);c=config(unit)
    if not active(s) or c!=original["config"]:raise RuntimeError("RESTORE_NOT_VERIFIED")
    return s
def platform_check():
    release=dict(x.split("=",1) for x in Path("/etc/os-release").read_text().splitlines() if "=" in x)
    if release.get("ID")!="ubuntu" or release.get("VERSION_ID","").strip('"')!="24.04":raise RuntimeError("UBUNTU_24_04_REQUIRED")
    if "microsoft-standard-wsl2" not in os.uname().release.lower() or os.environ.get("WSL_DISTRO_NAME")!="Ubuntu-24.04":raise RuntimeError("EXACT_WSL2_DISTRO_REQUIRED")
    if Path("/proc/1/comm").read_text().strip()!="systemd":raise RuntimeError("SYSTEMD_PID1_REQUIRED")
def readonly_preflight(post_restart=False):
    platform_check()
    if os.geteuid()==0:raise RuntimeError("NORMAL_WSL_USER_REQUIRED")
    checks={}
    def check(name,fn):
        try:checks[name]={"ok":True,"result":fn()}
        except (OSError,RuntimeError,subprocess.SubprocessError,ValueError) as e:checks[name]={"ok":False,"error":str(e)}
    def docker_ready():
        end=time.monotonic()+(90 if post_restart else 0)
        while True:
            r=cmd(["docker","image","inspect",IMAGE],timeout=10,check=False)
            if r.returncode==0:
                obj=json.loads(r.stdout)
                if len(obj)!=1 or not any(x in obj[0].get("RepoDigests",[]) for x in (IMAGE,"docker.io/library/"+IMAGE,"index.docker.io/library/"+IMAGE)):raise RuntimeError("IMAGE_DIGEST_MISMATCH")
                return {"id":obj[0]["Id"],"digest":IMAGE}
            if time.monotonic()>=end:raise RuntimeError("DOCKER_IMAGE_OR_DAEMON_UNAVAILABLE")
            time.sleep(2)
    check("docker_image",docker_ready)
    def no_containers():
        if cmd(["docker","ps","-q"]).stdout.strip():raise RuntimeError("ACTIVE_CONTAINERS_BLOCK_DISTRO_RESTART")
        return True
    check("no_active_containers",no_containers)
    for exe,args in (("cc",["--version"]),("python3",["--version"]),("bash",["--version"]),("timeout",["--version"])):
        check(exe,lambda exe=exe,args=args:cmd([exe]+args).stdout.splitlines()[0])
    check("service",state)
    check("disk_free",lambda:os.statvfs("/").f_bavail*os.statvfs("/").f_frsize)
    return {"instance":fingerprint(),"checks":checks,"ok":all(x["ok"] for x in checks.values())}
def protected_file(path):
    p=Path(path)
    return file_record(p) if p.is_file() else None
def protect_snapshot():
    out={}
    for unit in ("chrony.service","chronyd.service","ntp.service","ntpsec.service"):
        s=state(unit);frag=s["FragmentPath"]
        out[unit]={"LoadState":s["LoadState"],"UnitFileState":s["UnitFileState"],"FragmentPath":frag,
                   "fragment":protected_file(frag) if frag else None,
                   "dropins":[file_record(x) for x in s["DropInPaths"].split()]}
    out["clocksource"]=Path("/sys/devices/system/clocksource/clocksource0/current_clocksource").read_text().strip()
    out["kernel_cmdline"]=Path("/proc/cmdline").read_text().strip()
    p=Path("/sys/module/hv_utils/parameters/timesync_implicit")
    out["hv_timesync_implicit"]=p.read_text().strip() if p.exists() else None
    files=[Path(p) for p in ("/etc/chrony/chrony.conf","/etc/wsl.conf","/etc/systemd/timesyncd.conf","/etc/ntp.conf","/etc/ntpsec/ntp.conf")]
    for base in ("/etc/chrony/conf.d","/etc/chrony/sources.d","/etc/systemd/timesyncd.conf.d","/usr/lib/systemd/timesyncd.conf.d"):
        files+=sorted(Path(base).glob("*.conf"))+sorted(Path(base).glob("*.sources"))
    out["protected_files"]={str(p):protected_file(p) for p in files}
    return out
def inventory(d):
    result={"schema":"ch15.guest.inventory.v2","instance":fingerprint(),"checks":{},"blockers":[]}
    checks=result["checks"]
    def capture(name,fn):
        try:checks[name]={"ok":True,"result":fn()}
        except (OSError,RuntimeError,ValueError,subprocess.SubprocessError) as e:
            checks[name]={"ok":False,"error":str(e)};result["blockers"].append(name+":"+str(e))
    capture("state",state)
    capture("effective_unit",lambda:cmd(["systemctl","cat",SERVICE,"--no-pager"]).stdout)
    capture("config",config)
    capture("protected",protect_snapshot)
    capture("systemd_version",lambda:cmd(["systemctl","--version"]).stdout)
    if checks["config"]["ok"]:
        c=checks["config"]["result"]
        capture("vendor_provenance",lambda:vendor_provenance(c,SERVICE))
        capture("install_contract",lambda:validate_links(c,SERVICE))
    if checks["state"]["ok"] and not active(checks["state"]["result"]):result["blockers"].append("ORIGINAL_ACTIVE_ENABLED_REQUIRED")
    if checks["protected"]["ok"] and checks["protected"]["result"]["hv_timesync_implicit"] not in ("1","Y","y"):
        result["blockers"].append("HYPERV_IMPLICIT_SYNC_NOT_CONFIRMED")
    save(d/"preflight-inventory.json",result)
    return result
def backup_files(d,original):
    c=original["config"];rows=[c["fragment_record"]]+c["dropins"]
    for i,rec in enumerate(rows):
        target=d/("unit-file.backup" if i==0 else f"dropin-{i}.backup")
        target.write_bytes(Path(rec["path"]).read_bytes())
        if sha(target)!=rec["sha256"]:raise RuntimeError("UNIT_BACKUP_SHA_MISMATCH")
def verify_backup(d,original):
    for i,rec in enumerate([original["config"]["fragment_record"]]+original["config"]["dropins"]):
        p=d/("unit-file.backup" if i==0 else f"dropin-{i}.backup")
        if sha(p)!=rec["sha256"]:raise RuntimeError("UNIT_BACKUP_SHA_MISMATCH")
def execute():
    p=argparse.ArgumentParser();p.add_argument("action",choices=["preflight","postflight","prepare","apply","verify","restore","final"]);p.add_argument("directory",type=Path);a=p.parse_args()
    platform_check()
    d=a.directory;baseline=d/"original.json"
    if a.action in ("preflight","postflight"):
        r=readonly_preflight(a.action=="postflight")
        save(d/("guest-"+a.action+".json"),r)
        if not r["ok"]:raise RuntimeError("GUEST_READONLY_CHECKS_FAILED")
        return
    if os.geteuid()!=0:raise RuntimeError("ROOT_REQUIRED_FOR_GUEST_TRANSACTION")
    if a.action=="prepare":
        if baseline.exists():raise RuntimeError("BASELINE_ALREADY_EXISTS")
        r=inventory(d)
        if r["blockers"]:raise RuntimeError("GUEST_INVENTORY_BLOCKERS")
        original=prepare()
        original["protected"]=protect_snapshot()
        if original["protected"]!=r["checks"]["protected"]["result"] or original["config"]!=r["checks"]["config"]["result"]:
            raise RuntimeError("INVENTORY_CHANGED")
        backup_files(d,original)
        save(baseline,original);return
    original=json.loads(baseline.read_text())
    verify_backup(d,original)
    if a.action=="apply":
        if protect_snapshot()!=original["protected"]:raise RuntimeError("PROTECTED_STATE_CHANGED_BEFORE_APPLY")
        save(d/"applied.json",apply(original,before_mutation=lambda:save(d/"apply-attempt.json",{"attempted":True,"instance":fingerprint()})));return
    if a.action=="restore":
        if not (d/"apply-attempt.json").is_file():
            # A pre-mutation refusal is not ownership of an external change.
            save(d/"restored.json",{"mutation_attempted":False,"restoration":"NOT_NEEDED_NO_OWNED_MUTATION"});return
        save(d/"restore-attempt.json",{"attempted":True})
        s=restore(original)
        protected=protect_snapshot()
        save(d/"restored.json",{"state":s,"config":config(),"protected":protected,"restoration":"VERIFIED" if protected==original["protected"] else "PROTECTED_STATE_CHANGED"})
        if protected!=original["protected"]:raise RuntimeError("PROTECTED_STATE_CHANGED")
        return
    s=state();c=config();instance=fingerprint();protected=protect_snapshot()
    ok=disabled(s) and not c["links"] and not c["runtime_links"] and same_fragment(c,original["config"]) and protected==original["protected"] and instance!=original["instance"] and vendor_provenance(c,SERVICE)==original["provenance"]
    if a.action=="final":ok=ok and instance==json.loads((d/"verify.json").read_text())["instance"]
    save(d/(a.action+".json"),{"state":s,"config":c,"instance":instance,"protected":protected,"verified":ok})
    if not ok:raise RuntimeError("RESTART_OR_PROTECTED_STATE_NOT_VERIFIED")
def main():
    # Root lock serializes approved guest operations, including a timed-out partial apply.
    if len(sys.argv)>1 and sys.argv[1] in ("preflight","postflight"):
        execute();return
    if os.geteuid()!=0:raise RuntimeError("ROOT_REQUIRED_FOR_GUEST_TRANSACTION")
    platform_check()
    with open("/run/lock/ch15-timesyncd-transaction.lock","a") as lock:
        until=time.monotonic()+30
        while True:
            try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);break
            except BlockingIOError:
                if time.monotonic()>until:raise RuntimeError("GUEST_LOCK_TIMEOUT")
                time.sleep(.2)
        execute()
if __name__=="__main__":main()
