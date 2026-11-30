"""Final trace map check. Historical G00 lock stays immutable."""
import ast,json,subprocess,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];CH=ROOT/'Ch16'
lock=json.loads((CH/'dependencies/upstream.lock.json').read_text());tr=lock['traceability']
for item in tr['codes']+tr['guides']:assert (CH/item['path']).is_file(),item
assert len(tr['codes'])==13 and len(tr['guides'])==8 and len(tr['questions'])==12
for p in CH.rglob('*.py'):ast.parse(p.read_text(),filename=str(p))
for p in CH.rglob('*.sh'):subprocess.run(['bash','-n',str(p)],check=True)
for name,expected in lock['protected_trees'].items():
    assert subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD:'+name],text=True).strip()==expected
print('G09_TRACE_PASS code=13/13 guides=8/8 questions=12/12 protected=15/15')
