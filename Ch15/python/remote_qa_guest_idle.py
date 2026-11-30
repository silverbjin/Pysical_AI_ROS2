"""Request-owned idle phase collector (candidate, no real deployment).

Only the fixed 620 s entrypoint can be launched by the protected root gate.
All subprocesses inherit its systemd cgroup; this module only terminates
handles it created. No Docker, service control or clock-setting operation.
The short internal test seam never constitutes qualification evidence.
"""
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import time

PHASE_SECONDS=620
ENV={"PATH":"/usr/sbin:/usr/bin:/sbin:/bin","LC_ALL":"C","HOME":"/nonexistent"}


def checked(argv,timeout):
    p=subprocess.run(argv,capture_output=True,timeout=timeout,check=False,env=ENV,cwd="/")
    if p.returncode!=0 or len(p.stdout)>65536 or len(p.stderr)>65536 or p.stderr.strip():
        raise RuntimeError("IDLE_FIXED_COMMAND_FAILED:"+str(p.returncode))
    return p.stdout


def rows(path):
    data=path.read_bytes()
    if len(data)>32*1024*1024 or not data.endswith(b"\n"):
        raise ValueError("IDLE_EVIDENCE_FORMAT")
    return [json.loads(v) for v in data.splitlines()]


def sync(f):
    f.flush();os.fsync(f.fileno())


def terminate_owned(proc):
    if proc is None:return
    if proc.poll() is None:
        proc.terminate()
        try:proc.wait(5)
        except subprocess.TimeoutExpired:
            proc.kill();proc.wait(5)
    else:proc.wait()


def timex_sample(binary,f,previous):
    raw=checked([str(binary)],5)
    obj=json.loads(raw)
    if (not isinstance(obj,dict) or obj.get("modes")!=0
            or type(obj.get("monotonic_ns")) is not int or obj["monotonic_ns"]<=previous):
        raise ValueError("IDLE_TIMEX_RECEIPT")
    f.write(json.dumps(obj,separators=(",",":"),allow_nan=False)+"\n")
    sync(f)
    return obj["monotonic_ns"]


def guard_sample(path,mode,live=False):
    if live:
        data=path.read_bytes()
        if len(data)>32*1024*1024:raise ValueError("IDLE_EVIDENCE_FORMAT")
        # Writer is still live: ignore only its not-yet-complete last line.
        complete=data if data.endswith(b"\n") else data[:data.rfind(b"\n")+1]
        values=[json.loads(v) for v in complete.splitlines()]
        if not values:return []
    else:
        values=rows(path)
    if not values or any(x.get("ok") is not True or x.get("mode")!=mode for x in values):
        raise ValueError("IDLE_GUARD_FAILED")
    return values


