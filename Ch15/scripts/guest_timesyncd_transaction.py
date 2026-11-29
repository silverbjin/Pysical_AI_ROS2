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
    # Include aliases that resolve to this exact unit. Never touch unrelated files.
    paths={}
    for p in base.rglob("*"):
        if p.is_symlink() and p.resolve().name==unit:
            paths[str(p.relative_to(base))]=os.readlink(p)
    return paths
def config(unit=SERVICE):
    s=state(unit);fragment=Path(s["FragmentPath"])
    if not fragment.is_file() or s["DropInPaths"]:raise RuntimeError("CUSTOM_OR_MISSING_UNIT")
    return {"fragment":str(fragment),"sha256":sha(fragment),"links":links(unit),
            "unit_file_state":s["UnitFileState"]}
def active(s):return (s["LoadState"],s["ActiveState"],s["SubState"],s["UnitFileState"])==("loaded","active","running","enabled") and int(s["MainPID"])>0
def disabled(s):return (s["LoadState"],s["ActiveState"],s["SubState"],s["UnitFileState"],s["MainPID"])==("loaded","inactive","dead","disabled","0")
def same_fragment(a,b):return a["fragment"]==b["fragment"] and a["sha256"]==b["sha256"]
def prepare(unit=SERVICE,expected_links=None):
    s=state(unit);c=config(unit)
    if not active(s):raise RuntimeError("ORIGINAL_ACTIVE_ENABLED_REQUIRED")
    if expected_links is not None and set(c["links"])!=set(expected_links):raise RuntimeError("NONSTANDARD_ENABLE_LINKS")
    return {"state":s,"config":c,"instance":fingerprint()}
def apply(original,unit=SERVICE):
    if fingerprint()!=original["instance"] or not active(state(unit)) or config(unit)!=original["config"]:raise RuntimeError("BASELINE_CHANGED")
    cmd(["systemctl","disable","--now",unit],timeout=60)
    s=state(unit);c=config(unit)
    if not disabled(s) or c["links"] or not same_fragment(c,original["config"]):raise RuntimeError("DISABLE_NOT_VERIFIED")
    return s
def restore(original,unit=SERVICE):
    s=state(unit);c=config(unit)
    if not same_fragment(c,original["config"]):raise RuntimeError("UNIT_CHANGED_NO_AUTOMATIC_RESTORE")
    if s["UnitFileState"] not in ("enabled","disabled") or s["ActiveState"] not in ("active","inactive","failed"):raise RuntimeError("UNEXPECTED_STATE_NO_AUTOMATIC_RESTORE")
    if any(k not in original["config"]["links"] or v!=original["config"]["links"][k] for k,v in c["links"].items()):
        raise RuntimeError("FOREIGN_LINK_NO_AUTOMATIC_RESTORE")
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
def readonly_preflight():
    platform_check()
    if os.geteuid()==0:raise RuntimeError("NORMAL_WSL_USER_REQUIRED")
    cmd(["docker","image","inspect",IMAGE])
    if cmd(["docker","ps","-q"]).stdout.strip():raise RuntimeError("ACTIVE_CONTAINERS_BLOCK_DISTRO_RESTART")
    cmd(["cc","--version"]);cmd(["python3","--version"])
    return {"instance":fingerprint(),"service":state()}
def protect_snapshot():
    # Read-only; compare configuration, not PIDs across the approved restart.
    out={}
    for unit in ("chrony.service","chronyd.service","ntp.service","ntpsec.service"):
        s=state(unit);frag=s["FragmentPath"]
        out[unit]={"LoadState":s["LoadState"],"UnitFileState":s["UnitFileState"],"FragmentPath":frag,
                   "fragment_sha256":sha(frag) if frag and Path(frag).is_file() else None,
                   "DropInPaths":s["DropInPaths"]}
    out["clocksource"]=Path("/sys/devices/system/clocksource/clocksource0/current_clocksource").read_text().strip()
    out["kernel_cmdline"]=Path("/proc/cmdline").read_text().strip()
    p=Path("/sys/module/hv_utils/parameters/timesync_implicit")
    out["hv_timesync_implicit"]=p.read_text().strip() if p.exists() else None
    return out
def execute():
    p=argparse.ArgumentParser();p.add_argument("action",choices=["preflight","prepare","apply","verify","restore","final"]);p.add_argument("directory",type=Path);a=p.parse_args()
    platform_check()
    d=a.directory;baseline=d/"original.json"
    if a.action=="preflight":
        save(d/"guest-preflight.json",readonly_preflight());return
    if os.geteuid()!=0:raise RuntimeError("ROOT_REQUIRED_FOR_GUEST_TRANSACTION")
    if a.action=="prepare":
        if baseline.exists():raise RuntimeError("BASELINE_ALREADY_EXISTS")
        expected={"sysinit.target.wants/systemd-timesyncd.service","dbus-org.freedesktop.timesync1.service"}
        original=prepare(expected_links=expected)
        original["protected"]=protect_snapshot()
        if original["protected"]["hv_timesync_implicit"] not in ("1","Y","y"):raise RuntimeError("HYPERV_IMPLICIT_SYNC_NOT_CONFIRMED")
        (d/"unit-file.backup").write_bytes(Path(original["config"]["fragment"]).read_bytes())
        if sha(d/"unit-file.backup")!=original["config"]["sha256"]:raise RuntimeError("UNIT_BACKUP_SHA_MISMATCH")
        save(baseline,original);return
    original=json.loads(baseline.read_text())
    if sha(d/"unit-file.backup")!=original["config"]["sha256"]:raise RuntimeError("UNIT_BACKUP_SHA_MISMATCH")
    if a.action=="apply":
        if protect_snapshot()!=original["protected"]:raise RuntimeError("PROTECTED_STATE_CHANGED_BEFORE_APPLY")
        save(d/"apply-attempt.json",{"attempted":True})
        save(d/"applied.json",apply(original));return
    if a.action=="restore":
        save(d/"restore-attempt.json",{"attempted":True})
        s=restore(original)
        protected=protect_snapshot()
        save(d/"restored.json",{"state":s,"config":config(),"protected":protected})
        if protected!=original["protected"]:raise RuntimeError("PROTECTED_STATE_CHANGED")
        return
    s=state();c=config();instance=fingerprint();protected=protect_snapshot()
    ok=disabled(s) and not c["links"] and same_fragment(c,original["config"]) and protected==original["protected"] and instance!=original["instance"]
    if a.action=="final":ok=ok and instance==json.loads((d/"verify.json").read_text())["instance"]
    save(d/(a.action+".json"),{"state":s,"config":c,"instance":instance,"protected":protected,"verified":ok})
    if not ok:raise RuntimeError("RESTART_OR_PROTECTED_STATE_NOT_VERIFIED")
def main():
    # Root lock serializes approved guest operations, including a timed-out partial apply.
    if len(sys.argv)>1 and sys.argv[1]=="preflight":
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
