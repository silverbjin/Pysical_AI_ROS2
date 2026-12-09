#!/usr/bin/env python3
"""Independent read-only replay of W08 R01 component evidence.
Original workflow failure is immutable. No ROS/model execution.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
from diagnose_w08_isolated_se2 import summarize, self_test

def review(root):
    h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    sums={}
    for line in (root/'SHA256SUMS').read_text().splitlines():
        digest,name=line.split(maxsplit=1);name=name.removeprefix('./')
        assert name not in sums and '..' not in Path(name).parts and not Path(name).is_absolute()
        p=root/name
        assert p.is_file() and not p.is_symlink() and h(p)==digest,name
        sums[name]=digest
    assert len(sums)==52
    assert {p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}==set(sums)|{'SHA256SUMS'}
    assert (root/'source_sha.txt').read_text().strip()=='8a398d616de85ec61c046bc5196b489ec7df5754'
    load=lambda n:json.loads((root/n).read_text())
    lines=lambda n:[json.loads(x) for x in (root/n).read_text().splitlines() if x]
    r=load('platform/result.json');e=load('platform/engine.json');v=load('smoother/result.json')
    assert r['status']=='FAIL_OR_INCOMPLETE' and 'engine guard not armed' in r['error']
    assert (root/'platform-exit.txt').read_text().strip()=='1'
    assert (root/'smoother-exit.txt').read_text().strip()=='0'
    assert v['status']=='SMOOTHER_ZERO_VX_FIXTURE_PASS'
    assert [x['target_wz'] for x in v['phases']]==[0.,-.1,0.,.1,0.]
    assert all(x['max_abs_vx']==0. and abs(x['last_wz']-x['target_wz'])<1e-6 for x in v['phases'])
    assert v['effective_parameters']['max']==[.2,0.,.1] and v['effective_parameters']['min']==[0.,0.,-.1]
    assert e['result']=='COMPLETED' and e['normal_shutdown_requested'] and e['rx_joined'] and e['upstream_threads_joined'] and e['camera_worker_joined'] and not e['final_fault'] and not e['rx_error']
    assert r['shutdown_ack'] and all(x['rc']==0 and not x['residual_group'] for x in r['children']+v['children'])
    cleanup=[load(n) for n in ('before.json','between.json','after.json')]
    assert all(x['result']=='PASS' and x['engine_lock_free'] and not x['owned_stack_matches'] for x in cleanup)
    assert len({x['boot_id'] for x in cleanup})==1
    rows=lines('platform/engine_observations.jsonl');obs=lines('platform/observations.jsonl');status=lines('platform/status.jsonl')
    assert len(rows)==531 and all(not x['fault'] and x['mode'] in ('ARMED','DISARMED') for x in rows)
    assert all(not x['value'].get('fault') for x in status)
    assert all(x['vx']==0 for x in obs if x['topic'] in ('raw','safe'))
    assert len(r['phases'])==2 and [p['target_wz'] for p in r['phases']]==[-.1,.1]
    measurements=[]
    for i,p in enumerate(r['phases']):
        a,b,c=(p[k] for k in ('start_ns','end_ns','settled_ns'))
        boundary=[x for x in rows if round(x['sim_s']*1e9)==a]
        assert len(boundary)==1 and boundary[0]['mode']==('DISARMED' if i==0 else 'ARMED')
        assert boundary[0]['vx']==boundary[0]['wz']==0 and not boundary[0]['fault']
        assert b-a==3_000_000_000 and 0<c-b<=5_000_000_000 and not p['displacement_bound_triggered']
        result=summarize(rows,a,b);assert result['samples']==150
        assert abs(result['max_abs_policy_vx'])<1e-12
        assert result['net_xy_m']>.015 # diagnostic comparison, not a new acceptance criterion
        assert result['yaw_change_rad']*p['target_wz']>0
        assert abs((result['min_policy_wz'] if i==0 else result['max_policy_wz'])-p['target_wz'])<1e-9
        stop=[x for x in rows if b<round(x['sim_s']*1e9)<=c]
        active=[x for x in rows if a<round(x['sim_s']*1e9)<=b]
        assert stop and all(x['mode']=='ARMED' and not x['fault'] and x['vx']==0 for x in stop)
        assert stop[-1]['vx']==stop[-1]['wz']==0
        measurements.append(dict(**result,target_wz=p['target_wz'],preceding_boundary_mode=boundary[0]['mode'],settle_sim_s=(c-b)/1e9,settled_net_xy_m=math.dist(active[0]['qpos'][:2],stop[-1]['qpos'][:2])))
    return dict(status='PASS_OFFLINE_REANALYSIS_ONLY',original_run=48257744252,original_conclusion='failure',original_artifact=16262695480,original_inner_manifest=len(sums),original_platform_status=r['status'],engine_result=e['result'],physics_steps=e['physics_steps'],smoother_samples=sum(x['samples'] for x in v['phases']),engine_samples=len(rows),status_samples=len(status),observations=len(obs),measurements=measurements,all_children_exit_zero=True,owned_residual_zero=True,mission_reexecuted=False,physical_acceptance=False,scope='free scene downstream component only; policy vs dynamics not individually identified; Level2 exact contact failure remains')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    self_test();r=review(a.root.resolve());a.out.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
