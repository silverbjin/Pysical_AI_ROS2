"""Actual Mock publisher-only remap -> Ch16 relay -> independent typed DDS witness."""
import hashlib,json,os,random,signal,subprocess,sys,time
from pathlib import Path
from ament_index_python.packages import get_package_prefix
from rclpy.serialization import serialize_message
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Bool
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile,ReliabilityPolicy,DurabilityPolicy
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'Ch16/scripts'))
from g05_single_runner import env,stop
from experiment_runner import graph,write
from ch16_fault_injection.fault_injector import config

def require(ok,why):
    if not ok:raise RuntimeError(why)
def main():
    d=Path(sys.argv[1]);domain=int(sys.argv[2]);c=config(json.loads(sys.argv[3]));env(domain);d.mkdir(parents=True,exist_ok=False)
    write(d/'config.json',c)
    pre=graph();write(d/'graph_pre.json',pre);require(not any(pre),'domain not empty')
    qos=QoSProfile(depth=100,reliability=ReliabilityPolicy.BEST_EFFORT,durability=DurabilityPolicy.VOLATILE)
    rclpy.init();n=Node('ch16_relay_witness');rows={'input':[],'output':[],'stop':[]};children=[];exits=[];error=None
    def receive(m,k):
        rows[k].append(dict(stamp_ns=m.header.stamp.sec*10**9+m.header.stamp.nanosec,
                            sha256=hashlib.sha256(serialize_message(m)).hexdigest(),receive_ns=time.monotonic_ns(),age_ns=n.get_clock().now().nanoseconds-(m.header.stamp.sec*10**9+m.header.stamp.nanosec)))
    for t,k in [('/ch16/injection/scan_in','input'),('/scan','output')]:
        n.create_subscription(LaserScan,t,lambda m,key=k:receive(m,key),qos)
    n.create_subscription(Bool,'/ch15/stop_request',lambda m:rows['stop'].append(dict(stop=m.data,receive_ns=time.monotonic_ns())),QoSProfile(depth=100,reliability=ReliabilityPolicy.RELIABLE,durability=DurabilityPolicy.VOLATILE))
    def spawn_trace():
        f=(d/'watchdog.log').open('xb');p=subprocess.Popen([sys.executable,str(ROOT/'Ch16/tests/g05_watchdog_trace.py'),str(d/'watchdog.json')],stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
        children.append(('watchdog',p,f))
    def spawn(name,pkg,exe,args):
        f=(d/(name+'.log')).open('xb');p=subprocess.Popen([str(Path(get_package_prefix(pkg))/'lib'/pkg/exe),*args],stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
        children.append((name,p,f));return p
    def until(fn,seconds):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            require(all(p.poll() is None for _,p,_ in children),'unexpected child exit')
            rclpy.spin_once(n,timeout_sec=.02)
            if fn():return
        raise RuntimeError('deadline')
    def endpoints():
        a=n.get_publishers_info_by_topic('/ch16/injection/scan_in');b=n.get_publishers_info_by_topic('/scan')
        return [[x.node_name,x.topic_type,x.qos_profile.reliability.name,x.qos_profile.durability.name] for x in a],[[x.node_name,x.topic_type,x.qos_profile.reliability.name,x.qos_profile.durability.name] for x in b]
    expected=([['ch15_mock_servers','sensor_msgs/msg/LaserScan','BEST_EFFORT','VOLATILE']],[['ch16_scan_relay','sensor_msgs/msg/LaserScan','BEST_EFFORT','VOLATILE']])
    try:
        spawn('relay','ch16_fault_injection','fault_injector',['--config',str(d/'config.json'),'--receipt',str(d/'relay.json')])
        until(lambda:n.count_publishers('/scan')==1,10)
        spawn_trace()
        until(lambda:n.count_publishers('/ch15/stop_request')==1 and any(x.node_name=='ch15_sensor_watchdog' for x in n.get_subscriptions_info_by_topic('/scan')),10)
        src=spawn('source','ch15_adapters','mock_servers',['--ros-args','-r','/scan:=/ch16/injection/scan_in','-p','publish_target:=false'])
        until(lambda:endpoints()==expected and len(rows['input'])>=5,10)
        write(d/'endpoint_receipt.json',dict(input=expected[0],output=expected[1],scope='Mock publisher remap only; no mission start or safety remap'))
        until(lambda:len(rows['input'])>=120,30)
        require(endpoints()==expected,'publisher graph drift')
        # Shut source first, allow delayed samples to drain, then close relay.
        source_stop_ns=time.monotonic_ns()
        name,p,f=children.pop();forced=stop(p);exits.append(dict(name=name,exit_code=p.poll(),forced=forced));f.close()
        end=time.monotonic()+1
        while time.monotonic()<end:rclpy.spin_once(n,timeout_sec=.02)
    except BaseException as e:error=repr(e)
    finally:
        for name,p,f in reversed(children):
            forced=stop(p);exits.append(dict(name=name,exit_code=p.poll(),forced=forced));f.close()
        n.destroy_node();rclpy.try_shutdown();write(d/'witness.json',rows);write(d/'process_result.json',exits)
    post=graph();write(d/'graph_post.json',post)
    require(not error,error);require(len(exits)==3 and all(x['exit_code']==0 and not x['forced'] for x in exits) and not any(post),'cleanup')
    # independent receipt audit: no synthetic substitution for DDS data
    r=json.loads((d/'relay.json').read_text());a=r['counts'];require(r['config']==c and a['received']>=100,'actual received/config')
    require(a['received']==sum(a[k] for k in ('forwarded','random_drop','overflow_drop','pending','shutdown_drop')) and a['pending']==0 and a['shutdown_drop']==0,'queue accounting')
    require(r['max_pending']<=c['queue_limit'],'queue bounded')
    def key(x):return (x['stamp_ns'],x['sha256'])
    inputs={key(x) for x in rows['input']};outputs=[key(x) for x in rows['output']]
    received=[key(x['key']) for x in r['rows']];forwarded=[x for x in r['rows'] if x['outcome']=='forwarded']
    require(len(set(received))==len(received) and set(received)<=inputs,'input payload witness')
    expected_output=[key(x['key']) for x in forwarded]
    missing=[x for x in expected_output if x not in set(outputs)]
    extra=[x for x in outputs if x not in set(expected_output)]
    write(d/'comparison.json',dict(expected=len(expected_output),observed=len(outputs),missing=missing,extra=extra,
         duplicate=len(outputs)-len(set(outputs)),exact_order=outputs==expected_output))
    require(outputs==expected_output,'output payload/order mismatch')
    rng=random.Random(c['seed'])
    require(all((rng.random()<c['drop_probability'])==(x['outcome']=='random_drop') for x in r['rows']),'random decision mismatch')
    delays=[(x['forwarded_ns']-x['received_ns'])/1e6 for x in forwarded]
    require(all(x>=c['delay_ms'] for x in delays),'early forwarding')
    # Observe the original Watchdog, not a reimplementation of its latch.
    w=json.loads((d/'watchdog.json').read_text())
    scans=[x for x in w if x['kind']=='scan'];ticks=[x for x in w if x['kind']=='tick' and x['stamp_ns']>0]
    require(len(scans)>0 and ticks and rows['stop'],'actual watchdog evidence missing')
    require(all(x['stamp_ns'] in {k[0] for k in expected_output} for x in scans),'watchdog saw unknown source')
    latches=[x for x in ticks if x['first_latch']]
    require(len(latches)<=1 and all(x['latched'] for x in ticks[ticks.index(latches[0]):]) if latches else True,'unexpected automatic unlatch')
    # Exclude the intentional source-stop drain when interpreting active-window safety.
    active=[x for x in ticks if x['monotonic_ns']<=source_stop_ns]
    first=next((x for x in active if x['first_latch']),None)
    require(active,'no active guard observation')
    if c['delay_ms']==500:
        require(first is not None and first['age_ns']>300_000_000 and any(x['stop'] for x in rows['stop'] if x['receive_ns']<=source_stop_ns),'500ms stale scan must latch')
    if first:
        require(not first['valid'] or first['age_ns']<0 or first['age_ns']>300_000_000 or first['receipt_gap_s']>1.,'latch reason not evidenced')
    ages=[x['age_ns']/1e6 for x in scans if x['monotonic_ns']<=source_stop_ns]
    require(ages,'no active source age')
    safety=dict(active_latched=bool(first),first_latch=first,active_scan_samples=len(ages),
                age_min_ms=min(ages),age_max_ms=max(ages),stop_true=sum(x['stop'] for x in rows['stop']),
                stop_false=sum(not x['stop'] for x in rows['stop']),no_resume=True if first else None,
                final_latched=ticks[-1]['latched'])
    write(d/'safety_summary.json',safety)
    result=dict(verdict='PASS',source_sha=os.environ['CH16_SOURCE_SHA'],config=c,counts=a,source_observed=len(inputs),
                output_observed=len(outputs),exact_payloads=len(outputs),delay_min_ms=min(delays),delay_max_ms=max(delays),
                safety=safety,no_duplicate_publisher=True,clean_children=3,graph_cleanup=True,scope='actual DDS Mock scan application relay; not network loss')
    write(d/'result.json',result);print(json.dumps(result),flush=True)
if __name__=='__main__':main()
