#!/usr/bin/env python3
"""Ch16 O06/O07 final approval; no runtime, upload or Git mutation."""
import argparse, hashlib, json, os, sys, tarfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

PIN = '20683938537bcc6c2a5bfb2a5bcdae5c1e4d8b8d'
BOOT = '407a4ec37729cf73616a7f12e11647370402e9a0d71184b1988dfcf0eb2619fd'
REVIEW = 'b3feb10e2144351ab732c99448f3ff1bf575f0eb'
CASES = (
    ('mock','839dcfa085c84c16bb211b0de94fccc2','941c3a3cb27d4027620f07a83f8256424510b5795784f209645639da16248420',41),
    ('physical','d88c81e7256d422abf9e4c6bb9b3a7e6','c47c71f9246e45f8c47c7131909657bff7c1ee6b18edf3bb9dc93fb95626d2e2',121),
    ('faults','925de0083be54eae98e9c779275b91a3','885954ea7d1df377c142631eefbba55eaedc99aefb6c2e6f4b027120980a3953',86),
    ('demo','74507c71aec140a682493d84bafa0312','a5fcabb43458feede7876827f2584359a08b998536435dc9f011075e2ae6dfaf',30),
)

def require(ok, reason):
    if not ok: raise ValueError(reason)

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()

def unique(pairs):
    d = {}
    for k,v in pairs:
        require(k not in d, 'duplicate JSON key'); d[k] = v
    return d

def decode(raw): return json.loads(raw, object_pairs_hook=unique)

def check(root, case):
    mode,rid,digest,count = case
    p = root / (rid + '.tar.gz'); side = Path(str(p)+'.sha256')
    require(all(x.is_file() and not x.is_symlink() for x in (p,side)), 'missing/unsafe file: '+p.name)
    require(sha(p)==digest and side.read_text().strip()==digest+'  '+p.name, 'outer SHA256 mismatch: '+mode)
    actual={}; selected={}; seen=set(); manifest=None; total=0
    with tarfile.open(p,'r:gz') as t:
        for m in t:
            n=m.name; q=PurePosixPath(n); total+=m.size
            require(m.isfile() and n not in seen and not q.is_absolute() and q.as_posix()==n and '..' not in q.parts and not any(ord(c)<32 or c=='\\' for c in n), 'unsafe member: '+n)
            seen.add(n); require(total<=2*1024**3 and len(seen)<=20000, 'archive limit')
            f=t.extractfile(m)
            if n=='SHA256SUMS.json' or n in ('owner_result.json','preflight.json','runtime_result.json') or n.endswith('/gui_receipt.json'):
                require(m.size<=4*1024**2, 'receipt too large'); raw=f.read()
                if n=='SHA256SUMS.json': manifest=decode(raw); continue
                selected[n]=decode(raw); actual[n]=hashlib.sha256(raw).hexdigest()
            else: actual[n]=hashlib.file_digest(f,'sha256').hexdigest()
    require(manifest==actual and len(actual)==count, 'manifest mismatch: '+mode)
    o=selected['owner_result.json']; pre=selected['preflight.json']; run=selected['runtime_result.json']
    require(o['verdict']=='PASS' and o['check']==mode and o['run_id']==rid and o['source_sha']==PIN and o['scope']=='OWNER_WSL2' and o['exit_code']==0 and o['forced'] is False and o['residual_containers']==0, 'owner receipt mismatch: '+mode)
    require(pre['verdict']=='PASS' and pre['source_sha']==PIN and pre['bootstrap_sha256']==BOOT and pre['environment']=='OWNER_WSL2' and pre['protected_trees']==15, 'preflight mismatch: '+mode)
    require(run['verdict']=='PASS' and run['source_sha']==PIN and run['check']==mode and run['full_mission_success'] is False, 'runtime receipt mismatch: '+mode)
    if mode=='demo':
        g=selected['runs/'+run['results']['demo']['run_id']+'/gui_receipt.json']
        require(o['owner_gui']==run['owner_gui']=='DISPLAYED_USER_CONFIRMATION_REQUIRED' and g['displayed_pairs']==91 and len(g['headers'])==91 and g['visual_confirmation']=='REQUIRED', 'GUI receipt mismatch')
    ext=root/(rid+'.archive_receipt.json')
    ext_status='NOT_PRESENT_IN_SUBMISSION_INDEPENDENTLY_VERIFIED'
    if ext.exists() or ext.is_symlink():
        require(ext.is_file() and not ext.is_symlink(), 'unsafe external receipt')
        e=decode(ext.read_bytes()); i=e['integrity']
        require(e['verdict']=='PASS' and e['archive_verified'] is True and e['source_sha']==PIN and e['run_id']==rid and i['sha256']==digest and i['members']==count, 'external archive receipt mismatch')
        ext_status='PASS'
    print(f'CH16_ARCHIVE_PASS {mode} {rid} members={count}',flush=True)
    return dict(mode=mode,run_id=rid,sha256=digest,members=count,external_receipt=ext_status)

def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--runs-dir',type=Path,default=Path.home()/'ch16-owner'/'runs')
    p.add_argument('--verify-only',action='store_true'); a=p.parse_args()
    root=a.runs_dir.resolve(); receipts=[check(root,c) for c in CASES]
    print('CH16_EVIDENCE_VERIFIED archives=4/4 members=278/278',flush=True)
    if a.verify_only:
        print('CH16_VERIFY_ONLY_NO_APPROVAL'); return 0
    require(sys.stdin.isatty(),'interactive owner approval required')
    if input('실제 WSLg 창에서 RAW/OVERLAY, 동일 Header 및 UNKNOWN을 정상 확인했습니까? (YES): ').strip()!='YES':
        print('CH16_OWNER_APPROVAL_WITHHELD'); return 2
    print('인수 범위: Mock, Metric/KPI, 독립 Gazebo 조명/IMU/카메라, 대표 Mock F01. 전체 물리 미션, 실물 로봇, 물리 F01, PlotJuggler GUI, 출판 권리는 제외합니다.')
    if input('위 범위 최종 인수 및 PR #211의 main 병합을 승인합니까? (APPROVE CH16): ').strip()!='APPROVE CH16':
        print('CH16_OWNER_APPROVAL_WITHHELD'); return 2
    result=dict(schema_version=1,status='OWNER_MVP_SCOPED_PASS',functional_pin=PIN,bootstrap_sha256=BOOT,technical_review_commit=REVIEW,approved_at_utc=datetime.now(timezone.utc).isoformat(),gates={f'O{i:02d}':'PASS' for i in range(1,8)},archives=receipts,visual_confirmation='OWNER_CONFIRMED',os_screenshot='NOT_SUBMITTED',merge_approved=True,merge_target='main',pull_request=211,merge_performed=False,publication='HOLD',excluded=['full physical mission','physical F01','hardware','PlotJuggler GUI','publication rights'])
    out=root.parent/'ch16_final_owner_approval.json'
    with out.open('x') as f: json.dump(result,f,ensure_ascii=False,indent=2); f.write('\n')
    print('CH16_FINAL_OWNER_APPROVAL='+str(out)); print('CH16_FINAL_OWNER_APPROVAL_SHA256='+sha(out)); print('CH16_OWNER_MVP_SCOPED_PASS O01-O07=7/7 MERGE_APPROVED_NOT_PERFORMED'); return 0

if __name__=='__main__':
    try: sys.exit(main())
    except (ValueError,OSError,KeyError,TypeError,tarfile.TarError,EOFError,KeyboardInterrupt) as e:
        print('CH16_FINAL_ACCEPTANCE_BLOCKED: '+str(e),file=sys.stderr); sys.exit(2)
