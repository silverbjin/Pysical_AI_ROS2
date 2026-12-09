#!/usr/bin/env python3
"""Read-only paired actor inference on original D02 observations.
Diagnostic off-distribution inputs are never sent to an actuator.
No model, gait, scene, controller or product change; no physical replay.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import numpy as np
import onnxruntime as ort

def main():
    p=argparse.ArgumentParser();p.add_argument('--original',type=Path,required=True);p.add_argument('--actor',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    root=a.original
    entries={}
    for line in (root/'SHA256SUMS').read_text().splitlines():
        h,n=line.split(maxsplit=1);n=n.removeprefix('./')
        assert n not in entries and not Path(n).is_absolute() and '..' not in Path(n).parts
        assert hashlib.sha256((root/n).read_bytes()).hexdigest()==h,n;entries[n]=h
    assert len(entries)==50 and (root/'source_sha.txt').read_text().strip()=='482287abe168327b36446684d2c8253612a3f188'
    assert hashlib.sha256(a.actor.read_bytes()).hexdigest()=='4ad160d24357827db896d1106f643cd89b9657e1ab97c013504e3e3e5af71a48'
    ticks=[json.loads(line) for line in (root/'platform/policy_ticks.jsonl').read_text().splitlines()]
    result=json.loads((root/'platform/result.json').read_text())
    assert len(ticks)==528 and len(result['phases'])==2
    assert ort.__version__=='1.31.1' and np.__version__=='2.5.4'
    opts=ort.SessionOptions();opts.intra_op_num_threads=1;opts.inter_op_num_threads=1;opts.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL
    opts.add_session_config_entry('session.intra_op.allow_spinning','0');opts.add_session_config_entry('session.inter_op.allow_spinning','0')
    session=ort.InferenceSession(str(a.actor),sess_options=opts,providers=['CPUExecutionProvider'])
    def infer(obs):
        y=session.run(None,{'obs':obs.reshape(1,300).astype(np.float32)})[0][0]
        assert y.shape==(12,) and np.isfinite(y).all()
        return y
    def norm(v):return float(np.linalg.norm(v.astype(np.float64)))
    x=np.asarray([t['observation'] for t in ticks],np.float32).reshape(-1,5,60)
    y=np.asarray([t['raw_action'] for t in ticks],np.float32)
    actual=np.asarray([infer(o) for o in x])
    err=float(np.max(np.abs(actual-y)))
    assert np.allclose(actual,y,atol=1e-5,rtol=1e-5),(err,)
    # Fixed input comparison; history modifications intentionally diagnostic-only.
    assert np.max(np.abs(x[:,:,9:11]))==0
    rows=[];summaries=[]
    for phase in result['phases']:
        ids=[i for i,t in enumerate(ticks) if phase['start_ns']<=t['pre_ns']<phase['end_ns']]
        onset=next(i for i in ids if np.all(x[i,-1,50:54]>=0))
        assert np.all(x[onset-1,-1,50:54]==-1)
        assert abs(float(x[onset,-1,11]))>=.00999999
        for i in ids:
            original=x[i];yaw_zero=original.copy();yaw_zero[:,11]=0
            clock_off=original.copy();clock_off[:,50:54]=-1
            both=clock_off.copy();both[:,11]=0
            # Change only the newest frame separately to isolate onset.
            newest=original.copy();newest[-1,50:54]=-1
            rows.append(dict(tick=i,pre_ns=ticks[i]['pre_ns'],target=phase['target_wz'],actual_yaw=float(original[-1,11]),
                actor_actual=actual[i].tolist(),actor_yaw_zero=infer(yaw_zero).tolist(),actor_clock_off=infer(clock_off).tolist(),
                actor_both=infer(both).tolist(),actor_newest_clock_off=infer(newest).tolist()))
        at=next(r for r in rows if r['tick']==onset)
        d=lambda k:norm(actual[onset]-np.asarray(at[k],np.float32))
        transition=norm(actual[onset]-actual[onset-1])
        newest= np.asarray(at['actor_newest_clock_off'],np.float32)
        summaries.append(dict(target=phase['target_wz'],onset_tick=onset,onset_sim_s=ticks[onset]['pre_ns']/1e9,
            onset_ref_wz=float(x[onset,-1,11]),previous_ref_wz=float(x[onset-1,-1,11]),
            actual_transition_l2=transition,clock_off_l2=d('actor_clock_off'),newest_clock_off_l2=d('actor_newest_clock_off'),
            yaw_zero_l2=d('actor_yaw_zero'),both_l2=d('actor_both'),counterfactual_to_previous_l2=norm(newest-actual[onset-1]),
            active_ticks=len(ids)))
    a.out.mkdir(parents=True,exist_ok=False)
    (a.out/'counterfactual_rows.jsonl').write_text(''.join(json.dumps(r,allow_nan=False)+'\n' for r in rows))
    report=dict(status='PASS_PAIRED_ACTOR_INPUT_ATTRIBUTION_ONLY',original_run=48273994452,original_files_verified=len(entries),
                replay_samples=len(ticks),actor_max_abs_error=err,paired_samples=len(rows),summaries=summaries,
                scope='held other observation values fixed; altered histories may be off-distribution; inference not closed-loop or physical repair',
                policy_change=False,mission_reexecuted=False,physical_acceptance=False)
    (a.out/'result.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
