#!/usr/bin/env python3
"""Diagnostic-only wrapper of the installed platform; no new control law.
Read-only sampling at the original actor and integration boundaries.
Solver contact force is the force from the step's solve, not a newly evaluated
post-integration contact. No mj_forward or additional integration is called.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path
import math

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    import numpy as np
    import mujoco
    from ch13_navigation_reuse import cpu_policy, platform_adapter
    p=argparse.ArgumentParser(add_help=False)
    p.add_argument('--repo-root',type=Path,required=True)
    p.add_argument('--report',type=Path,required=True)
    p.add_argument('--scene',required=True)
    p.add_argument('--max-sim-s',type=float,required=True)
    args,_=p.parse_known_args()
    assert args.scene=='free' and 0<args.max_sim_s<=35
    root=args.repo_root.resolve()
    out=args.report.resolve().parent
    lock=json.loads((root/'Ch13/dependencies/section_13_5_reuse.lock.json').read_text())
    upstream=root.parent/'upstream-iit-locomanipulation-d010212'
    for f in lock['files']:
        assert digest(upstream/f['path'])==f['sha256'], f['path']
    sys.path.insert(0,str(upstream/'deploy'))
    import locomotion_policy_wrapper as policy_module
    import play_mujoco
    # Pinned input mapping: five 60-value observations, newest reference 9:12.
    assert lock['selected_profile']['observation_space']==300
    original_session=cpu_policy.cpu_session
    original_compute=policy_module.LocomotionPolicyWrapper.compute_control
    original_step=mujoco.mj_step
    policy_rows=[];step_rows=[];pending=[];active_tick=None
    class Observer:
        def __init__(self,session):self.session=session
        def __getattr__(self,name):return getattr(self.session,name)
        def run(self,*a,**kw):
            result=self.session.run(*a,**kw)
            feed=a[1] if len(a)>1 else kw['input_feed']
            obs=np.asarray(feed['obs'])
            action=np.asarray(result[0])
            assert obs.shape==(1,300) and action.shape==(1,12)
            assert np.isfinite(obs).all() and np.isfinite(action).all()
            pending.append(dict(observation=obs[0].tolist(),raw_action=action[0].tolist(),reference=obs[0,-60:][9:12].tolist()))
            return result
    def session(path):return Observer(original_session(path))
    def compute(self,*a,**kw):
        result=original_compute(self,*a,**kw)
        assert len(pending)==1,'one actor call per policy tick'
        target=np.asarray(result)
        assert target.shape==(12,) and np.isfinite(target).all()
        pending[0]['desired_leg_position']=target.tolist()
        pending[0]['filtered_or_clipped_history_action']=np.asarray(self.past_rl_actions).tolist()
        return result
    def step(model,data,*a,**kw):
        nonlocal active_tick
        before_ns=round(data.time*1e9)
        pre_q=data.qpos.copy();pre_v=data.qvel.copy();ctrl=data.ctrl.copy()
        if pending:
            assert len(pending)==1 and 'desired_leg_position' in pending[0]
            tick=pending.pop();active_tick=len(policy_rows)
            tick.update(tick=active_tick,pre_ns=before_ns,pre_step=len(step_rows))
            policy_rows.append(tick)
        ret=original_step(model,data,*a,**kw)
        # Read solver fields without refreshing the model. Contact-frame forces
        # refer to geom1 -> geom2 convention and are preserved as raw vectors.
        contacts=[]
        for i,c in enumerate(data.contact):
            if c.efc_address<0:continue
            force=np.zeros(6);mujoco.mj_contactForce(model,data,i,force)
            g1,g2=map(int,c.geom)
            contacts.append(dict(geom=[g1,g2],body=[model.body(int(model.geom_bodyid[g])).name for g in (g1,g2)],
                                 geom_name=[model.geom(g).name for g in (g1,g2)],
                                 distance=float(c.dist),position=c.pos.tolist(),frame=c.frame.tolist(),force_contact=force.tolist()))
        row=dict(step=len(step_rows),pre_ns=before_ns,post_ns=round(data.time*1e9),policy_tick=active_tick,
                 pre_qpos=pre_q.tolist(),pre_qvel=pre_v.tolist(),post_qpos=data.qpos.tolist(),post_qvel=data.qvel.tolist(),
                 ctrl=ctrl.tolist(),actuator_force=data.actuator_force.tolist(),constraint_force=data.qfrc_constraint.tolist(),
                 contacts=contacts)
        step_rows.append(row)
        assert len(step_rows)<=17501,'diagnostic row bound'
        return ret
    cpu_policy.cpu_session=session
    policy_module.LocomotionPolicyWrapper.compute_control=compute
    mujoco.mj_step=step
    try:
        platform_adapter.main()
    finally:
        cpu_policy.cpu_session=original_session
        policy_module.LocomotionPolicyWrapper.compute_control=original_compute
        mujoco.mj_step=original_step
        for name,rows in [('policy_ticks.jsonl',policy_rows),('physics_steps.jsonl',step_rows)]:
            with (out/name).open('x') as f:
                for r in rows:f.write(json.dumps(r,allow_nan=False,separators=(',',':'))+'\n')
        (out/'trace_metadata.json').write_text(json.dumps(dict(policy_ticks=len(policy_rows),physics_steps=len(step_rows),unconsumed_policy_ticks=len(pending),
            upstream_policy_sha256=digest(upstream/'deploy/locomotion_policy_wrapper.py'),
            upstream_run_sha256=digest(upstream/'deploy/play_mujoco.py'),
            policy_model_sha256=digest(upstream/'tested_policies/arm_moving_clock/exported/policy.onnx'),
            reference_indices_newest=[9,10,11],solver_force_scope='solver evaluation associated with integration step; not recomputed post-pose',
            diagnostic_only=True),indent=2)+'\n')
if __name__=='__main__':main()
