"""Actual Linux Docker/ROS plumbing witness from exact Windows-produced bundle.
Service state and Windows/QPC records in this test are fixtures, not WSL2 evidence.
"""
import hashlib,io,json,os,pathlib,subprocess,sys,zipfile
def sha(b):return hashlib.sha256(b).hexdigest()
def require(x,m):
    if not x:raise RuntimeError(m)
def extract(root,out,pin,source_sha):
    archives=[]
    for p in root.rglob("*.zip"):
        with zipfile.ZipFile(p) as z:
            if "executed-source.ps1" not in z.namelist():continue
            entries={}
            for i in z.infolist():
                n=i.filename.replace("\\","/")
                if i.is_dir() or n.endswith("/"):continue
                require(n not in entries and not n.startswith("/") and ".." not in pathlib.PurePosixPath(n).parts,"ZIP_NAME")
                entries[n]=z.read(i)
        require(sha(p.read_bytes())==pathlib.Path(str(p)+".sha256").read_text().split()[0],"ZIP_HASH")
        rows=[l.split("  ",1) for l in entries["manifest.sha256"].decode().splitlines()]
        require(len(rows)==15 and {n for h,n in rows}==set(entries)-{"manifest.sha256"},"MANIFEST_SET")
        require(all(sha(entries[n])==h for h,n in rows),"MANIFEST_SHA")
        require(sha(entries["executed-source.ps1"])==source_sha,"RAW_SOURCE")
        r=json.loads(entries["source-receipt.json"])
        require(r["source_pin"]==pin and len(r["files"])==12,"RECEIPT")
        for f in r["files"]:
            n="source/"+f["path"];require(sha(entries[n])==f["sha256"],"BUNDLE_HASH")
            p=out/n;p.parent.mkdir(parents=True,exist_ok=True)
            if p.exists():require(p.read_bytes()==entries[n],"BOTH_SHELLS_IDENTICAL")
            else:p.write_bytes(entries[n])
        archives.append(str(p))
    require(len(archives)==2,"BOTH_SHELLS")
    return out/"source"
def main():
    root=pathlib.Path(sys.argv[1]).resolve();out=pathlib.Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
    src=extract(root,out,sys.argv[3],sys.argv[4]);stub=out/"stub";stub.mkdir()
    (stub/"systemctl").write_text("#!/bin/sh\nprintf '%s\\n' 'ActiveState=active' 'SubState=running' 'UnitFileState=enabled' 'MainPID=100'\n")
    (stub/"systemctl").chmod(0o755)
    env=dict(os.environ,PATH=str(stub)+":"+os.environ["PATH"])
    sys.path.insert(0,str(src/"python"))
    from clock_cross_layer_analyzer import read_jsonl,choose
    results={}
    for phase in ("idle","docker"):
        p=out/phase
        subprocess.run(["bash",str(src/"scripts/clock_diag_cross_layer.sh"),str(p),"30",phase,"preflight"],env=env,check=True,timeout=120)
        h=read_jsonl(p/"host/samples.jsonl");g=read_jsonl(p/"service-guard.jsonl");t=read_jsonl(p/"timex-samples.jsonl")
        require(len(h)>=100 and h[-1]["monotonic_ns"]-h[0]["monotonic_ns"]>=20e9,"HOST_DURATION")
        require(g[0]["monotonic_ns"]<=h[0]["monotonic_ns"] and g[-1]["monotonic_ns"]>=h[-1]["monotonic_ns"],"GUARD_ENDPOINTS")
        require(all(x["mode"]=="preflight" and x["ok"] and x["instance"]==g[0]["instance"] for x in g),"SERVICE_GUARD")
        require(len(t)>=4 and all(x["modes"]==0 for x in t),"TIMEX")
        r={"host":len(h),"guard":len(g),"timex":len(t)}
        if phase=="docker":
            for label in ("container","container_ros"):
                samples=read_jsonl(p/label/"samples.jsonl");a=read_jsonl(p/(label+"-anchors.jsonl"))
                require(len(samples)>=100 and samples[-1]["monotonic_ns"]-samples[0]["monotonic_ns"]>=20e9,"CONTAINER_DURATION")
                require(choose(a,"before") and choose(a,"after"),"DOCKER_RPC")
                if label=="container_ros":require(all(x["sim_time"] is False and {"system_time","steady_time","ros_time"}<=x["reads"].keys() for x in samples),"ROS_NATIVE_CLOCKS")
                r[label]=len(samples);r[label+"_rpc_rows"]=len(a)
            require(not (p/"residual-diagnostic-containers.txt").read_text().strip(),"RESIDUAL")
        results[phase]=r
    receipt={"scope":"NATIVE_LINUX_ACTUAL_DOCKER_ROS_30S_SERVICE_STATE_FIXTURE","phases":results,"actual_wsl2":False,"owner_acceptance":False,"source_sha256":sys.argv[4]}
    (out/"native-preflight-receipt.json").write_text(json.dumps(receipt,indent=2))
    print(json.dumps(receipt))
if __name__=="__main__":main()
