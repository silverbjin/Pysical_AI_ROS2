"""Dispatch existing verified adapters; no copied mission or safety logic."""
import csv,json,os,subprocess,sys
from pathlib import Path
from uuid import uuid4
from validate_g02 import validate
from analyze_performance import FIELDS,load,summarize,plot
ROOT=Path('/repo/Ch16');E=Path('/evidence')
def cmd(*args):
    subprocess.run([str(x) for x in args],check=True)
def py(path,*args):cmd(sys.executable,ROOT/path,*args)
def read(p):return json.loads(p.read_text())
def write(p,x):
    with p.open('x') as f:json.dump(x,f,indent=2,allow_nan=False);f.write('\n')
def metrics(run,dst):
    m=read(run/'run_manifest.json')
    assert m['actual_source_sha']==os.environ['CH16_SOURCE_SHA'] and m['evidence_kind']=='ACTUAL_DDS'
    assert (run/'cleanup.ok').is_file()
    checked=validate(run);assert checked['outcome']=='COMPLETED'
    dst.mkdir()
    row=dict(run_id=run.name,profile='MOCK_NORMAL',started=1,result='COMPLETED',duration_s=checked['duration_s'],
             evidence_valid=1,scenario_id='normal',seed=m['seed'],expected_outcome='COMPLETED',verdict='PASS',
             source_sha=m['actual_source_sha'],reason='')
    with (dst/'attempts.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader();w.writerow(row)
    rows=load(dst/'attempts.csv')
    write(dst/'kpi.json',summarize(rows));plot(rows,dst/'kpi_cycle_time.png')
    write(dst/'typed_parity.json',checked)
    assert checked['typed_events']==checked['event_match'] and checked['children']==7
    return dict(run_id=run.name,typed_events=checked['typed_events'],scope='actual instrumented Mock; 1 attempt; not standard 10')
def mock():
    run=E/'runs'/uuid4().hex
    py('scripts/g02_runner.py','--case','normal','--domain','115','--run-dir',run)
    return metrics(run,E/'analysis')
def physical():
    result={}
    for kind,scales,domains in [('light',[1,.5,.1],[130,131,132]),('imu',[1,10,100],[133,134,135])]:
        d=E/kind;(d/'runs').mkdir(parents=True)
        for scale,domain in zip(scales,domains):
            py('scripts/g04_runner.py',kind,scale,domain,d/'runs'/f'{kind}_{scale}')
        py('python/g04_audit.py',kind,d)
        result[kind]=read(d/'profile_summary.json')['total_samples']
    return result
def faults(s):
    if s in ('relay','matrix'):
        for delay,drop,domain in [(100,0,140),(200,.05,141),(500,.1,142)]:
            c=dict(delay_ms=delay,drop_probability=drop,queue_limit=20,seed=42,preserve_source_stamp=True)
            py('tests/g05_relay_probe.py',E/'runs'/f's04_{delay}',domain,json.dumps(c))
    if s in ('F01','matrix'):py('scripts/g05_f01.py',E/'runs'/'F01')
    return dict(scenario=s,scope='actual isolated relay and/or representative Mock F01')
def main():
    mode,scenario,count,seed=sys.argv[1:];r={}
    if mode in ('mock','all'):r['mock']=mock()
    if mode in ('physical','all'):r['physical']=physical()
    if mode in ('faults','all'):r['faults']=faults(scenario)
    if mode=='stress':
        py('python/auto_stress_test.py','--count',count,'--seed',seed,'--out',E/'stress',*(['--extended'] if int(count)>=50 else []))
        r['stress']=int(count)
    if mode in ('metrics','report'):
        inp=Path('/input')
        candidates=[inp] if (inp/'run_manifest.json').is_file() else [p for p in inp.iterdir() if p.is_dir() and (p/'run_manifest.json').is_file()]
        assert len(candidates)==1,'exactly one instrumented run required'
        r['metrics']=metrics(candidates[0],E/'analysis')
    gui='NOT_RUN'
    if mode=='demo':
        camera=E/'runs'/uuid4().hex
        py('tests/g07_overlay_probe.py','camera',camera,162)
        if os.environ.get('CH16_G07_GUI')=='1':
            v=read(camera/'gui_receipt.json');assert v['displayed_pairs']>=10 and v['visual_confirmation']=='REQUIRED'
            gui='DISPLAYED_USER_CONFIRMATION_REQUIRED'
        r['demo']=dict(scope='actual isolated camera; no physical mission',run_id=camera.name,gui=gui)
    write(E/'runtime_result.json',dict(verdict='PASS',source_sha=os.environ['CH16_SOURCE_SHA'],check=mode,results=r,
                                      owner_gui=gui,full_mission_success=False))
if __name__=='__main__':main()
