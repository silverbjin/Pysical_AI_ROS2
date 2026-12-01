"""Stage only bounded generated summaries, no raw MCAP or host logs."""
import hashlib,json,shutil,sys
from pathlib import Path
src,dst=map(Path,sys.argv[1:]);dst.mkdir(exist_ok=False)
allowed={'result.json','process_result.json','assessor_process.json','graph_pre.json','graph_post.json','cleanup.ok','endpoint_receipt.json','config.json','inherited_fmea.json','attempts.csv','plan.json','scenario_receipt.json','record_result.json','fault_receipt.json','metrics.json','comparison.json','safety_summary.json','run_manifest.json','scenario.json'}
for p in sorted(src.rglob('*')):
    if p.is_file() and not p.is_symlink() and p.name in allowed:
        q=dst/p.relative_to(src);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
hashes={str(p.relative_to(src)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(src.rglob('*')) if p.is_file() and not p.is_symlink()}
(dst/'raw_hashes.json').write_text(json.dumps(hashes,indent=2)+'\n')
(dst/'SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(dst))+'\n' for p in sorted(dst.rglob('*')) if p.is_file()))
