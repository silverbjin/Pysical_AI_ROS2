"""Reuse final Windows artifacts, test exact embedded collector on Linux without changing a clock service."""
import hashlib,io,json,os,pathlib,subprocess,sys,zipfile
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
    if not ok:raise AssertionError(msg)
def verify(archive,output,pin,source_sha):
    with zipfile.ZipFile(archive) as z:
        names=[n for n in z.namelist() if n.startswith("guest-native-bundle/") and n.endswith(".zip")]
        require(len(names)==1,"NATIVE_BUNDLE_COUNT")
        name=names[0];raw=z.read(name)
        require(sha(raw)==z.read(name+".sha256").decode().split()[0],"NATIVE_ZIP_SHA")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        entries={}
        for i in z.infolist():
            n=i.filename.replace("\\","/")
            if n.endswith("/"):continue
            require(n not in entries and not n.startswith("/") and ".." not in pathlib.PurePosixPath(n).parts and ":" not in n,"ZIP_NAME")
            entries[n]=z.read(i)
        rows=[l.split("  ",1) for l in entries["manifest.sha256"].decode().splitlines()]
        require(len(rows)==13 and len({n for h,n in rows})==13 and set(entries)=={n for h,n in rows}|{"manifest.sha256"},"MANIFEST_SET")
        require(all(sha(entries[n])==h for h,n in rows),"MANIFEST_SHA")
        require(sha(entries["executed-source.ps1"])==source_sha,"RAW_SOURCE")
        r=json.loads(entries["source-receipt.json"])
        require(r["source_pin"]==pin and len(r["files"])==10,"RECEIPT")
        for f in r["files"]:
            n="source/"+f["path"]
            require(sha(entries[n])==f["sha256"],"BUNDLE_HASH")
            p=output/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(entries[n])
    return output/"source"
def main():
    root=pathlib.Path(sys.argv[1]).resolve();pin=sys.argv[2];source_sha=sys.argv[3]
    sources=[verify(x,root/("bundle"+str(i)),pin,source_sha) for i,x in enumerate(sorted(root.glob("*.zip")))]
    require(len(sources)==2,"BOTH_SHELLS")
    a,b=sources
    require({p.relative_to(a):sha(p.read_bytes()) for p in a.rglob("*") if p.is_file()}=={p.relative_to(b):sha(p.read_bytes()) for p in b.rglob("*") if p.is_file()},"SHELL_BUNDLE_DRIFT")
    for name in ("clock_diag_cross_layer.sh","clock_diag_wsl2.sh"):
        subprocess.run(["bash","-n",str(a/"scripts"/name)],check=True)
    # A fixture systemctl exposes the approved disabled state. Actual native host clock and
    # modes=0 timex are measured. No service change or Docker run in this smoke test.
    stub=root/"stub";stub.mkdir()
    (stub/"systemctl").write_text("#!/bin/sh\nprintf '%s\\n' 'ActiveState=inactive' 'SubState=dead' 'UnitFileState=disabled' 'MainPID=0'\n")
    (stub/"systemctl").chmod(0o755)
    env=dict(os.environ,PATH=str(stub)+":"+os.environ["PATH"])
    out=root/"idle-smoke"
    subprocess.run(["bash",str(a/"scripts/clock_diag_cross_layer.sh"),str(out),"12","idle"],env=env,check=True,timeout=45)
    read=lambda p:[json.loads(l) for l in p.read_text().splitlines()]
    h=read(out/"host/samples.jsonl");g=read(out/"service-guard.jsonl");t=read(out/"timex-samples.jsonl")
    require(len(h)>100 and len(g)>3 and len(t)>=3,"SAMPLE_COUNT")
    require(g[0]["monotonic_ns"]<=h[0]["monotonic_ns"]<=h[-1]["monotonic_ns"]<=g[-1]["monotonic_ns"],"GUARD_ENDPOINTS")
    require(all(x["ok"] and x["instance"]==g[0]["instance"] for x in g),"GUARD_STATE")
    require(all(x["modes"]==0 for x in t),"TIMEX_READ_ONLY")
    # Real complete-duration synthetic timebase exercises the exact analyzer, not a mock.
    sys.path.insert(0,str(a/"python"))
    from guest_stability_verify import phase,run
    N=10**9;start=100*N;instance=g[0]["instance"];disabled=g[0]["state"]
    def write(p,rows):
        p.parent.mkdir(parents=True,exist_ok=True);p.write_text("".join(json.dumps(x)+"\n" for x in rows))
    def fixture(p,load=False):
        def samples(keys,scope):
            return [{"scope":scope,"sim_time":False,"monotonic_ns":m,"reads":{k:{"m0":m,"m1":m,"value_ns":m+(1000*N if k=="realtime" else 0)} for k in keys}} for m in range(start,start+621*N,100_000_000)]
        base=["realtime","monotonic_raw","boottime"]
        write(p/"host/samples.jsonl",samples(base,"wsl_host"))
        write(p/"windows.jsonl",samples(["realtime"],"windows"))
        def anchor(m,tag):
            return {"phase":tag,"qpc_before_ns":m-1000,"qpc_after_ns":m+1000,"guest":{"monotonic_ns":m,"reads":{k:{"value_ns":m+(1000*N if k=="realtime" else 0)} for k in base}}}
        write(p/"anchors.jsonl",[anchor(start,"before"),anchor(start+620*N,"after")])
        if load:
            for name in ("container","container_ros"):
                write(p/name/"samples.jsonl",samples(base+(["system_time","steady_time","ros_time"] if name=="container_ros" else []),"container_idle"))
                write(p/(name+"-anchors.jsonl"),[anchor(start+N,"before"),anchor(start+619*N,"after")])
        write(p/"service-guard.jsonl",[{"monotonic_ns":m,"ok":True,"state":disabled,"instance":instance} for m in range(start-N,start+623*N,2*N)])
        write(p/"timex-samples.jsonl",[{"monotonic_ns":m,"modes":0,"tick_us":10000,"freq_ppm":0} for m in range(start,start+621*N,5*N)])
        (p/"status.txt").write_text("EXIT=0\nREVIEW_REQUIRED\n")
    synth=root/"synthetic"
    fixture(synth/"idle");fixture(synth/"docker",True)
    good=run(synth,instance)
    require(good["guest_stability_candidate"],"FULL_600_SYNTHETIC_GATE:"+str({k:v["reasons"] for k,v in good["phases"].items()}))
    p=synth/"docker/host/samples.jsonl";rows=read(p)
    for r in rows[2000:]:r["reads"]["realtime"]["value_ns"]+=2*N
    write(p,rows)
    require(not run(synth,instance)["guest_stability_candidate"],"STEP_FALSE_PASS")
    result={"scope":"NATIVE_LINUX_12S_WITH_SERVICE_READ_FIXTURE_AND_SYNTHETIC_620S_FULL_ANALYZER","source_sha256":source_sha,"host_samples":len(h),"guard_samples":len(g),"timex_samples":len(t),"full_duration_fixture_pass":True,"injected_step_rejected":True,"actual_wsl_owner_acceptance":False}
    (root/"native-smoke-receipt.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result))
if __name__=="__main__":main()
