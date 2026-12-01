"""G01 independent evidence adjudication (later gates extend this module)."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

def validate_g01(run, case, expected_children=None):
    o = read(run/'observer.json')
    rows, calls, admission = o['rows'], o['calls'], o['admission']
    e, s = rows['events'], rows['statuses']
    process = read(run/'process_result.json')
    exits = read(run/'post_shutdown.json')
    for name in ('graph_pre.json','graph_post.json'):
        g = read(run/name)
        require(len(g)==10 and not any(g), 'graph residual: '+name)
    require(process['exit_code']==0 and not process['timeout'] and not process['forced'] and not process['interrupted'], 'launch process failed')
    require(len(exits)==(expected_children if expected_children is not None else (2 if case=='blocked' else 5)) and all(x['exit_code']==0 for x in exits)
            and len({x['pid'] for x in exits})==len(exits), 'child process exit')
    raw = [json.loads(line) for line in (run/'executor/mission-events.jsonl').read_text().splitlines()]
    typed = [{k:v for k,v in row.items() if k!='record_ns'} for row in e]
    require(raw==typed, 'DDS and producer event payload mismatch')
    if case == 'blocked':
        require(len(rows['ready'])>=10 and all(not x['ready'] for x in rows['ready']) and
                len(s)>=3 and all(x['state']=='IDLE' and x['profile']=='mock' and not x['full_mission_success'] for x in s)
                and not e and not calls and not rows['action_status'], 'READY negative contract')
        return dict(outcome='BOOT_FAILED', started=0, goals=0, events=0, children=len(exits),
                    scope='actual DDS negative fixture; expected READY block')
    require(admission and calls and calls[0]['which']=='start' and calls[0]['success'], 'start admission missing')
    a=admission
    mid, epoch=a['status']['mission_id'],a['status']['epoch']
    require(a['status']['state']=='IDLE' and a['status']['profile']=='mock' and
            len(a['ready'])==3 and all(x['ready'] and x['epoch']==epoch for x in a['ready']) and
            not a['safety']['latched'] and a['safety']['owner']=='MOCK:ch15_command_arbiter' and a['safety']['epoch']==epoch,
            'invalid admission')
    sent=calls[0]['request_ns']
    require(0<=sent-a['ready'][-1]['record_ns']<=300_000_000 and
            0<=sent-a['safety']['record_ns']<=150_000_000 and
            0<=sent-a['status']['record_ns']<=300_000_000, 'stale admission')
    require(e and e[0]['event']=='START' and e[0]['record_ns']>=sent and
            all((x['mission_id'],x['epoch'])==(mid,epoch) for x in e+s), 'premature START or identity mismatch')
    spec=importlib.util.spec_from_file_location('upstream_analyze',ROOT/'Ch15/python/analyze_mission.py')
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    metrics=module.analyze(e,s)
    terminals=[x for x in e if x['event']=='GOAL_TERMINAL']
    expected='COMPLETED' if case=='normal' else 'ABORTED'
    require(metrics['terminal']==expected and metrics['full_mission_success'] is False, 'wrong outcome')
    require(len(terminals)==(4 if case=='normal' else 1), 'wrong terminal count')
    observed={(x['uuid'],x['status']) for x in rows['action_status']}
    require(all((x['goal_uuid'],x['detail']['status']) in observed for x in terminals), 'missing actual server status witness')
    if case=='normal':
        require(len(calls)==1 and all(t['detail']['status']==4 for t in terminals), 'normal Action status')
    else:
        require(len(calls)==2 and calls[1]['which']=='cancel' and calls[1]['success'], 'cancel service')
        t=terminals[0]
        require(t['detail']['status']==5 and any(x['event']=='CANCEL_REQUEST' and x['goal_uuid']==t['goal_uuid'] for x in e)
                and any(x['event']=='CANCEL_ACK' and x['goal_uuid']==t['goal_uuid'] and x['detail']['matches'] for x in e),
                'cancel/terminal exact UUID')
    end=e[-1]['record_ns']; zeros=[x for x in rows['velocity'] if x['record_ns']>=end]
    require(len(zeros)>=6 and all(x['zero'] for x in zeros) and
            zeros[-1]['record_ns']-zeros[0]['record_ns']>=300_000_000, 'post-END zero continuity')
    require(rows['safety'][-1]['blocked'] and rows['safety'][-1]['record_ns']>=end, 'missing final block')
    return dict(outcome=expected, started=1, goals=len(terminals), events=len(e), children=len(exits),
                mission_id=mid, epoch=epoch, goal_uuids=[x['goal_uuid'] for x in terminals],
                duration_s=metrics['elapsed_steady_s'], zero_samples=len(zeros),
                scope='actual DDS Mock only; physical success false')
