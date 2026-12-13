import json,sys,time,statistics,hashlib
from pathlib import Path
import numpy as np,mujoco
from scipy.spatial.transform import Rotation
from ch13_manipulation_reuse.pick_scene import make_pick_model
base=Path(sys.argv[1]);out=Path(sys.argv[2])
source=base/'upstream-iit-locomanipulation-d010212/robot_model/scene_rough.xml'
m=make_pick_model(source);d=mujoco.MjData(m)
p=base/'r05-repaired-basic.Aa3wOz/985401b7-afa3-4fd1-b345-60afc2fc4b78/last_stop_500hz.jsonl'
rows=[json.loads(l) for l in p.read_text().splitlines()]
states=[np.array(r['qpos']) for r in rows[::max(1,len(rows)//80)]]
children=np.flatnonzero(m.body_parentid[1:])+1;parents=m.body_parentid[children]
def old():
    items=[]
    for body in range(1,m.nbody):
        parent=int(m.body_parentid[body])
        if parent==0:continue
        rp=Rotation.from_quat(np.roll(d.xquat[parent],-1));rc=Rotation.from_quat(np.roll(d.xquat[body],-1))
        items.append((parent,body,rp.inv().apply(d.xpos[body]-d.xpos[parent]),(rp.inv()*rc).as_quat()))
    return items
def batch():
    rp=Rotation.from_quat(d.xquat[parents][:,[1,2,3,0]])
    rc=Rotation.from_quat(d.xquat[children][:,[1,2,3,0]])
    inv=rp.inv();pos=inv.apply(d.xpos[children]-d.xpos[parents]);quat=(inv*rc).as_quat()
    return list(zip(parents,children,pos,quat))
def set_state(q):d.qpos[:]=q;mujoco.mj_kinematics(m,d)
pe=qe=0.;count=0;times={'old':[],'batch':[]};wall={'old':[],'batch':[]}
for q in states:
    set_state(q)
    a,b=old(),batch();assert len(a)==len(b)
    for x,y in zip(a,b):
        assert x[:2]==y[:2]
        pe=max(pe,float(np.max(abs(x[2]-y[2]))));qe=max(qe,float(np.max(abs(x[3]-y[3]))));count+=1
for j in range(4):
    for i,q in enumerate(states):
        set_state(q)
        for key,fn in ([('old',old),('batch',batch)] if (i+j)%2==0 else [('batch',batch),('old',old)]):
            t=time.thread_time_ns();w=time.perf_counter_ns();fn();wall[key].append((time.perf_counter_ns()-w)/1e6);times[key].append((time.thread_time_ns()-t)/1e6)
result=dict(scope='recorded actual qpos; post-integration kinematics outside timed transform calculation; no DDS or message construction',states=len(states),comparisons=count,nbody=m.nbody,nq=m.nq,recorded_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),max_pos_abs=pe,max_quat_component_abs=qe,samples_each=len(times['old']),thread_cpu_median_ms={k:statistics.median(v) for k,v in times.items()},wall_median_ms={k:statistics.median(v) for k,v in wall.items()},wall_max_ms={k:max(v) for k,v in wall.items()})
result['speedup_cpu']=result['thread_cpu_median_ms']['old']/result['thread_cpu_median_ms']['batch'];assert pe<1e-12 and qe<1e-12
(out/'benchmark.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
