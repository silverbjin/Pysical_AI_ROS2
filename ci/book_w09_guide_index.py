"""Read-only index of the current 110 registered guides. Never executes examples."""
import hashlib,json,re,subprocess,sys
from pathlib import Path
root=Path.cwd()
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
base=root/'docs/reports/book_wsl2_reproducibility/BOOK_WSL2_LAB_MATRIX.json'
matrix=json.loads(base.read_text());rows=matrix['rows']
assert len(rows)==110 and len({r['id'] for r in rows})==110
def tag(line):
    s=line.strip()
    if not s or s.startswith('#'):return []
    rules=[('INSTALL',r'\b(?:apt(?:-get)?\s+(?:install|update)|rosdep\s+(?:install|update|check)|pip(?:3)?\s+install)\b'),
           ('BUILD',r'\bcolcon\b.*\b(?:build|test)\b'),
           ('SOURCE',r'(^|\s)(?:source|\.)\s+\S+setup\.bash'),
           ('ROS_RUN',r'\bros2\s+(?:run|launch)\b'),
           ('ROS_OBSERVE',r'\bros2\s+(?:topic|service|action|control|param|bag|node|pkg|interface)\b'),
           ('CHECKOUT',r'\bgit\s+(?:clone|sparse-checkout|checkout|switch)\b'),
           ('SCRIPT',r'(^|\s)(?:bash|python(?:3)?|sh)\s+\S+'),
           ('STOP',r'(?i)ctrl\+?c|(?:^|\s)kill\s|(?:^|\s)pkill\s')]
    return [k for k,p in rules if re.search(p,s)]
def scan(row):
    p=root/row['guide'];data=p.read_bytes();content=data.decode('utf-8-sig')
    blob=subprocess.check_output(['git','hash-object',str(p)],text=True).strip()
    committed=subprocess.check_output(['git','rev-parse','HEAD:'+row['guide']],text=True).strip()
    assert blob==committed,(row['id'],blob,committed)
    blocks=[];candidates=[];active=None
    for n,line in enumerate(content.splitlines(),1):
        if active is None:
            m=re.match(r'^\s{0,3}(\x60{3,}|~{3,})\s*(.*)$',line)
            if m:active={'start_line':n,'fence':m[1][0],'length':len(m[1]),'language':m[2].strip(),'tags':set()}
        else:
            m=re.match(r'^\s{0,3}(\x60{3,}|~{3,})\s*$',line)
            if m and m[1][0]==active['fence'] and len(m[1])>=active['length']:
                active['end_line']=n;active['tags']=sorted(active['tags']);blocks.append(active);active=None
            else:
                tags=tag(line)
                if tags:
                    active['tags'].update(tags)
                    candidates.append({'line':n,'block_start':active['start_line'],'language':active['language'],'tags':tags,'text':line.strip()})
    return {'id':row['id'],'path':row['guide'],'blob_sha':blob,'sha256':hashlib.sha256(data).hexdigest(),'line_count':len(content.splitlines()),'historical_blob_sha':row.get('guide_blob_sha'),'same_as_historical':blob==row.get('guide_blob_sha'),'blocks':blocks,'unclosed_fence':active is not None,'command_candidates':candidates,'scope':'structural candidates only; comments/history and mandatory semantics need review'}
results=[scan(r) for r in rows]
summary={'source_sha':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'matrix_sha256':hashlib.sha256(base.read_bytes()).hexdigest(),'rows':len(results),'changed':sum(not r['same_as_historical'] for r in results),'backtick_blocks':sum(b['fence']=='\x60' for r in results for b in r['blocks']),'tilde_blocks':sum(b['fence']=='~' for r in results for b in r['blocks']),'candidate_lines':sum(len(r['command_candidates']) for r in results),'unclosed_rows':[r['id'] for r in results if r['unclosed_fence']],'scope':'no commands executed; manuscript alignment, dependency/path semantics and actual runtime not certified'}
(out/'guide-index.json').write_text(json.dumps({'summary':summary,'results':results},ensure_ascii=False,indent=2)+'\n')
(out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False))
