"""New representative adapter: use original Ch15 F01 active-scan loss and native independent assessor."""
import json,os,sys
from pathlib import Path
from g05_single_runner import env,owned
from experiment_runner import graph,write
ROOT=Path(__file__).resolve().parents[2]
def main():
    d=Path(sys.argv[1]);d.mkdir(parents=True,exist_ok=False);env(146)
    before=graph();write(d/'graph_pre.json',before);assert not any(before)
    case=d/'F01'
    r=owned([sys.executable,str(ROOT/'Ch15/tests/g08_record_probe.py'),'F01',str(case)],d/'probe.log',100)
    write(d/'process_result.json',r)
    post=graph();write(d/'graph_post.json',post)
    assert r['exit_code']==0 and not r['forced'] and not r['timeout'] and not r['interrupted'] and not any(post)
    a=owned([sys.executable,str(ROOT/'Ch15/python/g08_analyze.py'),str(case),'F01'],d/'analysis.log',30)
    write(d/'assessor_process.json',a);assert a['exit_code']==0 and not a['forced']
    m=json.loads((case/'analysis/metrics.json').read_text());r=json.loads((case/'record_result.json').read_text());f=json.loads((case/'fault_receipt.json').read_text())
    assert m['result']=='PASS' and m['terminal']=='ABORTED' and m['pick_goals']==0 and m['terminal_uuid'] and f['injection_observed']
    assert 0<m['scan_receipt_to_guard_s']<=1.15 and 0<=m['block_to_zero_publish_s']<=.1
    assert len(r['processes'])==7 and all(p['exit']==0 and not p['forced'] for p in r['processes'])
    write(d/'result.json',dict(verdict='PASS',source_sha=os.environ['CH16_SOURCE_SHA'],metrics=m,scope='new F01 representative using original active scan source loss; separate from Ch16 relay-only tests',children=7,graph_cleanup=True))
    write(d/'cleanup.tmp',dict(run_id=d.name,child_count=7,forced=0,graph_samples=10));os.link(d/'cleanup.tmp',d/'cleanup.ok');(d/'cleanup.tmp').unlink()
    print('G05_F01_REPRESENTATIVE_PASS',json.dumps(m),flush=True)
if __name__=='__main__':main()
