"""G02 owned instrumentation integration runner."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
TEST=ROOT/'Ch16/tests/g02_record_test.py'
from ch16_metrics.resource_monitor import monitor

def write(path, obj):
    with path.open('x', encoding='utf-8') as f:
        json.dump(obj,f,indent=2,sort_keys=True);f.write('\n')

def graph():
    import rclpy
    from rclpy.node import Node
    rclpy.init()
    n=Node('ch16_graph_audit')
    rows=[]
    try:
        for _ in range(10):
            at=time.monotonic()
            rclpy.spin_once(n,timeout_sec=0.05)
            rows.append([list(x) for x in n.get_node_names_and_namespaces()
                         if x!=(n.get_name(),n.get_namespace())])
            time.sleep(max(0,0.2-(time.monotonic()-at)))
    finally:
        n.destroy_node();rclpy.try_shutdown()
    return rows

def stop(p):
    forced=False
    for sig,wait in ((signal.SIGINT,15),(signal.SIGTERM,10),(signal.SIGKILL,5)):
        if p.poll() is not None:break
        if sig!=signal.SIGINT:forced=True
        try:os.killpg(p.pid,sig)
        except ProcessLookupError:pass
        try:p.wait(timeout=wait);break
        except subprocess.TimeoutExpired:pass
    return forced

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--case',choices=['normal'],required=True)
    ap.add_argument('--domain',type=int,required=True)
    ap.add_argument('--run-dir',type=Path,required=True)
    a=ap.parse_args()
    if os.environ.get('CH16_ISOLATED_DDS')!='1' or not 1<=a.domain<=232 or not a.run_dir.is_absolute():
        return 2
    d=a.run_dir
    d.mkdir(parents=True,exist_ok=False)
    os.environ.update(ROS_DOMAIN_ID=str(a.domain),ROS_LOCALHOST_ONLY='1',
                      ROS_AUTOMATIC_DISCOVERY_RANGE='LOCALHOST',
                      RMW_IMPLEMENTATION='rmw_cyclonedds_cpp',
                      CH16_G01_CASE=a.case,CH16_EVIDENCE_DIR=str(d),
                      ROS_LOG_DIR=str(d/'ros-logs'))
    for k in ('ROS_STATIC_PEERS','ROS_DISCOVERY_SERVER','CYCLONEDDS_URI',
              'RMW_FASTRTPS_PUBLICATION_MODE','FASTDDS_DEFAULT_PROFILES_FILE'):
        os.environ.pop(k,None)
    lock=json.loads((ROOT/'Ch16/dependencies/upstream.lock.json').read_text())
    source=os.environ['CH16_SOURCE_SHA']
    manifest=dict(schema_version=1,run_id=d.name,actual_source_sha=source,
                  requested_source_sha=source,upstream_pins=lock['pins'][1]['sha'],
                  profile='MOCK_NORMAL' if a.case=='normal' else 'MOCK_FAULT',
                  scenario_id=a.case,seed=0,evidence_kind='ACTUAL_DDS',
                  ros_domain_id=a.domain,clock_domain='observer monotonic',
                  scope='G02 mock metrics only', observed_source_sha=os.environ['CH15_SOURCE_SHA'])
    write(d/'run_manifest.json',manifest)
    stage='preflight'
    try:
        before=graph();write(d/'graph_pre.json',before)
        if any(before):raise RuntimeError('nonempty DDS domain')
        stage='launch_testing'
        with (d/'launch.log').open('xb') as log:
            p=subprocess.Popen(['launch_test',str(TEST)],cwd=d,stdout=log,stderr=subprocess.STDOUT,
                               env=os.environ.copy(),start_new_session=True)
            timeout=False;forced=False;interrupted=False
            try:identity=Path(f'/proc/{p.pid}/stat').read_text().rsplit(')',1)[1].split()[19]
            except OSError:identity=None
            try:
                import threading
                monitor_error=[]
                def sample():
                    try:monitor(p,d/'resources.csv')
                    except Exception as exc:monitor_error.append(str(exc))
                worker=threading.Thread(target=sample,daemon=True);worker.start()
                rc=p.wait(timeout=265)
                worker.join(3)
                if worker.is_alive() or monitor_error:raise RuntimeError('resource monitor failure '+str(monitor_error))
            except (subprocess.TimeoutExpired,KeyboardInterrupt) as exc:
                interrupted=isinstance(exc,KeyboardInterrupt);timeout=not interrupted
                forced=stop(p);rc=p.poll()
        write(d/'process_result.json',dict(exit_code=rc,timeout=timeout,forced=forced,
                                           interrupted=interrupted,pid=p.pid,start_identity=identity))
        stage='graph_cleanup'
        write(d/'graph_post.json',graph())
        stage='independent_validation'
        sys.path.insert(0,str(ROOT/'Ch16/python'))
        from validate_g02 import validate
        metrics=validate(d)
        result=dict(verdict='PASS',source_sha=source,run_id=d.name,scenario_id=a.case,**metrics)
        write(d/'result.json',result)
        # Only after independent graph/terminal and process validation.
        write(d/'cleanup.tmp',dict(run_id=d.name,child_count=metrics['children'],graph_samples=10,forced=0))
        os.link(d/'cleanup.tmp',d/'cleanup.ok');(d/'cleanup.tmp').unlink()
        print(json.dumps(result),flush=True)
        return 0
    except Exception as exc:
        if not (d/'result.json').exists():
            write(d/'result.json',dict(verdict='FAIL',source_sha=source,run_id=d.name,
                                       scenario_id=a.case,stage=stage,reason=str(exc)[:300]))
        print((d/'result.json').read_text(),flush=True)
        # CI-only diagnostic tail; no private Owner logs are published.
        if os.environ.get('CI')=='true' and (d/'launch.log').exists():
            print((d/'launch.log').read_text(errors='replace')[-12000:],flush=True)
        return 1

if __name__=='__main__':
    sys.exit(main())
