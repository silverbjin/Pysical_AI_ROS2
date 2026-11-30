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

def sha256(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def utc():
    from datetime import datetime,timezone
    return datetime.now(timezone.utc).isoformat()

def verify(f,s):
    d=Path(s['evidence_dir'])
    assert f.is_absolute() and d.is_absolute() and d.name==s['run_id'] and len(d.name)==32 and all(c in '0123456789abcdef' for c in d.name)
    assert s['source_sha']==os.environ['CH16_SOURCE_SHA'] and len(s['source_sha'])==40 and all(c in '0123456789abcdef' for c in s['source_sha'])
    assert s['profile']=='MOCK_NORMAL' and s['config']=={'case':'normal'} and s['scenario_id']=='normal'
    assert type(s['seed']) is int and 0<=s['seed']<2**31
    assert len(s['plan_sha256'])==64 and all(c in '0123456789abcdef' for c in s['plan_sha256'])
    lock=json.loads((ROOT/'Ch16/dependencies/upstream.lock.json').read_text())
    source=lock['baseline_commit']
    expected={'CH16_RUN_ID':s['run_id'],'CH16_EVIDENCE_DIR':str(d),
              'CH15_SOURCE_SHA':source,'CH16_SINGLE_RUNNER':str(ROOT/'Ch16/scripts/run_experiment.sh')}
    for key,val in expected.items():
        if key in os.environ:assert os.environ[key]==val, key+' mismatch'
    env(s['domain'])
    os.environ.update(expected,CH16_G01_CASE='normal',ROS_LOG_DIR=str(d/'ros-logs'))
    return d,lock

def execute(f,s,d,lock):
    d.mkdir(parents=True,exist_ok=False)
    (d/'scenario.json').write_bytes(f.read_bytes())
    started=utc();start_ns=time.monotonic_ns();stage='preflight'
    m=dict(schema_version=1,run_id=d.name,actual_source_sha=s['source_sha'],requested_source_sha=s['source_sha'],
           observed_source_sha=lock['baseline_commit'],upstream_pins=lock['pins'][1]['sha'],
           profile=s['profile'],scenario_id=s['scenario_id'],seed=s['seed'],evidence_kind='ACTUAL_DDS',
           ros_domain_id=s['domain'],clock_domain='observer monotonic',
           scenario_sha256=sha256(d/'scenario.json'),plan_sha256=s['plan_sha256'],
           expected_outcome='COMPLETED',config=s['config'],start_utc=started)
    process=None;result=None;rc=1
    try:
        pre=graph();write(d/'graph_pre.json',pre)
        if any(pre):
            rc=2;raise ValueError('nonempty DDS domain')
        stage='launch_testing'
        test=ROOT/'Ch16/ros2_ws/src/ch16_validation/test/test_integration_mission.py'
        process=owned(['launch_test',str(test)],d/'launch.log',265)
        write(d/'process_result.json',process)
        stage='graph_cleanup'
        post=graph();write(d/'graph_post.json',post)
        if any(post) or process['forced']:raise ValueError('owned cleanup failed')
        if process['interrupted']:
            rc=130;raise KeyboardInterrupt
        if process['timeout'] or process['exit_code']!=0:raise ValueError('launch deadline/exit failure')
        stage='independent_validation'
        from importlib.util import spec_from_file_location,module_from_spec
        spec=spec_from_file_location('validator',ROOT/'Ch16/python/evidence_validator.py');v=module_from_spec(spec);spec.loader.exec_module(v)
        metrics=v.validate_g01(d,'normal');assert metrics['children']==5
        result=dict(verdict='PASS',source_sha=s['source_sha'],run_id=d.name,scenario_id='normal',**metrics)
        write(d/'scenario_receipt.json',dict(s,scenario_sha256=m['scenario_sha256']))
        # Only the independent assessor creates the completion marker, exactly once.
        write(d/'cleanup.tmp',dict(run_id=d.name,child_count=5,graph_samples=10,forced=0,independent=True))
        os.link(d/'cleanup.tmp',d/'cleanup.ok');(d/'cleanup.tmp').unlink()
        rc=0
    except KeyboardInterrupt:
        clean=(process is not None and process['interrupted'] and not process['forced'] and
               (d/'graph_post.json').is_file() and not any(json.loads((d/'graph_post.json').read_text())))
        rc=130 if clean else 1
        result=dict(verdict='CANCELED' if clean else 'INCONCLUSIVE',source_sha=s['source_sha'],run_id=d.name,
                    scenario_id='normal',stage=stage,reason='interrupt; no success receipt',clean_graph=bool(clean))
    except Exception as exc:
        result=dict(verdict='BLOCKED' if rc==2 else 'FAIL',source_sha=s['source_sha'],run_id=d.name,
                    scenario_id='normal',stage=stage,reason=str(exc)[:300])
    finally:
        m.update(end_utc=utc(),elapsed_monotonic_ns=time.monotonic_ns()-start_ns)
        write(d/'run_manifest.json',m)
        if result is not None:write(d/'result.json',result)
    if rc and (d/'launch.log').exists() and os.environ.get('CI')=='true':
        print((d/'launch.log').read_text(errors='replace')[-10000:],flush=True)
    return rc

def main():
    if len(sys.argv)!=2:return 2
    try:
        f=Path(sys.argv[1]);s=json.loads(f.read_text());d,lock=verify(f,s)
        if d.exists():return 2
    except (OSError,ValueError,KeyError,AssertionError):return 2
    try:return execute(f,s,d,lock)
    except FileExistsError:return 2
if __name__=='__main__':sys.exit(main())
