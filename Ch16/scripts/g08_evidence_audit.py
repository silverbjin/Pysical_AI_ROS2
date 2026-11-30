"""Read-only source/scope/claim audit; no existing mission rerun."""
import hashlib,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];CH=ROOT/'Ch16'
def main():
    claims=json.loads((CH/'portfolio/claims.json').read_text());assert len(claims)==8
    receipts=[]
    for name,c in claims.items():
        p=(ROOT/c['file']).resolve();assert p.is_relative_to(ROOT) and p.is_file() and c['scope']
        raw=p.read_bytes()
        for key,value in c.get('fields',{}).items():
            x=json.loads(raw)
            for k in key.split('.'):x=x[k]
            assert x==value,(name,key,x,value)
        for marker in c.get('contains',[]):assert marker in raw.decode(),(name,marker)
        receipts.append(dict(id=name,path=c['file'],scope=c['scope'],sha256=hashlib.sha256(raw).hexdigest(),checks=len(c.get('fields',{}))+len(c.get('contains',[]))))
    ex=(CH/'docs/EXERCISE_GUIDE_KO.md').read_text()
    assert re.findall(r'^## Q(\d+)\.',ex,re.M)==[str(i) for i in range(1,13)]
    assert ex.count('채점:')==12
    slides=(CH/'portfolio/PRESENTATION_OUTLINE_KO.md').read_text()
    assert re.findall(r'^\| (\d+) \|',slides,re.M)==[str(i) for i in range(1,11)]
    docs=[CH/'TODO_List.md',CH/'docs/EXERCISE_GUIDE_KO.md']+list((CH/'portfolio').glob('*.md'))+[CH/f'docs/LAB_16_{i}_GUIDE_KO.md' for i in range(1,9)]
    links=0
    for p in docs:
        for link in re.findall(r'\]\(([^)]+)\)',p.read_text()):
            if link.startswith(('https://','http://','#')):continue
            q=(p.parent/link.split('#')[0]).resolve()
            assert q.is_relative_to(ROOT) and q.is_file(),(p,link);links+=1
    result=dict(verdict='PASS',questions=12,slides=10,guides=8,templates=5,claim_sources=len(receipts),claim_assertions=sum(x['checks'] for x in receipts),relative_links=links,sources=receipts,scope='read-only evidence audit; no new physical or owner run')
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+'\n');print('G08_EVIDENCE_AUDIT_PASS',json.dumps(result))
if __name__=='__main__':main()
