"""Only explicit safe summaries, never owner archive or raw logs/bag/images."""
import json,hashlib,shutil,sys
from pathlib import Path
root,dst=map(Path,sys.argv[1:]);dst.mkdir(exist_ok=False)
allow={'preflight.json','build.json','runtime_result.json','owner_result.json','dependencies.tsv','gazebo-version.txt','kpi.json','typed_parity.json','attempts.csv','result.json','cleanup.ok','run_manifest.json','process_result.json','gui_receipt.json','input_hashes.json','inherited_fmea.json','inherited_g05.json'}
for p in sorted(root.rglob('*')):
    if p.is_file() and not p.is_symlink() and (p.name in allow or p.name.endswith('.archive_receipt.json')):
        q=dst/p.relative_to(root);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
(dst/'SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(dst))+'\n' for p in sorted(dst.rglob('*')) if p.is_file()))
