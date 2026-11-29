import json, pathlib, subprocess, sys, time
out=pathlib.Path(sys.argv[1]);done=pathlib.Path(sys.argv[2])
bad=False
mode=sys.argv[3] if len(sys.argv)>3 else 'qualification'
if mode not in ('qualification','preflight'):raise ValueError('invalid mode')
def fingerprint():
    return {"boot_id":pathlib.Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
            "pid1_start_ticks":pathlib.Path("/proc/1/stat").read_text().rsplit(")",1)[1].split()[19]}
with out.open("x",buffering=1) as f:
    while True:
        t=time.monotonic_ns()
        p=subprocess.run(["systemctl","show","systemd-timesyncd.service","-p","ActiveState","-p","SubState","-p","UnitFileState","-p","MainPID"],text=True,capture_output=True,timeout=10)
        s=dict(x.split("=",1) for x in p.stdout.splitlines() if "=" in x)
        if mode=="qualification":
            expected=s=={"ActiveState":"inactive","SubState":"dead","UnitFileState":"disabled","MainPID":"0"}
        else:
            expected=(s.get("ActiveState"),s.get("SubState"),s.get("UnitFileState"))==("active","running","enabled") and s.get("MainPID","").isdigit() and int(s["MainPID"])>0
        ok=p.returncode==0 and expected
        f.write(json.dumps({"monotonic_ns":t,"state":s,"ok":ok,"mode":mode,"instance":fingerprint()})+"\n")
        bad|=not ok
        if done.exists():break
        time.sleep(2)
sys.exit(int(bad))
