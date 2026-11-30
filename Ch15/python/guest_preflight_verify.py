"""Pre-mutation end-to-end plumbing smoke. Never grants clock stability."""
import json,pathlib,sys
from clock_cross_layer_analyzer import read_jsonl,choose
def verify(root,instance):
    checks={}
    status=json.loads((root/"status.json").read_text(encoding="utf-8-sig"))
    if status.get("mode")!="preflight" or status.get("result")!="COLLECTION_COMPLETE_REVIEW_REQUIRED":
        raise RuntimeError("PREFLIGHT_COLLECTOR_EXIT")
    for mode in ("idle","docker"):
        p=root/mode
        files={"host":p/"host/samples.jsonl","windows":p/"windows.jsonl"}
        if mode=="docker":
            files.update(container=p/"container/samples.jsonl",container_ros=p/"container_ros/samples.jsonl")
        counts={}
        for name,path in files.items():
            rows=read_jsonl(path)
            if len(rows)<100 or rows[-1]["monotonic_ns"]-rows[0]["monotonic_ns"]<20e9:
                raise RuntimeError(mode+":"+name+":SMOKE_DURATION")
            if any(y["monotonic_ns"]<=x["monotonic_ns"] for x,y in zip(rows,rows[1:])):
                raise RuntimeError(mode+":"+name+":MONOTONIC_ORDER")
            if name=="container_ros" and not all(x["sim_time"] is False and {"system_time","steady_time","ros_time"}<=x["reads"].keys() for x in rows):
                raise RuntimeError("SMOKE_ROS_CLOCKS")
            counts[name]=len(rows)
        for f in ("anchors.jsonl",)+(("container-anchors.jsonl","container_ros-anchors.jsonl") if mode=="docker" else ()):
            rows=read_jsonl(p/f)
            if not choose(rows,"before") or not choose(rows,"after"):raise RuntimeError(mode+":"+f+":RPC_BOUNDARY")
        h=read_jsonl(files["host"]);g=read_jsonl(p/"service-guard.jsonl");t=read_jsonl(p/"timex-samples.jsonl")
        if not g or not all(x.get("mode")=="preflight" and x["ok"] and x["instance"]==instance for x in g) or g[0]["monotonic_ns"]>h[0]["monotonic_ns"] or g[-1]["monotonic_ns"]<h[-1]["monotonic_ns"]:raise RuntimeError("SMOKE_SERVICE_GUARD")
        if len(t)<4 or any(x["modes"]!=0 for x in t):raise RuntimeError("SMOKE_TIMEX")
        if not (p/"status.txt").read_text().startswith("EXIT=0\n"):raise RuntimeError("SMOKE_CHILD_EXIT")
        if mode=="docker" and (p/"residual-diagnostic-containers.txt").read_text().strip():raise RuntimeError("SMOKE_CONTAINER_RESIDUAL")
        checks[mode]={"counts":counts,"service_samples":len(g),"timex_samples":len(t)}
    return {"scope":"PREFLIGHT_PLUMBING_ONLY","pass":True,"phases":checks,"guest_stability_candidate":False,"owner_environment_acceptance":False}
if __name__=="__main__":
    p=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);original=json.loads(pathlib.Path(sys.argv[3]).read_text())
    try:r=verify(p,original["instance"])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,IndexError) as e:r={"scope":"PREFLIGHT_PLUMBING_ONLY","pass":False,"error":str(e),"guest_stability_candidate":False,"owner_environment_acceptance":False}
    out.write_text(json.dumps(r,indent=2)+"\n");raise SystemExit(0 if r["pass"] else 1)
