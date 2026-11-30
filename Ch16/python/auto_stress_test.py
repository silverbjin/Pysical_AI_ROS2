"""Code 16-7: deterministic planned slots, single owned adapter per attempt."""
import argparse,csv,hashlib,json,os,random,subprocess,sys
from pathlib import Path
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[2]
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def plan(seed,count):
    if type(seed) is not int or not 0<=seed<2**31 or count not in (3,10,50,100):raise ValueError('seed/count')
    r=random.Random(seed)
    return [dict(slot=i,profile='MOCK_NORMAL',scenario_id='normal',seed=r.randrange(2**31),
                 config=dict(case='normal')) for i in range(count)]
def main():
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=42);p.add_argument('--count',type=int,choices=[3,10,50,100],default=3)
    p.add_argument('--extended',action='store_true');p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    if a.count>=50 and not a.extended:return 2
    if not a.out.is_absolute() or os.environ.get('CH16_ISOLATED_DDS')!='1':return 2
    a.out.mkdir(parents=True,exist_ok=False)
    rows=plan(a.seed,a.count);h=hashlib.sha256(canonical(rows)).hexdigest()
    for i,r in enumerate(rows):r.update(run_id=uuid4().hex,plan_sha256=h,domain=150+(i%50))
    (a.out/'plan.json').write_text(json.dumps(rows,indent=2)+'\n')
    fields=('run_id','profile','started','result','duration_s','evidence_valid','scenario_id','seed','expected_outcome','verdict','source_sha','reason')
    attempts=[dict(run_id=r['run_id'],profile=r['profile'],started=0,result='NOT_RUN',duration_s='',evidence_valid=0,
                   scenario_id=r['scenario_id'],seed=r['seed'],expected_outcome='COMPLETED',verdict='NOT_RUN',
                   source_sha=os.environ['CH16_SOURCE_SHA'],reason='planned') for r in rows]
    try:
        for i,r in enumerate(rows):
            scenario=dict(r,source_sha=os.environ['CH16_SOURCE_SHA'],evidence_dir=str(a.out/'runs'/r['run_id']))
            f=a.out/f"scenario-{i}.json";f.write_text(json.dumps(scenario,indent=2))
            proc=subprocess.run(['bash',str(ROOT/'Ch16/scripts/run_experiment.sh'),str(f)],check=False)
            d=Path(scenario['evidence_dir'])
            try:
                result=json.loads((d/'result.json').read_text())
                closure=json.loads((d/'cleanup.ok').read_text())
                assert result['verdict']=='PASS' and result['source_sha']==scenario['source_sha'] and result['run_id']==r['run_id']
                assert result['started']==1 and result['outcome']=='COMPLETED' and closure['run_id']==r['run_id'] and closure['forced']==0
                if proc.returncode:raise ValueError('adapter exit')
            except (OSError,ValueError,KeyError,AssertionError):
                attempts[i].update(started='',result='UNKNOWN',verdict='INCONCLUSIVE',reason='missing valid independent receipt')
                return 1
            attempts[i].update(started=1,result='COMPLETED',duration_s=result['duration_s'],evidence_valid=1,verdict='PASS',reason='')
    finally:
        with (a.out/'attempts.csv').open('x',newline='') as f:
            w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(attempts)
    print('G05_STRESS_SMOKE_PASS',len(rows),flush=True);return 0
if __name__=='__main__':sys.exit(main())
