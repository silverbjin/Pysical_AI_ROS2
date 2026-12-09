#!/usr/bin/env python3
"""Archived R02 terminal approach only; no new control or physical execution.
Prepare exact saved pose/XY path pairs for the existing native v51 carrot probe.
The reconstructed two-point plan is not the original live transformed plan.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

PIN = 'ad0e75b9830380f19ac06cb76dc0974190cbf7cd'
TIMES = (54.36,55.92,55.96,56.,56.2,56.5,57.,58.5,67.24,95.54)
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def prepare(root,out):
    entries={}
    for line in (root/'SHA256SUMS').read_text().splitlines():
        sha,n=line.split(maxsplit=1);n=n.removeprefix('./')
        assert n not in entries and not Path(n).is_absolute() and '..' not in Path(n).parts
        assert digest(root/n)==sha,n
        entries[n]=sha
    assert len(entries)==84 and (root/'source_sha.txt').read_text().strip()==PIN
    def load(n):return json.loads((root/'basic/case'/n).read_text())
    nav=load('navigation_summary.json');result=load('basic_result.json')
    assert result['result']=='FAIL' and sum(result['checks'].values())==3
    assert nav['terminal_status']==5
    plans=load('plans.json');assert len(plans)==3
    plan=plans[-1];target=nav['target'];assert math.dist(plan[-1],target[:2])<1e-6
    rows=[json.loads(line) for line in (root/'basic/case/engine_observations.jsonl').read_text().splitlines()]
    data=[];lines=[]
    for i,t in enumerate(TIMES):
        r=min(rows,key=lambda r:abs(r['sim_s']-t));assert abs(r['sim_s']-t)<1e-6
        x,y=r['qpos'][:2];w,a,b,c=r['qpos'][3:7]
        yaw=math.atan2(2*(w*c+a*b),1-2*(b*b+c*c))
        def tf(pt):
            dx,dy=pt[0]-x,pt[1]-y
            return (dx*math.cos(yaw)+dy*math.sin(yaw),-dx*math.sin(yaw)+dy*math.cos(yaw))
        pts=[tf(v) for v in plan[-2:]]
        data.append(dict(label=i,sim_s=t,xy=[x,y],yaw=yaw,target_local=tf(target),plan_tail_local=pts,vx=r['vx'],wz=r['wz']))
        lines.append(str(i)+' 2 '+' '.join(format(v,'.17g') for q in pts for v in q))
    out.mkdir(parents=True,exist_ok=True)
    (out/'input.txt').write_text('\n'.join(lines)+'\n')
    (out/'input_metadata.json').write_text(json.dumps(dict(source_pin=PIN,verified_members=84,
        plan_tangent_rad=math.atan2(plan[-1][1]-plan[-2][1],plan[-1][0]-plan[-2][0]),target=target,rows=data,
        scope='saved final XY plan tail transformed by actual saved body yaw; not live controller replay'),indent=2)+'\n')

def review(out):
    meta=json.loads((out/'input_metadata.json').read_text());native={}
    for line in (out/'native.txt').read_text().splitlines():
        label,dist,after,x,y,k=line.split();key=(int(label),float(dist),int(after))
        assert key not in native
        x,y,k=map(float,(x,y,k));assert all(map(math.isfinite,(x,y,k)))
        native[key]=(x,y,k)
    assert len(native)==len(meta['rows'])*4
    result=[]
    for r in meta['rows']:
        i=r['label'];q=r['target_local'];g=math.hypot(*q)
        normal=native[i,.45,0];base=native[i,.25,0];ext=native[i,.25,1]
        angle=lambda p:math.atan2(p[1],p[0])
        result.append(dict(sim_s=r['sim_s'],goal_distance_m=g,goal_local_x=q[0],actual_vx=r['vx'],actual_wz=r['wz'],
            normal_carrot=list(normal),curvature_no_extension=list(base),curvature_extension=list(ext),
            no_extension_heading_rad=angle(base),extension_heading_rad=angle(ext),
            rotate_goal_geometry=g<.015,
            rotate_path_no_extension_geometry=abs(angle(base))>.35,
            rotate_path_extension_geometry=abs(angle(ext))>.35))
    # At 55.96s and following saved poses the goal lies behind the base. The
    # 0.25m fixed lookahead extension can yield a forward-facing carrot.
    samples=[r for r in result if 55.96<=r['sim_s']<=57.]
    assert len(samples)==5
    for r in samples:
        assert r['goal_local_x']<0 and r['goal_distance_m']>.015 and r['actual_vx']>0
        assert r['rotate_path_no_extension_geometry'] and not r['rotate_path_extension_geometry'],r
        assert r['curvature_extension'][0]>0 and r['curvature_no_extension'][0]<0,r
    (out/'result.json').write_text(json.dumps(dict(status='PASS_RECONSTRUCTED_NATIVE_CARROT_DISCRIMINATION_ONLY',
        comparisons=result,discriminating_samples=len(samples),source_pin=PIN,verified_members=84,
        limitation='Native getLookAheadPoint only. Actual RPP command, costmap, TF, pruning history and closed-loop repair not replayed.',
        product_change=False,physical_acceptance=False),indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--original',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--review',action='store_true')
    a=p.parse_args()
    if a.review:review(a.out)
    else:prepare(a.original,a.out)
