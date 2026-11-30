"""Targeted actual adapter SIGINT: CANCELED is not a green mission."""
import json,os,signal,subprocess,sys,time
from pathlib import Path
from uuid import uuid4
ROOT=Path(__file__).resolve().parents[2]
def main():
    d=Path(sys.argv[1]);d.mkdir()
    rid=uuid4().hex;run=d/rid;f=d/'scenario.json'
    s=dict(run_id=rid,profile='MOCK_NORMAL',scenario_id='normal',seed=42,config={'case':'normal'},
           plan_sha256='a'*64,source_sha=os.environ['CH16_SOURCE_SHA'],domain=159,evidence_dir=str(run))
    f.write_text(json.dumps(s))
    e=dict(os.environ,CH16_RUN_ID=rid,CH16_EVIDENCE_DIR=str(run),CH16_SINGLE_RUNNER=str(ROOT/'Ch16/scripts/run_experiment.sh'))
    with (d/'adapter.log').open('xb') as log:
        p=subprocess.Popen(['bash',e['CH16_SINGLE_RUNNER'],str(f)],env=e,start_new_session=True,stdout=log,stderr=subprocess.STDOUT)
        try:
            deadline=time.monotonic()+60
            while time.monotonic()<deadline:
                assert p.poll() is None,'early adapter exit'
                launch=run/'launch.log'
                if launch.is_file() and 'process started with pid' in launch.read_text(errors='replace'):break
                time.sleep(.02)
            else:raise RuntimeError('no actual launch marker')
            p.send_signal(signal.SIGINT)
            assert p.wait(timeout=55)==130,'expected CANCELED exit130'
        finally:
            if p.poll() is None:
                p.send_signal(signal.SIGINT)
                try:p.wait(timeout=40)
                except subprocess.TimeoutExpired:p.kill();p.wait()
    r=json.loads((run/'result.json').read_text());q=json.loads((run/'process_result.json').read_text())
    assert r['verdict']=='CANCELED' and r['clean_graph'] and q['interrupted'] and not q['forced']
    assert not (run/'cleanup.ok').exists()
    assert not any(json.loads((run/'graph_post.json').read_text()))
    print('G05_ACTUAL_ADAPTER_INTERRUPT_PASS exit=130 graph=0 cleanup_marker=absent')
if __name__=='__main__':main()
