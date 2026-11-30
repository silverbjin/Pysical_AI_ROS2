"""Independent G02: typed MCAP decoded via existing Ch15 reader and compared with live CSV."""
import csv,json,math,sys
from pathlib import Path
from evidence_validator import require,validate_g01
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Ch15/python'))
from bag_to_csv import decode
from ch16_metrics.metric_logger import FIELDS

def validate(run):
    base=validate_g01(run,'normal',expected_children=7)
    cfg=json.loads((ROOT/'Ch15/config/g05_record.json').read_text())
    events,states,m=decode(run/'bag',cfg)
    producer=[json.loads(s) for s in (run/'executor/mission-events.jsonl').read_text().splitlines()]
    with (run/'mission_events.csv').open() as f:
        reader=csv.DictReader(f);require(tuple(reader.fieldnames)==FIELDS,'wrong CSV header')
        rows=list(reader)
    source=json.loads((run/'run_manifest.json').read_text())['observed_source_sha']
    require(all(r['run_id']==run.name and r['source_sha']==source for r in rows),'CSV provenance')
    live=[r for r in rows if r['producer']!='status']
    def csv_event(r):
        return dict(mission_id=r['mission_id'],epoch=int(r['epoch']),producer=r['producer'],
                    event_seq=int(r['event_seq']),steady_ns=int(r['source_steady_ns']),
                    ros_ns=int(r['ros_stamp_ns']),event=r['event'],request_id=r['request_id'],
                    goal_uuid=r['goal_uuid'],detail=json.loads(r['detail']))
    def typed_event(r):
        return {k:r[k] for k in ('mission_id','epoch','producer','event_seq','steady_ns','ros_ns','event','request_id','goal_uuid','detail')}
    require(len(live)>0 and [csv_event(r) for r in live]==[typed_event(r) for r in events]
            ==[typed_event(r) for r in producer],'typed event order/payload mismatch')
    require(all(int(b['receive_monotonic_ns'])>=int(a['receive_monotonic_ns']) for a,b in zip(rows,rows[1:])),
            'observer clock rewind')
    status=[r for r in rows if r['producer']=='status']
    require(status and all(all(r[k]=='' for k in ('event_seq','source_steady_ns','request_id','goal_uuid')) for r in status),'status schema')
    require(any(r['event']=='COMPLETED' for r in status),'status terminal missing')
    receipt=json.loads((run/'logger_result.json').read_text())
    require(receipt['verdict']=='PASS' and receipt['flush'] and receipt['written']==receipt['received']==len(rows),'logger flush/accounting')
    with (run/'resources.csv').open() as f:resources=list(csv.DictReader(f))
    require(len(resources)>=10,'resource coverage')
    require(all(int(r['process_count'])>=1 and int(r['rss_bytes'])>0 for r in resources),'resource values')
    require(all(math.isfinite(float(r['cpu_percent_one_core'])) and float(r['cpu_percent_one_core'])>=0 and
        .8<=float(r['interval_s'])<=1.3 for r in resources[1:]),'resource interval')
    return dict(base, csv_rows=len(rows),status_rows=len(status),typed_events=len(live),event_match=len(live),
                bag_topic_counts=m['topic_counts'],resource_samples=len(resources),
                resource_missing=sum(int(r['missing']) for r in resources),logger=receipt)
