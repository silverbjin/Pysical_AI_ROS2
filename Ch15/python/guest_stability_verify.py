"""Independent full-phase gate; no settings or clock writes."""
import json, pathlib, sys, re
from clock_cross_layer_analyzer import analyze_phase,read_jsonl
def phase(p):
    d=analyze_phase(p);reasons=[]
    if d["provisional_gate"]["result"]!="CANDIDATE_WITHIN_REVIEW_REQUIRED":reasons.append("CROSS_LAYER_GATE")
    try:
        h=read_jsonl(p/"host/samples.jsonl");t=read_jsonl(p/"timex-samples.jsonl");g=read_jsonl(p/"service-guard.jsonl")
        a,b=h[0]["monotonic_ns"],h[-1]["monotonic_ns"]
        if b-a<600e9:reasons.append("HOST_DURATION")
        if not g or not all(x["ok"] is True for x in g) or g[0]["monotonic_ns"]>a or g[-1]["monotonic_ns"]<b or any(not 0<y["monotonic_ns"]-x["monotonic_ns"]<=10e9 for x,y in zip(g,g[1:])):reasons.append("SERVICE_GUARD")
        if len(t)<120 or t[0]["monotonic_ns"]-a>10e9 or b-t[-1]["monotonic_ns"]>10e9 or any(not 0<y["monotonic_ns"]-x["monotonic_ns"]<=10e9 for x,y in zip(t,t[1:])):reasons.append("TIMEX_COVERAGE")
        if any(x["modes"]!=0 or abs((x["tick_us"]/10000-1)*1e6+x["freq_ppm"])>1000 for x in t):reasons.append("TIMEX_RATE")
        if not (p/"status.txt").read_text().startswith("EXIT=0\n"):reasons.append("GUEST_EXIT")
    except (OSError,ValueError,KeyError,IndexError,TypeError) as e:reasons.append("EVIDENCE_ERROR:"+type(e).__name__)
    return {"pass":not reasons,"reasons":reasons,"cross_layer":d}
def run(root):
    phases={n:phase(root/n) for n in ("idle","docker")}
    return {"guest_stability_candidate":all(x["pass"] for x in phases.values()),"phases":phases,"owner_environment_acceptance":False}
if __name__=="__main__":
    r=run(pathlib.Path(sys.argv[1]));pathlib.Path(sys.argv[2]).write_text(json.dumps(r,indent=2)+"\n");sys.exit(0 if r["guest_stability_candidate"] else 1)
