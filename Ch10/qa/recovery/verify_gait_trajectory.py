#!/usr/bin/env python3
"""Deterministic G03 planner and foot trajectory tests against actual URDF."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import numpy as np
from verify_urdf_kinematics import read_model, fk, within_limits, PKG
sys.path.insert(0,str(PKG))
from my_quadruped_bot.gait_planner import GaitPlanner
from my_quadruped_bot.generalized_gait_planner import GeneralizedGaitPlanner, GAIT_LIBRARY
from my_quadruped_bot.trajectory_generator import TrajectoryGenerator
from my_quadruped_bot.inverse_kinematics import InverseKinematics, hip_origin

def require(condition,label):
    if not condition:
        raise AssertionError(label)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--urdf",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    receipt={"stage":"G03","source_sha":os.environ.get("RUN_SOURCE_SHA"),
             "urdf_sha256":hashlib.sha256(args.urdf.read_bytes()).hexdigest(),
             "chapter_accepted":False,"physical_runtime":"NOT_RUN","gaits":{},"errors":[]}
    try:
        chains=read_model(args.urdf)
        simple=GaitPlanner('trot',.5)
        for t in [0,.125,.25,.375]:
            simple.current_time=t
            g=simple.get_leg_states()
            require(g['FL']==g['RR'] and g['FR']==g['RL'],'simple diagonal')
            require(g['FL'][1]!=g['FR'][1],'simple opposite phase')
        simple.current_time=.1
        simple.update(2.2)
        require(abs(simple.current_time-.3)<1e-12,'simple multi-cycle wrapping')
        for bad in [-1,float('nan'),float('inf')]:
            try:simple.update(bad)
            except ValueError:pass
            else:raise AssertionError('simple invalid dt accepted')
        require(abs(simple.current_time-.3)<1e-12,'invalid dt mutated simple')
        gen=TrajectoryGenerator(.05,-.30)
        solver=InverseKinematics()
        motions=[np.array(x) for x in [(0.,0.,0.),(.15,0.,0.),(0.,.08,0.),(0.,0.,.2),(.1,.03,-.2)]]
        cases=0
        max_error=0.
        for name,config in GAIT_LIBRARY.items():
            planner=GeneralizedGaitPlanner(name)
            period=1./config.frequency
            stance_counts={leg:0 for leg in ('FL','FR','RL','RR')}
            expected_swing_count=1 if name=='crawl' else 2
            gait_cases=0
            gait_error=0.
            for i in range(400):
                planner.current_time=period*(i+.5)/400
                states=planner.get_leg_states()
                require(sum(v[1] for v in states.values())==expected_swing_count,name+' swing count')
                for leg,(phase,swing) in states.items():
                    require(0<=phase<=1,name+' phase range')
                    stance_counts[leg]+=int(not swing)
                if name=='trot':
                    require(states['FL']==states['RR'] and states['FR']==states['RL'],'trot pairs')
                if name=='pace':
                    require(states['FL']==states['RL'] and states['FR']==states['RR'],'pace pairs')
                if name=='bound':
                    require(states['FL']==states['FR'] and states['RL']==states['RR'],'bound pairs')
            require(all(v==round(config.duty_factor*400) for v in stance_counts.values()),name+' duty')
            # Direct endpoints including both gait boundaries; no vertical yaw leakage.
            for leg in stance_counts:
                nominal=gen.nominal_positions[leg].copy()
                for vel in motions:
                    kw=dict(velocity=vel,T_cycle=period,duty_factor=config.duty_factor)
                    a=gen.generate(leg,0.,False,**kw)
                    b=gen.generate(leg,1.,False,**kw)
                    require(np.linalg.norm(b-gen.generate(leg,0.,True,**kw))<=1e-9,'stance->swing')
                    require(np.linalg.norm(a-gen.generate(leg,1.,True,**kw))<=1e-9,'swing->stance')
                    require(abs(gen.generate(leg,.5,True,**kw)[2]-nominal[2]-.05)<=1e-9,'swing height')
                    for phase in np.linspace(0,1,21):
                        for swing in (False,True):
                            target=gen.generate(leg,float(phase),swing,**kw)
                            require(np.all(np.isfinite(target)),'nonfinite target')
                            require(swing or abs(target[2]-nominal[2])<=1e-9,'stance z')
                            local=target-hip_origin(leg)
                            chain=chains[leg.lower()]
                            q=solver.solve(*local,is_right_leg=leg.endswith('R'))
                            require(within_limits(chain,q),name+' unreachable '+leg)
                            e=float(np.linalg.norm(fk(chain,q)-local))
                            require(e<=.001,'URDF target error')
                            gait_error=max(gait_error,e);gait_cases+=1
                    require(np.array_equal(gen.nominal_positions[leg],nominal),'input mutation')
                    require(np.linalg.norm(gen.generate(leg,.7,True,amplitude=0.,**kw)-nominal)<=1e-9,'neutral transition')
            cases+=gait_cases;max_error=max(max_error,gait_error)
            receipt["gaits"][name]={"duty":config.duty_factor,"stance_counts":stance_counts,
                 "workspace_targets":gait_cases,"max_fk_error_m":gait_error}
        a=GeneralizedGaitPlanner('trot');b=GeneralizedGaitPlanner('trot')
        a.current_gait.frequency=3.;a.current_gait.offsets[0]=.2
        require(b.current_gait.frequency==2. and b.current_gait.offsets[0]==0.,'shared config')
        b.set_gait('crawl');b.update(.52)
        require(b.current_gait.name=='crawl' and abs(b.current_time-.02)<1e-12,'queued transition')
        b.update(4.37)
        require(abs(b.current_time-.39)<1e-12,'generalized multi-cycle')
        for bad in [-1,float('nan'),float('inf')]:
            before=b.current_time
            try:b.update(bad)
            except ValueError:pass
            else:raise AssertionError('generalized invalid dt accepted')
            require(b.current_time==before,'invalid dt mutation')
        require(not b.set_gait('invalid'),'invalid gait accepted')
        # Neutral blend makes a schedule reset position-continuous, independent of phase.
        for old in GAIT_LIBRARY:
            for new in GAIT_LIBRARY:
                a=GeneralizedGaitPlanner(old)
                a.update(.13)
                old_states=a.get_leg_states()
                a.activate_at_neutral(new)
                new_states=a.get_leg_states()
                for leg in old_states:
                    x=gen.generate(leg,*old_states[leg],motions[4],amplitude=0.)
                    y=gen.generate(leg,*new_states[leg],motions[4],amplitude=0.)
                    require(np.linalg.norm(x-y)<=.001,'neutral gait switch discontinuity')
        receipt.update(status="G03_NUMERIC_SCOPED_PASS",workspace_targets=cases,max_fk_error_m=max_error,
            transition_scope="neutral-amplitude contract; actual FSM integration and physical transition pending")
    except Exception as e:
        receipt.update(status="FAIL");receipt["errors"].append(repr(e))
    finally:
        (args.out/"g03_receipt.json").write_text(json.dumps(receipt,indent=2,allow_nan=False)+"\n")
    print(json.dumps(receipt,allow_nan=False))
    return 0 if receipt["status"]=="G03_NUMERIC_SCOPED_PASS" else 1
if __name__=="__main__":raise SystemExit(main())
