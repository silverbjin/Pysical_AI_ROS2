"""Read actual typed MCAP and export a numeric, clock-separated PlotJuggler CSV."""
import csv
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Ch15/python'))
from bag_to_csv import decode

def main():
    run=Path(sys.argv[1]);receipt=Path(sys.argv[2]);out=Path(sys.argv[3])
    cfg=json.loads((ROOT/'Ch15/config/g05_record.json').read_text())
    events,states,m=decode(run/'bag',cfg)
    replay=json.loads(receipt.read_text())
    assert replay['result']=='PASS' and replay['event_payload_exact'] and replay['state_payload_exact']
    assert replay['clock_one'] and replay['clock_monotonic'] and replay['clock_messages']>0
    assert replay['control_publishers']==0 and replay['player_exit']==0 and not replay['forced'] and replay['graph_cleanup']
    assert replay['domain']!=replay['source_domain'] and replay['playback_topics']==cfg['replay']
    assert len(events)==replay['event_count']==replay['expected_event_count']
    assert len(states)==replay['expected_state_count']
    out.mkdir(exist_ok=False)
    origin=events[0];term=0
    with (out/'plotjuggler_events.csv').open('x',newline='') as f:
        w=csv.writer(f);w.writerow(['time_s','event_seq','goal_terminal_count','ros_elapsed_s','record_elapsed_s'])
        for e in events:
            term+=e['event']=='GOAL_TERMINAL'
            w.writerow([(e['steady_ns']-origin['steady_ns'])/1e9,e['event_seq'],term,
                        (e['ros_ns']-origin['ros_ns'])/1e9,(e['record_ns']-origin['record_ns'])/1e9])
    # Numeric status series; the record clock stays separate from event steady clock.
    enum=['IDLE','NAVIGATING','SEARCHING','APPROACHING','MANIPULATING','RETURNING','PLACING','COMPLETED','ABORTED','ERROR']
    with (out/'plotjuggler_states.csv').open('x',newline='') as f:
        w=csv.writer(f);w.writerow(['time_s','state_code'])
        for s in states:w.writerow([(s['record_ns']-states[0]['record_ns'])/1e9,enum.index(s['state'])])
    (out/'plotjuggler_state_map.json').write_text(json.dumps(dict(enumerate(enum)),indent=2)+'\n')
    (out/'replay_summary.json').write_text(json.dumps(dict(result='PASS',events=len(events),states=len(states),
          topics=cfg['replay'],clock_messages=replay['clock_messages'],control_publishers=0,
          source_domain=replay['source_domain'],replay_domain=replay['domain'],
          graph_cleanup=True,event_payload_exact=True,state_payload_exact=True,
          ui='NOT_RUN_L3',scope='actual isolated observation-only replay; numeric CSV export'),indent=2)+'\n')
    print('G03_REPLAY_EXPORT_PASS',len(events),len(states),flush=True)
if __name__=='__main__':main()
