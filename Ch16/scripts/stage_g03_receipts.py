"""Public CI output: bounded summaries, generated plots, and numeric Mock CSV only."""
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path
src,dest=map(Path,sys.argv[1:])
subprocess.run([sys.executable,str(Path(__file__).with_name('stage_g01_receipts.py')),str(src),str(dest)],check=True)
for name in ('standard_plan.json','attempts.csv','independent_audit.json','upstream_analysis.json',
             'analysis/kpi.json','analysis/kpi_cycle_time.png','replay.json',
             'replay-analysis/replay_summary.json','replay-analysis/plotjuggler_events.csv',
             'replay-analysis/plotjuggler_states.csv','replay-analysis/plotjuggler_state_map.json'):
    p=src/name
    if p.is_file() and not p.is_symlink():
        out=dest/name;out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,out)
files=sorted(p for p in dest.rglob('*') if p.is_file() and p.name!='SHA256SUMS')
(dest/'SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(dest))+'\n' for p in files))
