#!/usr/bin/env python3
"""Validate exact observation/action/step join and report descriptive response.
No product acceptance or unique policy/contact causal attribution.
"""
import argparse,json,math,statistics
from pathlib import Path
def check(rows,ticks):
    assert len(rows)>0 and len(ticks)>0
    assert all(r['step']==i and r['post_ns']-r['pre_ns']==2_000_000 for i,r in enumerate(rows))
    assert all(a['post_ns']==b['pre_ns'] for a,b in zip(rows,rows[1:]))
    assert all(t['tick']==i and len(t['observation'])==300 and len(t['raw_action'])==12 and len(t['desired_leg_position'])==12 for i,t in enumerate(ticks))
    assert all(t['reference']==t['observation'][-60:][9:12] for t in ticks)
    assert all(rows[t['pre_step']]['pre_ns']==t['pre_ns'] and rows[t['pre_step']]['policy_tick']==t['tick'] for t in ticks)
    assert all(b['pre_ns']-a['pre_ns']==20_000_000 for a,b in zip(ticks,ticks[1:]))
    assert all(r['policy_tick'] is None or 0<=r['policy_tick']<len(ticks) and ticks[r['policy_tick']]['pre_ns']<=r['pre_ns'] for r in rows)
    assert all(all(math.isfinite(v) for v in r['pre_qpos']+r['pre_qvel']+r['post_qpos']+r['post_qvel']+r['ctrl']+r['actuator_force']+r['constraint_force']) for r in rows)
    assert all(all(math.isfinite(v) for v in t['observation']+t['raw_action']+t['desired_leg_position']) for t in ticks)
    assert all(all(math.isfinite(v) for v in c['force_contact']+c['frame']+c['position']+[c['distance']]) for r in rows for c in r['contacts'])
def review(root):
    load=lambda n:json.loads((root/n).read_text())
    lines=lambda n:[json.loads(s) for s in (root/n).read_text().splitlines()]
    p=root/'platform'
    ticks=lines('platform/policy_ticks.jsonl');rows=lines('platform/physics_steps.jsonl');meta=load('platform/trace_metadata.json')
    engine=load('platform/engine.json');res=load('platform/result.json')
    assert res['status']=='COMPONENT_MEASURED' and res['shutdown_ack']
    assert engine['normal_shutdown_requested'] and engine['result']=='COMPLETED' and not engine['final_fault']
    assert meta['physics_steps']==len(rows)==engine['physics_steps'] and meta['policy_ticks']==len(ticks) and not meta['unconsumed_policy_ticks']
    assert meta['policy_model_sha256']=='4ad160d24357827db896d1106f643cd89b9657e1ab97c013504e3e3e5af71a48'
    assert meta['upstream_policy_sha256']=='a60fba1e6e004d967c68778fdccdc1ede8deca6133dd48c5e2fb1361ec12c349'
    assert meta['upstream_run_sha256']=='9490e19e1bfcf0645ad87dfb4dc0745f0efdebfd5e42f774abcadcbb9de11292'
    check(rows,ticks)
    assert len(res['phases'])==2
    for name in ('before.json','after.json'):
        r=load(name);assert r['result']=='PASS' and r['engine_lock_free'] and not r['owned_stack_matches']
    summaries=[]
    for phase in res['phases']:
        a,b,c=[phase[k] for k in ('start_ns','end_ns','settled_ns')]
        selected=[r for r in rows if a<=r['pre_ns']<b];pt=[t for t in ticks if a<=t['pre_ns']<b]
        assert len(selected)>=1490 and len(pt)>=149
        assert all(abs(t['reference'][0])<1e-7 and abs(t['reference'][1])<1e-7 for t in pt)
        def vec(r):
            # Generalized constraint force is not exclusively foot contact.
            return r['constraint_force'][:2]
        summaries.append(dict(target=phase['target_wz'],ticks=len(pt),steps=len(selected),net_xy_m=math.dist(selected[0]['pre_qpos'][:2],selected[-1]['post_qpos'][:2]),
             max_actor_action=max(abs(x) for t in pt for x in t['raw_action']),
             max_xy_constraint_force=max(math.hypot(*vec(r)) for r in selected),
             active_contacts=sum(len(r['contacts']) for r in selected),
             mean_abs_body_xy_speed=statistics.mean(math.hypot(*r['post_qvel'][:2]) for r in selected)))
    first=res['phases'][0]['start_ns'];zero=[t for t in ticks if t['pre_ns']<first and max(map(abs,t['reference']))<1e-7]
    assert len(zero)>=20,'missing zero reference baseline'
    return dict(status='PASS_TIME_JOIN_DESCRIPTIVE_ONLY',policy_ticks=len(ticks),physics_steps=len(rows),zero_reference_ticks=len(zero),
                compiled_model_sha256=engine['compiled_model_sha256'],phases=summaries,unique_cause='NOT_PROVEN',product_acceptance=False)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    result=review(a.root);a.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
