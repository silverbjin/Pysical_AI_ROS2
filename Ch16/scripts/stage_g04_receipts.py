"""Publish only summaries and integrity receipts, never raw rendered images."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
source,dest=map(Path,sys.argv[1:]);dest.mkdir(exist_ok=False)
for name in ('profile_summary.json','engine-versions.txt'):
    p=source/name
    if p.is_file():shutil.copyfile(p,dest/name)
for d in sorted((source/'runs').glob('*')):
    if not d.is_dir():continue
    out=dest/d.name;out.mkdir()
    for name in ('result.json','run_manifest.json','derived_receipt.json','process_result.json',
                 'graph_pre.json','graph_post.json','gz_topics.json','native_poses.json','sdf-check.log'):
        p=d/name
        if p.is_file():shutil.copyfile(p,out/name)
    hashes={str(p.relative_to(d)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(d.rglob('*')) if p.is_file() and not p.is_symlink()}
    (out/'raw_hashes.json').write_text(json.dumps(hashes,indent=2)+'\n')
files=sorted(p for p in dest.rglob('*') if p.is_file())
(dest/'SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(dest))+'\n' for p in files))
