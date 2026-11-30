"""Code 16-4: independent attempt ledger analysis. No ROS or model runtime dependency."""
import argparse
import csv
import json
import math
from pathlib import Path
import statistics as st

FIELDS=('run_id','profile','started','result','duration_s','evidence_valid','scenario_id','seed',
        'expected_outcome','verdict','source_sha','reason')
OUTCOMES={'COMPLETED','ABORTED','TIMEOUT','CANCELED','BOOT_FAILED','NOT_RUN','UNKNOWN','OBSERVED'}
VERDICTS={'PASS','FAIL','BLOCKED','NOT_RUN','CANCELED','INCONCLUSIVE','INHERITED_PASS','DEFERRED_NON_MVP'}

def require(ok, why):
    if not ok:
        raise ValueError(why)

def load(path):
    with Path(path).open(newline='',encoding='utf-8') as f:
        r=csv.DictReader(f)
        require(tuple(r.fieldnames or ())==FIELDS,'attempt header mismatch')
        rows=list(r)
    require(bool(rows),'empty attempt ledger')
    seen=set()
    for row in rows:
        require(None not in row and all(v is not None for v in row.values()),'incomplete CSV row')
        rid=row['run_id']
        require(bool(rid) and rid not in seen,'missing or duplicate run_id')
        seen.add(rid)
        require(row['started'] in ('0','1','') and row['evidence_valid'] in ('0','1'),'invalid flags')
        require(row['result'] in OUTCOMES and row['expected_outcome'] in OUTCOMES
                and row['verdict'] in VERDICTS and bool(row['profile']),'invalid category')
        require(len(row['source_sha'])==40 and all(c in '0123456789abcdef' for c in row['source_sha']),
                'invalid source SHA')
        require(row['seed'].isdigit() and 0<=int(row['seed'])<2**31,'invalid seed')
        row['started']=int(row['started']) if row['started'] else None
        row['evidence_valid']=int(row['evidence_valid'])
        raw=row['duration_s']
        try:row['duration_s']=float(raw) if raw else None
        except ValueError:raise ValueError('invalid duration') from None
        v=row['duration_s']
        require(v is None or (math.isfinite(v) and v>=0),'invalid duration')
        require(row['result'] not in ('COMPLETED','ABORTED','TIMEOUT','CANCELED') or row['started']==1,
                'terminal without start')
        require(row['result'] not in ('BOOT_FAILED','NOT_RUN') or row['started']==0,
                'pre-start result with started flag')
        require(row['started'] is not None or (row['result']=='UNKNOWN' and bool(row['reason'])),
                'unknown start must remain explicit')
    return rows

def quantile(values,p):
    if not values:return None
    x=sorted(values);k=(len(x)-1)*p;i=int(k)
    return x[i]+(x[min(i+1,len(x)-1)]-x[i])*(k-i)

def distribution(values):
    values=list(values)
    require(all(math.isfinite(v) and v>=0 for v in values),'nonfinite distribution')
    return dict(n=len(values),mean=st.fmean(values) if values else None,
                p50=quantile(values,.5),p95=quantile(values,.95),p99=quantile(values,.99),
                min=min(values) if values else None,max=max(values) if values else None,
                iqr=quantile(values,.75)-quantile(values,.25) if values else None,
                std=st.stdev(values) if len(values)>1 else None)

def wilson(success,n):
    if not n:return None
    z=1.959963984540054;p=success/n;den=1+z*z/n
    center=(p+z*z/(2*n))/den
    radius=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [100*max(0,center-radius),100*min(1,center+radius)]

def passed(row):
    return row['evidence_valid']==1 and row['verdict'] in ('PASS','INHERITED_PASS')

def summarize(rows):
    normal=[r for r in rows if r['profile']=='MOCK_NORMAL']
    fault=[r for r in rows if r['profile']=='MOCK_FAULT']
    started=[r for r in normal if r['started']==1]
    successes=[r for r in started if passed(r) and r['result']=='COMPLETED']
    require(all(r['duration_s'] is not None for r in successes),'invalid successful duration')
    fail=[r for r in started if r not in successes]
    fs=[r for r in fault if r['started']==1]
    fp=[r for r in fs if passed(r) and r['result']==r['expected_outcome']]
    def count(a):
        return dict(planned=len(a),started=sum(r['started']==1 for r in a),
                    unknown_start=sum(r['started'] is None for r in a),
                    boot_failed=sum(r['result']=='BOOT_FAILED' for r in a),
                    not_run=sum(r['result']=='NOT_RUN' for r in a),
                    blocked=sum(r['verdict']=='BLOCKED' for r in a),
                    evidence_missing=sum(r['started']==1 and not r['evidence_valid'] for r in a))
    return dict(schema_version=1,unit='s',quantile='linear',std_ddof=1,
                normal=dict(**count(normal),success=len(successes),
                    success_rate_pct=100*len(successes)/len(started) if started else None,
                    wilson95_pct=wilson(len(successes),len(started)),
                    incomplete=any(r['started'] is None or r['result']=='NOT_RUN' or
                                   (r['started']==1 and not r['evidence_valid']) for r in normal),
                    cycle=distribution(r['duration_s'] for r in successes),
                    failed_duration=distribution(r['duration_s'] for r in fail if r['duration_s'] is not None),
                    failed_duration_missing=sum(r['duration_s'] is None for r in fail)),
                fault=dict(**count(fault),expected_pass=len(fp),
                    pass_rate_pct=100*len(fp)/len(fs) if fs else None,
                    wilson95_pct=wilson(len(fp),len(fs))),
                other_profiles=len(rows)-len(normal)-len(fault))

def plot(rows,out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    v=[r['duration_s'] for r in rows if r['profile']=='MOCK_NORMAL' and r['started']==1
       and r['result']=='COMPLETED' and passed(r)]
    fig,ax=plt.subplots(figsize=(8,4))
    if v:
        ax.boxplot(v,vert=False)
        ax.set_xlabel('Duration (s), steady START to END')
    else:ax.text(.5,.5,'N/A: no verified normal success',ha='center',va='center',transform=ax.transAxes)
    ax.set_title(f'Mock cycle time (N={len(v)})')
    fig.tight_layout();fig.savefig(out,dpi=140);plt.close(fig)

def main():
    p=argparse.ArgumentParser();p.add_argument('attempts',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
    rows=load(a.attempts);metrics=summarize(rows)
    a.out.mkdir(parents=True,exist_ok=False)
    (a.out/'kpi.json').write_text(json.dumps(metrics,indent=2,allow_nan=False)+'\n')
    plot(rows,a.out/'kpi_cycle_time.png')
    print(json.dumps(metrics,allow_nan=False))
if __name__=='__main__':main()
