"""No raw images, videos, owner identifiers, or logs in public receipt."""
import hashlib,json,shutil,sys
from pathlib import Path
src,dst=map(Path,sys.argv[1:]);dst.mkdir(exist_ok=False)
allow={'result.json','run_manifest.json','process_result.json','graph_pre.json','graph_post.json','endpoints.json','native.json','pair_summary.json','overlay_trace.json','discovery.json'}
for p in sorted(src.rglob('*')):
    if p.is_file() and not p.is_symlink() and p.name in allow:
        q=dst/p.relative_to(src);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
(dst/'raw_hashes.json').write_text(json.dumps({str(p.relative_to(src)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(src.rglob('*')) if p.is_file() and not p.is_symlink()},indent=2)+'\n')
(dst/'SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(dst))+'\n' for p in sorted(dst.rglob('*')) if p.is_file()))
