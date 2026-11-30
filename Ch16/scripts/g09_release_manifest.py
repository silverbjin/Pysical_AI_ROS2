"""Detached exact source/document candidate manifest; no publication or raw-data claim."""
import hashlib,json,re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
PIN='20683938537bcc6c2a5bfb2a5bcdae5c1e4d8b8d'
BOOT='407a4ec37729cf73616a7f12e11647370402e9a0d71184b1988dfcf0eb2619fd'
def git(*a):return subprocess.check_output(['git','-C',str(ROOT),*a])
def main():
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
    head=git('rev-parse','HEAD').decode().strip()
    diff=git('diff','--name-only',PIN,head).decode().splitlines()
    allowed=lambda p:p=='.github/workflows/ch16-validation.yml' or p in ('Ch16/README.md','Ch16/CHANGELOG.md','Ch16/TODO_List.md','Ch16/scripts/g09_release_manifest.py') or p.startswith(('Ch16/docs/','Ch16/evidence/'))
    assert all(allowed(p) for p in diff),diff
    lock=json.loads((ROOT/'Ch16/dependencies/upstream.lock.json').read_text())
    assert all(git('rev-parse',head+':'+k).decode().strip()==v for k,v in lock['protected_trees'].items())
    trace=json.loads((ROOT/'Ch16/evidence/release_traceability.json').read_text())
    assert trace['functional_pin']==PIN and trace['bootstrap_sha256']==BOOT
    for x in trace['codes']:
        for k in ('path','test','receipt'):assert (ROOT/'Ch16'/x[k]).is_file(),x
    assert len(trace['codes'])==13 and len(trace['guides'])==8 and len(trace['questions'])==12
    assert hashlib.sha256(git('show',PIN+':Ch16/scripts/bootstrap_ch16.sh')).hexdigest()==BOOT
    rows={}
    for item in git('ls-tree','-r','-z',head,'Ch16').split(b'\0'):
        if not item:continue
        meta,path=item.split(b'\t',1);mode,typ,blob=meta.decode().split();p=path.decode()
        assert mode in ('100644','100755') and typ=='blob' and '\n' not in p and p.startswith('Ch16/')
        assert p not in ('Ch16/evidence/release_manifest.json','Ch16/evidence/SHA256SUMS')
        assert re.search(r'\.(py|sh|md|json|csv|xml|sdf|lock|mmd|cfg|ini|txt)$',p) or '/resource/' in p,p
        b=git('cat-file','blob',blob)
        assert not b.startswith(b'version https://git-lfs.github.com/spec/v1'),p
        rows[p]=dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=blob,rights='LOCAL_VALIDATION_CANDIDATE_PUBLICATION_HOLD')
    assert rows and len(rows)==len(set(rows))
    sums=''.join(x['sha256']+'  '+p+'\n' for p,x in sorted(rows.items()))
    m=dict(status='VALIDATION_CANDIDATE_ONLY_RELEASE_HOLD',functional_pin=PIN,documentation_pin=head,
           documentation_tree=git('rev-parse',head+':Ch16').decode().strip(),bootstrap_sha256=BOOT,
           protected_trees=15,runtime_diff=0,file_count=len(rows),files=rows,sha256sums_sha256=hashlib.sha256(sums.encode()).hexdigest(),
           scope='Exact tracked Ch16 files at documentation_pin, excluding detached manifest itself. Upstream Ch15 source referenced by lock; no native/AI/raw/private data distribution. No tag or publication approval.')
    (out/'release_manifest.json').write_text(json.dumps(m,indent=2)+'\n')
    (out/'SHA256SUMS').write_text(sums)
    print('G09_RELEASE_CANDIDATE_MANIFEST_PASS files='+str(len(rows))+' runtime_diff=0')
if __name__=='__main__':main()
