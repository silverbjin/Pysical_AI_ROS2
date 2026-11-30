"""Stage only generated CI summaries and raw hashes, not raw observer/log data."""
import hashlib
import json
from pathlib import Path
import shutil
import sys

source, dest = map(Path,sys.argv[1:])
dest.mkdir(parents=True,exist_ok=False)
for run in sorted((source/'runs').glob('*')):
    if not run.is_dir():continue
    out=dest/run.name;out.mkdir()
    for name in ('result.json','process_result.json','post_shutdown.json','graph_pre.json','graph_post.json','cleanup.ok','logger_result.json','run_manifest.json'):
        p=run/name
        if p.is_file():shutil.copyfile(p,out/name)
    hashes={str(p.relative_to(run)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(run.rglob('*')) if p.is_file() and not p.is_symlink()}
    (out/'raw_hashes.json').write_text(json.dumps(hashes,indent=2)+'\n')
files=sorted(p for p in dest.rglob('*') if p.is_file())
(dest/'SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(dest))+'\n' for p in files))
