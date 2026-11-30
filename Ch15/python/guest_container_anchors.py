"""Read-only Docker RPC anchor collector with bounded cold-start retries."""
import argparse,json,subprocess,time
from pathlib import Path
from clock_cross_layer_analyzer import choose,read_jsonl

def collect(path,name,label,seconds):
    start=time.monotonic();end=start+seconds
    f=path/(label+"-anchors.jsonl")
    code='import json,sys;sys.path.insert(0,"/diag");from clock_diag import sample;print(json.dumps(sample(scope="container_idle")))'
    with f.open("x",buffering=1) as out:
        for phase,target in (("before",start),("after",end-5)):
            time.sleep(max(0,target-time.monotonic()))
            deadline=target+(min(10,seconds/4) if phase=="before" else 4)
            valid=0
            while time.monotonic()<deadline and valid<5:
                q0=time.monotonic_ns();guest=None;error=None
                try:
                    p=subprocess.run(["docker","exec",name,"python3","-c",code],capture_output=True,text=True,timeout=1,check=True)
                    guest=json.loads(p.stdout)
                except (subprocess.SubprocessError,ValueError,OSError) as e:error=type(e).__name__
                q1=time.monotonic_ns()
                out.write(json.dumps(dict(phase=phase,qpc_before_ns=q0,qpc_after_ns=q1,guest=guest,error=error))+"\n")
                if guest and q1-q0<=500_000_000:valid+=1
                time.sleep(.1)
    rows=read_jsonl(f)
    return 0 if choose(rows,"before") and choose(rows,"after") else 1
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("path",type=Path);p.add_argument("--docker-anchor",required=True);p.add_argument("--label",choices=("container","container_ros"),required=True);p.add_argument("--seconds",type=int,required=True);a=p.parse_args()
    if not 20<=a.seconds<=1200:p.error("duration")
    raise SystemExit(collect(a.path,a.docker_anchor,a.label,a.seconds))
