"""Independent full-phase gate; no settings or clock writes."""
import json, pathlib, sys, re
from clock_cross_layer_analyzer import analyze_phase,read_jsonl
def phase(p,instance):
    d=analyze_phase(p);reasons=[]
    if d["provisional_gate"]["result"]!="CANDIDATE_WITHIN_REVIEW_REQUIRED":reasons.append("CROSS_LAYER_GATE")
    try:
        h=read_jsonl(p/"host/samples.jsonl");t=read_jsonl(p/"timex-samples.jsonl");g=read_jsonl(p/"service-guard.jsonl")
        a,b=h[0]["monotonic_ns"],h[-1]["monotonic_ns"]
        if b-a<600e9:reasons.append("HOST_DURATION")
        if not g or not all(x["ok"] is True and x.get("mode")=="qualification" and x["instance"]==instance and x["state"]=={"ActiveState":"inactive","SubState":"dead","UnitFileState":"disabled","MainPID":"0"} for x in g) or g[0]["monotonic_ns"]>a or g[-1]["monotonic_ns"]<b or any(not 0<y["monotonic_ns"]-x["monotonic_ns"]<=10e9 for x,y in zip(g,g[1:])):reasons.append("SERVICE_GUARD")
        if len(t)<120 or abs(t[0]["monotonic_ns"]-a)>10e9 or abs(b-t[-1]["monotonic_ns"])>10e9 or any(not 0<y["monotonic_ns"]-x["monotonic_ns"]<=10e9 for x,y in zip(t,t[1:])):reasons.append("TIMEX_COVERAGE")
        if any(x["modes"]!=0 or abs((x["tick_us"]/10000-1)*1e6+x["freq_ppm"])>1000 for x in t):reasons.append("TIMEX_RATE")
        if not (p/"status.txt").read_text().startswith("EXIT=0\n"):reasons.append("GUEST_EXIT")
        if p.name=="docker" and (not (p/"residual-diagnostic-containers.txt").is_file() or (p/"residual-diagnostic-containers.txt").read_text().strip()):reasons.append("RESIDUAL_DIAGNOSTIC_CONTAINERS")
    except (OSError,ValueError,KeyError,IndexError,TypeError) as e:reasons.append("EVIDENCE_ERROR:"+type(e).__name__)
    return {"pass":not reasons,"reasons":reasons,"cross_layer":d}
def run(root,instance):
    phases={n:phase(root/n,instance) for n in ("idle","docker")}
    return {"guest_stability_candidate":all(x["pass"] for x in phases.values()),"phases":phases,"owner_environment_acceptance":False}
if __name__=="__main__":
    instance=json.loads(pathlib.Path(sys.argv[3]).read_text())["instance"];r=run(pathlib.Path(sys.argv[1]),instance);pathlib.Path(sys.argv[2]).write_text(json.dumps(r,indent=2)+"\n");sys.exit(0 if r["guest_stability_candidate"] else 1)
