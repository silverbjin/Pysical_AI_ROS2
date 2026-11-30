"""Read immutable upstream summaries and exact authorized archive inputs; never extract raw files."""
import csv
import hashlib
import io
import json
import math
from pathlib import Path,PurePosixPath
import stat
import zipfile
from analyze_performance import distribution,require

ROOT=Path(__file__).resolve().parents[2]
MAIN='adce72ae049598324c49b94bbb8327b1895226c8'
G01_SHA='dd84dfd43638141f19567a0c37796a024e18153e4dd1b2fa469f9f2564cb48bb'
JOINT_SHA='44f3c9e89b281a0bfc8f70abc1aa0bc838e800abbbd92e6da0452feedafb87ad'

def digest(b):return hashlib.sha256(b).hexdigest()
def read_zip(path,sha,manifest,count):
    raw=Path(path).read_bytes()
    require(len(raw)<=4*1024*1024 and digest(raw)==sha,'archive SHA/size mismatch')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist();names=[i.filename for i in infos]
        require(len(names)==len(set(names)) and len(names)==count+1,'archive entries')
        require(sum(i.file_size for i in infos)<=32*1024*1024,'archive expansion bound')
        for i in infos:
            p=PurePosixPath(i.filename)
            require(not p.is_absolute() and '..' not in p.parts and '\\' not in i.filename and
                    p.as_posix()==i.filename and not i.is_dir() and
                    stat.S_IFMT(i.external_attr>>16) in (0,stat.S_IFREG),'unsafe member')
        require(z.testzip() is None,'archive CRC')
        entries={i.filename:z.read(i) for i in infos}
    hashes={}
    for line in entries[manifest].decode().splitlines():
        h,n=line.split('  ',1);n=n.removeprefix('./')
        require(n not in hashes and n in entries and n!=manifest,'manifest path')
        require(digest(entries[n])==h,'member SHA mismatch')
        hashes[n]=h
    require(len(hashes)==count and set(hashes)==set(entries)-{manifest},'manifest closure')
    return entries,hashes

def g01(path):
    b,h=read_zip(path,G01_SHA,'SHA256SUMS',35)
    rows=[]
    for n in sorted(b):
        if not n.endswith('/result.json'):continue
        r=json.loads(b[n]);base=n.rsplit('/',1)[0]+'/'
        if r['scenario_id']!='normal':continue
        require(r['verdict']=='PASS' and r['outcome']=='COMPLETED' and r['started']==1 and r['goals']==4
                and r['source_sha']=='5e147d39630f893f7decebdcf71a1a3a6adc4c18','G01 receipt drift')
        for f in ('graph_pre.json','graph_post.json'):
            graph=json.loads(b[base+f]);require(len(graph)==10 and not any(graph),'G01 graph')
        exits=json.loads(b[base+'post_shutdown.json'])
        require(len(exits)==5 and all(x['exit_code']==0 for x in exits),'G01 process')
        require(json.loads(b[base+'cleanup.ok'])['run_id']==r['run_id'],'G01 cleanup')
        rows.append(dict(run_id=r['run_id'],profile='MOCK_NORMAL',started=1,result=r['outcome'],
                         duration_s=r['duration_s'],evidence_valid=1,scenario_id='normal',seed=0,
                         expected_outcome='COMPLETED',verdict='INHERITED_PASS',source_sha=r['source_sha'],
                         reason='G01 actual run 46438090500 artifact 15388251875'))
    require(len(rows)==3 and len({r['run_id'] for r in rows})==3,'G01 normal count')
    return rows,dict(run=46438090500,artifact=15388251875,zip_sha256=G01_SHA,verified_members=len(h))

def upstream(joint_zip):
    p=ROOT/'Ch14/evidence/g02_run_45748461194.json'
    r=json.loads(p.read_text());out=[]
    require(r['run_id']==45748461194 and r['iterations']==100 and r['warmup']==10,'Ch14 receipt contract')
    for model in ('yolov8n','yolov8s'):
        for boundary in ('model_api','end_to_end'):
            name=f'{model}/{boundary}.csv'
            raw=(ROOT/'Ch14/evidence/g02'/name).read_bytes()
            require(digest(raw)==r['files_sha256'][name],'Ch14 CSV drift')
            c=csv.DictReader(io.StringIO(raw.decode()))
            require(tuple(c.fieldnames)==('sample','fixture_id','ort_ms','openvino_ms'),'Ch14 CSV schema')
            rows=list(c)
            require([int(x['sample']) for x in rows]==list(range(1,101)) and
                    len({x['fixture_id'] for x in rows})==20,'Ch14 sample count')
            for backend,col in [('ort','ort_ms'),('ov','openvino_ms')]:
                s=distribution(float(x[col]) for x in rows)
                expected=r['stats'][model][boundary][backend][:5]
                error=max(abs(s[k]-v) for k,v in zip(('mean','p50','p95','p99','max'),expected))
                require(error<=1e-9,'Ch14 summary mismatch')
                out.append(dict(model=model,boundary=boundary,backend=backend,unit='ms',stats=s,
                                raw_sha256=digest(raw),max_abs_error=error,
                                onnx_sha256=r['stats'][model]['onnx']))
    # Offline end_to_end is not ROS input-to-publish. Do not invent it.
    b,h=read_zip(joint_zip,JOINT_SHA,'sha256sums.txt',30)
    jpath=ROOT/'Ch15/evidence/g07/final_receipt.json'
    j=json.loads(jpath.read_text())
    require(b['source-sha.txt'].decode().strip()==j['source'],'joint source drift')
    cases=[]
    for case,key in [('A_underdamped','A'),('B_tuned','B'),('C_overdamped','C'),
                     ('inertia_plus10pct','inertia_plus10pct'),('damping_half','damping_half'),
                     ('delay_20ms','delay_20ms')]:
        n='joint/'+case+'.csv';rows=list(csv.DictReader(io.StringIO(b[n].decode())))
        require(len(rows)==800,'joint count')
        t=[float(x['sim_s']) for x in rows];err=[float(x['q_rad'])-float(x['ref_rad']) for x in rows]
        require(all(math.isfinite(v) for v in t+err) and all(y>x for x,y in zip(t,t[1:])),'joint values')
        rmse=math.sqrt(math.fsum(v*v for v in err)/len(err));old=j['cases'][key]['rmse_rad']
        require(abs(rmse-old)<=1e-9,'joint RMSE drift')
        cases.append(dict(case=case,n=len(rows),rmse_rad=rmse,source_member=n,raw_sha256=h[n],
                          max_abs_error_rad=max(abs(v) for v in err),comparison_error=abs(rmse-old)))
    return dict(source_main=MAIN,ch14=dict(run=r['run_id'],source_sha=r['source_sha'],
                fixture_manifest_sha256=r['fixture_manifest_sha256'],receipt_sha256=digest(p.read_bytes()),
                settings=r['settings'],cpu=r['cpu'],warmup=r['warmup'],samples_total=800,unit='ms',
                series=out,ros_input_to_publish=None,ros_input_to_publish_reason='offline dataset only',
                absolute_semantics=r['absolute_semantics'],scope=r['scope']),
                joint=dict(run=j['run'],artifact=j['artifact'],source_sha=j['source'],
                zip_sha256=JOINT_SHA,verified_members=len(h),receipt_sha256=digest(jpath.read_bytes()),
                engine=j['engine'],samples=4800,cases=cases,scope='inherited actual isolated joint simulation'),
                path_rmse_m=None,path_reason='no aligned planned/actual raw trajectory in these input sources',
                mock_energy_j=None,mock_energy_reason='no actual joint effort/velocity in Mock')
