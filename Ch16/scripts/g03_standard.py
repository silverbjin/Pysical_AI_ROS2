"""Exactly 3 inherited G01 + 7 new normal attempts, every planned slot retained."""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Ch16/python'))
from analyze_performance import FIELDS,load,summarize,require
from g03_import_sources import g01,upstream

def write(path,obj):
    with path.open('x') as f:json.dump(obj,f,indent=2,allow_nan=False);f.write('\n')
def attempt(d,source):
    row=dict(run_id=d.name,profile='MOCK_NORMAL',started='',result='UNKNOWN',
             duration_s='',evidence_valid=0,scenario_id='normal',seed=0,
             expected_outcome='COMPLETED',verdict='INCONCLUSIVE',source_sha=source,
             reason='missing independent result')
    try:r=json.loads((d/'result.json').read_text())
    except (OSError,ValueError):return row
    if r.get('verdict')=='PASS':
        require(r['source_sha']==source and r['run_id']==d.name and r['outcome']=='COMPLETED'
                and r['goals']==4 and r['started']==1 and (d/'cleanup.ok').is_file(),'normal result drift')
        row.update(started=1,result='COMPLETED',duration_s=r['duration_s'],evidence_valid=1,verdict='PASS',reason='')
        return row
    row.update(verdict='FAIL',reason=r.get('reason','independent validation failed')[:200])
    try:
        o=json.loads((d/'observer.json').read_text())
        calls=o['calls'];events=o['rows']['events']
        started=any(c['which']=='start' and c.get('success') is True for c in calls) and any(e['event']=='START' for e in events)
        if started:
            row.update(started=1)
            end=[e for e in events if e['event']=='END']
            if len(end)==1 and end[0]['detail'].get('state') in ('COMPLETED','ABORTED'):
                row['result']=end[0]['detail']['state']
            elif json.loads((d/'process_result.json').read_text()).get('timeout'):row['result']='TIMEOUT'
        elif not calls and not events:row.update(started=0,result='BOOT_FAILED')
    except (OSError,ValueError,KeyError):pass
    return row

def independent(rows,kpi):
    import numpy as np
    a=[r for r in rows if r['profile']=='MOCK_NORMAL' and r['started']==1]
    s=[r for r in a if r['result']=='COMPLETED' and r['evidence_valid']==1 and
       r['verdict'] in ('PASS','INHERITED_PASS')]
    vals=np.array([r['duration_s'] for r in s]);m=kpi['normal']
    require(m['started']==len(a) and m['success']==len(s),'independent counts')
    require(m['cycle']['n']==len(vals),'independent sample count')
    errors={}
    if len(vals):
        expected=dict(mean=float(np.mean(vals)),p50=float(np.quantile(vals,.5)),
                      p95=float(np.quantile(vals,.95)),p99=float(np.quantile(vals,.99)),
                      min=float(np.min(vals)),max=float(np.max(vals)),
                      iqr=float(np.quantile(vals,.75)-np.quantile(vals,.25)))
        if len(vals)>1:expected['std']=float(np.std(vals,ddof=1))
        errors={k:abs(v-m['cycle'][k]) for k,v in expected.items()}
        require(max(errors.values())<=1e-9,'independent KPI tolerance')
    require(m['success_rate_pct']==(100*len(s)/len(a) if a else None),'independent rate')
    return dict(result='PASS',standard_planned=len(rows),started=len(a),success=len(s),abs_errors=errors)

def main():
    out=Path(sys.argv[1]);inputs=Path(sys.argv[2]);source=os.environ['CH16_SOURCE_SHA']
    out.mkdir(exist_ok=True);runs=out/'runs';runs.mkdir()
    inherited,prov=g01(inputs/'g01.zip')
    planned=[dict(run_id=uuid4().hex,profile='MOCK_NORMAL',started=0,result='NOT_RUN',
                   duration_s='',evidence_valid=0,scenario_id='normal',seed=0,
                   expected_outcome='COMPLETED',verdict='NOT_RUN',source_sha=source,reason='planned not yet executed')
             for _ in range(7)]
    rows=inherited+planned
    write(out/'standard_plan.json',dict(profile='MOCK_NORMAL',count=10,
          inherited=prov,planned=rows,conditions='same G01 launch_test mock normal; cold DDS sessions; seed0'))
    failed=False
    try:
        for i,p in enumerate(planned):
            d=runs/p['run_id']
            cmd=[sys.executable,str(ROOT/'Ch16/scripts/experiment_runner.py'),'--case','normal',
                 '--domain',str(120+i),'--run-dir',str(d)]
            try:
                proc=subprocess.run(cmd,check=False,timeout=320)
                rows[3+i]=attempt(d,source)
                if proc.returncode or rows[3+i]['verdict']!='PASS':
                    failed=True;break
            except (OSError,subprocess.TimeoutExpired):
                rows[3+i]=attempt(d,source);failed=True;break
    finally:
        with (out/'attempts.csv').open('x',newline='') as f:
            w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader();w.writerows(rows)
    data=load(out/'attempts.csv');kpi=summarize(data)
    write(out/'independent_audit.json',independent(data,kpi))
    subprocess.run([sys.executable,str(ROOT/'Ch16/python/analyze_performance.py'),
                    str(out/'attempts.csv'),str(out/'analysis')],check=True)
    write(out/'upstream_analysis.json',upstream(inputs/'joint.zip'))
    require(not failed and len(rows)==10 and all(r['started']==1 and r['evidence_valid']==1 for r in rows),
            'standard attempts incomplete; preserve all rows, no silent replacement')
    print('G03_STANDARD_PASS planned=10 inherited=3 new=7 upstream_ai=800 joint=4800',flush=True)

if __name__=='__main__':main()
