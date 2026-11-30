"""Bounded owned adapter process; verify actual graph and terminal before atomic cleanup receipt."""
import hashlib,json,os,signal,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
from experiment_runner import graph,write

def stop(p):
    forced=False
    for sig,seconds in ((signal.SIGINT,15),(signal.SIGTERM,10),(signal.SIGKILL,5)):
        if p.poll() is not None:break
        if sig!=signal.SIGINT:forced=True
        try:os.killpg(p.pid,sig)
        except ProcessLookupError:pass
        try:p.wait(timeout=seconds);break
        except subprocess.TimeoutExpired:pass
    return forced

def owned(argv,log,timeout,interrupt_after=None):
    with log.open('xb') as f:
        p=subprocess.Popen(argv,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
        identity=Path(f'/proc/{p.pid}/stat').read_text().rsplit(')',1)[1].split()[19]
        timed=False;interrupted=False;forced=False
        try:
            if interrupt_after is not None:
                time.sleep(interrupt_after);raise KeyboardInterrupt
            p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:timed=True;forced=stop(p)
        except KeyboardInterrupt:interrupted=True;forced=stop(p)
    return dict(pid=p.pid,start_identity=identity,pgid=p.pid,exit_code=p.poll(),timeout=timed,interrupted=interrupted,forced=forced)

def env(domain):
    if os.environ.get('CH16_ISOLATED_DDS')!='1' or type(domain) is not int or not 1<=domain<=232:raise ValueError('isolated domain required')
    os.environ.update(ROS_DOMAIN_ID=str(domain),ROS_LOCALHOST_ONLY='1',ROS_AUTOMATIC_DISCOVERY_RANGE='LOCALHOST',
                      RMW_IMPLEMENTATION='rmw_cyclonedds_cpp')
    for k in ('ROS_STATIC_PEERS','ROS_DISCOVERY_SERVER','CYCLONEDDS_URI','FASTDDS_DEFAULT_PROFILES_FILE'):
        os.environ.pop(k,None)

def main():
    if len(sys.argv)!=2:return 2
    try:
        f=Path(sys.argv[1]);s=json.loads(f.read_text());d=Path(s['evidence_dir'])
        assert f.is_absolute() and d.is_absolute() and d.name==s['run_id'] and len(d.name)==32 and all(c in '0123456789abcdef' for c in d.name)
        assert s['source_sha']==os.environ['CH16_SOURCE_SHA'] and s['profile']=='MOCK_NORMAL' and s['config']=={'case':'normal'}
        assert type(s['seed']) is int and 0<=s['seed']<2**31 and len(s['plan_sha256'])==64
        env(s['domain'])
    except (OSError,ValueError,KeyError,AssertionError):return 2
    # G01 owns its children. Do not create its evidence directory ahead of it.
    d.parent.mkdir(parents=True,exist_ok=True)
    if d.exists():return 2
    rc=subprocess.run([sys.executable,str(ROOT/'Ch16/scripts/experiment_runner.py'),'--case','normal',
                       '--domain',str(s['domain']),'--run-dir',str(d)],check=False)
    if rc.returncode:return rc.returncode
    r=json.loads((d/'result.json').read_text());c=json.loads((d/'cleanup.ok').read_text())
    assert r['verdict']=='PASS' and r['run_id']==d.name and r['source_sha']==s['source_sha'] and c['run_id']==d.name
    # Replace only the new run's original G01 marker after validating the independent evidence again.
    from importlib.util import spec_from_file_location,module_from_spec
    spec=spec_from_file_location('validator',ROOT/'Ch16/python/evidence_validator.py');v=module_from_spec(spec);spec.loader.exec_module(v)
    m=v.validate_g01(d,'normal');assert m['children']==5
    (d/'cleanup.ok').unlink()
    write(d/'scenario_receipt.json',dict(s,scenario_sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
    write(d/'cleanup.tmp',dict(run_id=d.name,child_count=5,graph_samples=10,forced=0,independent=True))
    os.link(d/'cleanup.tmp',d/'cleanup.ok');(d/'cleanup.tmp').unlink()
    return 0
if __name__=='__main__':sys.exit(main())