def _collect(out,source,seconds,guard_source,guard_mode,*,phase="idle",before_start=None):
    """Trusted local test seam; production main supplies fixed source and 620s."""
    out=Path(out);source=Path(source)
    if phase not in ("idle","docker-host"):raise ValueError("FIXED_HOST_PHASE")
    if type(seconds) is not int or not 2<=seconds<=PHASE_SECONDS:
        raise ValueError("IDLE_DURATION")
    if not out.is_dir() or out.is_symlink() or any(out.iterdir()):
        raise ValueError("IDLE_OUTPUT_NOT_EMPTY")
    guard=host=None
    with tempfile.TemporaryDirectory(prefix=".timex-",dir=out) as tmp:
        tmp=Path(tmp);binary=tmp/"timex";done=tmp/"guard-done"
        with (out/"timex-build.log").open("xb") as log:
            build=subprocess.run(["/usr/bin/cc","-Wall","-Wextra",str(source/"clock_timex_read.c"),
                                  "-o",str(binary)],stdout=log,stderr=subprocess.STDOUT,
                                  timeout=30,check=False,cwd="/",env=ENV)
            if build.returncode!=0:raise RuntimeError("IDLE_TIMEX_BUILD_FAILED")
        try:
            with (out/"service-guard.log").open("xb") as glog,(out/"host.log").open("xb") as hlog, \
                 (out/"timex-samples.jsonl").open("x",encoding="ascii",newline="\n") as tlog:
                guard=subprocess.Popen(["/usr/bin/python3","-I","-B",str(guard_source),
                    str(out/"service-guard.jsonl"),str(done),guard_mode],
                    stdout=glog,stderr=subprocess.STDOUT,cwd="/",env=ENV)
                limit=time.monotonic()+15
                while True:
                    if guard.poll() is not None:raise RuntimeError("IDLE_GUARD_EARLY_EXIT")
                    if (out/"service-guard.jsonl").exists() and (out/"service-guard.jsonl").stat().st_size:
                        if guard_sample(out/"service-guard.jsonl",guard_mode,live=True):break
                    if time.monotonic()>=limit:raise TimeoutError("IDLE_GUARD_NOT_READY")
                    time.sleep(.05)
                last=timex_sample(binary,tlog,0)
                if before_start is not None:
                    if phase!="docker-host" or not callable(before_start):raise ValueError("FIXED_LOAD_BARRIER")
                    next_t=time.monotonic()+5;next_g=time.monotonic()+2
                    def tick():
                        nonlocal last,next_t,next_g
                        now=time.monotonic()
                        if guard.poll() is not None:raise RuntimeError("IDLE_GUARD_EARLY_EXIT")
                        if now>=next_t:last=timex_sample(binary,tlog,last);next_t=now+5
                        if now>=next_g:guard_sample(out/"service-guard.jsonl",guard_mode,live=True);next_g=now+2
                    before_start(tick)
                    last=timex_sample(binary,tlog,last)
                host=subprocess.Popen(["/usr/bin/python3","-I","-B",str(source/"clock_diag.py"),
                    "--scope","wsl_host","--duration",str(seconds),"--out",str(out/"host")],
                    stdout=hlog,stderr=subprocess.STDOUT,cwd="/",env=ENV)
                start=time.monotonic();next_timex=start+5;next_guard=start+2
                while host.poll() is None:
                    now=time.monotonic()
                    if now-start>seconds+30:raise TimeoutError("IDLE_HOST_DEADLINE")
                    if guard.poll() is not None:raise RuntimeError("IDLE_GUARD_EARLY_EXIT")
                    if now>=next_timex:
                        last=timex_sample(binary,tlog,last);next_timex+=5
                    if now>=next_guard:
                        guard_sample(out/"service-guard.jsonl",guard_mode,live=True);next_guard+=2
                    time.sleep(.1)
                if host.returncode!=0:raise RuntimeError("IDLE_HOST_EXIT")
                last=timex_sample(binary,tlog,last)
                with done.open("xb") as f:sync(f)
                if guard.wait(15)!=0:raise RuntimeError("IDLE_GUARD_EXIT")
                samples=rows(out/"host/samples.jsonl")
                guard_rows=guard_sample(out/"service-guard.jsonl",guard_mode)
                timex=rows(out/"timex-samples.jsonl")
                if len(samples)<2 or len(timex)<2:
                    raise ValueError("IDLE_SAMPLE_COVERAGE")
                first=samples[0]["monotonic_ns"];end=samples[-1]["monotonic_ns"]
                if (guard_rows[0]["monotonic_ns"]>first or guard_rows[-1]["monotonic_ns"]<end
                        or timex[0]["monotonic_ns"]>first or timex[-1]["monotonic_ns"]<end):
                    raise ValueError("IDLE_GUARD_TIMEX_WINDOW")
                rec={"scope":"RQA_IDLE_PHASE_EVIDENCE_ONLY" if phase=="idle" else "RQA_LOAD_HOST_PHASE_EVIDENCE_ONLY","requested_seconds":seconds,
                     "guard_mode":guard_mode,"host_samples":len(samples),
                     "guard_samples":len(guard_rows),"timex_samples":len(timex),
                     "host_duration_ns":end-first,"owner_environment_acceptance":False}
                # A short test cannot be mislabeled as qualification output.
                rec["qualification_duration_candidate"]=seconds==PHASE_SECONDS and guard_mode=="qualification" and end-first>=600_000_000_000
                with (out/"guest-phase.json").open("x",encoding="ascii") as f:
                    json.dump(rec,f,sort_keys=True);f.write("\n");sync(f)
                with (out/"status.txt").open("x",encoding="ascii") as f:
                    f.write("EXIT=0\nREVIEW_REQUIRED\n");sync(f)
                return rec
        finally:
            terminate_owned(host)
            terminate_owned(guard)


def main():
    if len(sys.argv)!=4 or not sys.flags.isolated or not sys.dont_write_bytecode:
        raise ValueError("FIXED_IDLE_ARGUMENTS")
    import re
    pin,manifest_sha,rid=sys.argv[1:]
    if (not re.fullmatch(r"[0-9a-f]{40}",pin) or not re.fullmatch(r"[0-9a-f]{64}",manifest_sha)
            or not re.fullmatch(r"[0-9a-f]{32}",rid)):
        raise ValueError("FIXED_IDLE_IDENTITY")
    root=Path("/opt/ch15-rqa")/pin
    if Path(__file__).resolve()!=root/"python/remote_qa_guest_idle.py":
        raise ValueError("FIXED_IDLE_PATH")
    sys.path.insert(0,str(root/"python"))
    import remote_qa_guest_launch as launch
    if sys.platform!="linux" or os.getuid()==0 or os.getgid()==0 or 0 in os.getgroups():
        raise ValueError("NORMAL_IDLE_USER_REQUIRED")
    if os.environ.get("WSL_DISTRO_NAME")!="Ubuntu-24.04" or "microsoft-standard-wsl2" not in os.uname().release.lower():
        raise ValueError("IDLE_WSL_PLATFORM")
    if launch.verify_bundle(pin,manifest_sha)!=root:
        raise ValueError("IDLE_BUNDLE")
    out=launch.STATE/rid/"idle"
    launch.protected_dir(out.parent)
    s=out.lstat()
    if (not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or s.st_gid!=os.getgid()
            or stat.S_IMODE(s.st_mode)!=0o700):
        raise ValueError("IDLE_OUTPUT_PERMISSIONS")
    for p in (root,*root.rglob("*"),out):
        launch.native_root_device(p)
    result=_collect(out,root/"python",PHASE_SECONDS,root/"python/guest_stability_guard.py","qualification")
    if result["qualification_duration_candidate"] is not True:
        raise ValueError("IDLE_DURATION_INCOMPLETE")


if __name__=="__main__":
    main()
