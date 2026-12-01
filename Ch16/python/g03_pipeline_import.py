"""Read-only Ch14 G05 actual callback-to-publish analysis, separate from offline T06."""
import csv
import io
import json
from pathlib import Path
import sys
from analyze_performance import distribution,require
from g03_import_sources import read_zip,digest,ROOT

def analyze(archive):
    p=ROOT/'Ch14/evidence/g05_run_45758721447.json'
    r=json.loads(p.read_text())
    require(r['run_id']==45758721447 and r['artifact_id']==15089655249,'pipeline source drift')
    b,h=read_zip(archive,r['artifact_sha256'],'sha256sums.txt',39)
    require(b['source-sha.txt'].decode().strip()==r['source_sha'],'pipeline source SHA')
    results=[]
    for rec in r['profiles']:
        profile=rec['profile'];name=f'{profile}/metrics.csv'
        require(h[name]==r['file_sha256'][name],'pipeline metrics SHA')
        rows=list(csv.DictReader(io.StringIO(b[name].decode())))
        require(len(rows)==rec['source_outputs'] and len(rows)>0,'pipeline sample count')
        model=r['model_pt_sha256'] if profile=='A' else r['model_onnx_sha256']
        require(all(x['model_sha256']==model and x['image_sha256']==r['image_sha256'] for x in rows),'model/input mismatch')
        error=max(abs(float(x['pipeline_ms'])-(int(x['publish_end_ns'])-int(x['receipt_ns']))/1e6) for x in rows)
        require(error<=1e-9,'callback-to-publish boundary')
        inference=distribution(float(x['inference_ms']) for x in rows)
        pipeline=distribution(float(x['pipeline_ms']) for x in rows)
        maxdiff=max(abs(inference['mean']-rec['infer_mean_ms']),abs(inference['p95']-rec['infer_p95_ms']),
                    abs(pipeline['mean']-rec['pipeline_mean_ms']),abs(pipeline['p95']-rec['pipeline_p95_ms']))
        require(maxdiff<=1e-9,'original summary mismatch')
        results.append(dict(profile=profile,backend=rec['backend'],n=len(rows),model_sha256=model,
                            raw_sha256=h[name],inference_ms=inference,callback_to_publish_ms=pipeline,
                            boundary_error_ms=error,summary_error_ms=maxdiff))
    require(sum(x['n'] for x in results)==660 and r['parity']['identical_pixel_sets'],'fixed scene count/parity')
    return dict(verdict='PASS',evidence_kind='INHERITED_ACTUAL_REANALYSIS',run=r['run_id'],artifact=r['artifact_id'],
                source_sha=r['source_sha'],archive_sha256=r['artifact_sha256'],receipt_sha256=digest(p.read_bytes()),
                verified_members=len(h),samples=660,world_sha256=r['world_sha256'],image_sha256=r['image_sha256'],
                scope='actual fixed scene CPU; one rendered pixel hash, not diverse accuracy',
                boundary='same-process monotonic callback receipt to publish completion; not camera-to-observer age',
                profiles=results,limits=r['limits'])

if __name__=='__main__':
    result=analyze(Path(sys.argv[1]))
    with Path(sys.argv[2]).open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print('G03_PIPELINE_REANALYSIS_PASS samples=660 members=39')
