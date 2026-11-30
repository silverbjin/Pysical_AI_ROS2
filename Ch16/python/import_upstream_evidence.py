"""Inherited FMEA receipt import. Historical artifact RED is never relabeled green."""
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def main():
    p=ROOT/'Ch15/evidence/g08/final_receipt.json';raw=p.read_bytes();r=json.loads(raw)
    assert r['status']=='PASS_SCOPED_G08_T18_T19_MOCK'
    expected={'F03_transient':'COMPLETED','F03_persistent':'ABORTED','F04':'ABORTED','F06':'ABORTED','F01':'ABORTED'}
    assert {x['mode']:x['terminal'] for x in r['cases']}==expected
    cases=[]
    for x in r['cases']:
        mode=x['mode'];src=r['search'] if mode.startswith(('F03','F04')) else r['pick_stop']
        if mode=='F06':assert x['pick_attempts']==[1,2,3] and x['retry_outcomes']==['RETRY','RETRY','ABORT'] and len(set(x['uuid_terminal6']))==3
        if mode=='F01':assert x['terminal_status']==6 and x['scan_receipt_to_guard_s']<=1.15 and x['block_to_zero_publish_s']<=.1
        cases.append(dict(x,verdict='INHERITED_PASS',source_sha=src['source_sha'],ci=src['ci'],run=src['run'],artifact=src['artifact']))
    assert sum(x['events'] for x in cases)==109 and sum(x['goals'] for x in cases)==11
    owner=ROOT/'Ch15/docs/reports/G09_FINAL_CLOSEOUT_KO.md'
    assert 'OWNER_MVP_SCOPED_PASS — 9/9' in owner.read_text()
    out=dict(verdict='PASS',evidence_kind='INHERITED_RECEIPT_ANALYSIS',receipt_sha256=hashlib.sha256(raw).hexdigest(),
             cases=cases,owner_closeout_sha256=hashlib.sha256(owner.read_bytes()).hexdigest(),
             owner_scope='9/9 scoped; historical search artifact RED retained',physical_F01='BLOCKED',limitations=r['limitations'])
    with Path(sys.argv[1]).open('x') as f:json.dump(out,f,indent=2);f.write('\n')
    print('G05_FMEA_IMPORT_PASS cases=5')
if __name__=='__main__':main()
