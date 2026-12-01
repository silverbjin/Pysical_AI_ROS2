"""Static documentation references and shell/Python syntax; no execution of old labs."""
import ast,json,re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
CH=ROOT/'Ch16'
paths=['README.md','CHANGELOG.md','docs/ICD_KO.md','docs/PHYSICAL_ICD_KO.md','docs/TF_TREE_KO.md','docs/KNOWN_ISSUES_KO.md','docs/LAB_16_4_GUIDE_KO.md','docs/ASSET_RELEASE_REGISTER_KO.md']
links=0
for name in paths:
    p=CH/name
    for link in re.findall(r'\]\(([^)]+)\)',p.read_text()):
        if link.startswith(('https://','http://','#')):continue
        target=(p.parent/link.split('#')[0]).resolve()
        assert target.is_relative_to(ROOT) and target.is_file(),(name,link)
        links+=1
    for script in re.findall(r'```bash\n(.*?)```',p.read_text(),re.S):
        subprocess.run(['bash','-n'],input=script,text=True,check=True)
for p in CH.rglob('*.py'):ast.parse(p.read_text(),filename=str(p))
for p in CH.rglob('*.sh'):subprocess.run(['bash','-n',str(p)],check=True)
for p in CH.rglob('*.json'):json.loads(p.read_text())
for name in ('docs/system_architecture.mmd','docs/physical_architecture.mmd'):
    assert (CH/name).read_text().startswith('flowchart ')
print('G06_DOC_AUDIT_PASS docs='+str(len(paths))+' links='+str(links))
