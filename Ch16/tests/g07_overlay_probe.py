"""Independent actual DDS witness. Physical camera and synthetic fixture never share a session."""
import hashlib,json,os,signal,subprocess,sys,time
from pathlib import Path
from uuid import uuid4
import cv2
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile,ReliabilityPolicy,DurabilityPolicy
from rclpy.serialization import serialize_message
from sensor_msgs.msg import Image
from ch15_interfaces.msg import MissionStatus
from cv_bridge import CvBridge
from ament_index_python.packages import get_package_prefix
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'Ch16/scripts'))
from experiment_runner import graph,write,stop
Q=QoSProfile(depth=100,reliability=ReliabilityPolicy.BEST_EFFORT,durability=DurabilityPolicy.VOLATILE)
CONTROL=('/cmd_vel','/ch15/cmd_vel_in','/ch13/reuse/cmd_vel_safe','/ch13/reuse/nav_cmd','/ch15/stop_request','/ch15/mission_block')
def require(ok,why):
    if not ok:raise RuntimeError(why)
def sha(x):return hashlib.sha256(x).hexdigest()
def key(m):return (m.header.stamp.sec,m.header.stamp.nanosec,m.header.frame_id)
def command(args,seconds=10):return subprocess.run(args,capture_output=True,text=True,timeout=seconds)
def main():
    mode=sys.argv[1];d=Path(sys.argv[2]);domain=int(sys.argv[3])
    require(mode in ('fixture','camera') and d.is_absolute() and 1<=domain<=232 and os.environ.get('CH16_ISOLATED_DDS')=='1','isolated session required')
    d.mkdir(parents=True,exist_ok=False)
    os.environ.update(ROS_DOMAIN_ID=str(domain),ROS_AUTOMATIC_DISCOVERY_RANGE='LOCALHOST',GZ_IP='127.0.0.1',
        GZ_PARTITION='ch16_g07_'+uuid4().hex,ROS_LOG_DIR=str(d/'ros-logs'))
    for k in ('ROS_LOCALHOST_ONLY','ROS_STATIC_PEERS','ROS_DISCOVERY_SERVER','RMW_IMPLEMENTATION','CYCLONEDDS_URI','FASTRTPS_DEFAULT_PROFILES_FILE','FASTDDS_DEFAULT_PROFILES_FILE'):os.environ.pop(k,None)
    if mode=='camera':
        os.environ.update(QT_QPA_PLATFORM='offscreen',EGL_PLATFORM='surfaceless',LIBGL_ALWAYS_SOFTWARE='1')
        os.environ.pop('DISPLAY',None)
    manifest=dict(run_id=d.name,profile='GZ_CUBE_OVERLAY' if mode=='camera' else 'SYNTHETIC_DDS_FIXTURE',
        domain=domain,source_sha=os.environ['CH16_SOURCE_SHA'],status_source='ABSENT' if mode=='camera' else 'EXPLICIT_SYNTHETIC_FIXTURE',
        full_mission_success=False)
    write(d/'run_manifest.json',manifest)
    children=[];exits=[];err=None;inputs={};outputs={};endpoint={};trace=None;n=None
    source=ROOT/'Ch15/ros2_ws/src/ch15_simulation/worlds/fetch_carry.sdf'
    source_hash=sha(source.read_bytes()) if mode=='camera' else None
    def spawn(name,args):
        log=(d/(name+'.log')).open('xb');p=subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        ident=Path(f'/proc/{p.pid}/stat').read_text().rsplit(')',1)[1].split()[19]
        children.append((name,p,log,ident))
        return p
    cv=CvBridge()
    def capture(m,k):
        h=key(m)
        if h[2] and len(k)<500:
            k[h]=dict(header=list(h),serialized=sha(serialize_message(m)),pixels=sha(bytes(m.data)),bgr=cv.imgmsg_to_cv2(m,'bgr8').copy())
    try:
        pre=graph();write(d/'graph_pre.json',pre);require(not any(pre),'domain not empty')
        if mode=='camera':
            s=command(['gz','sdf','-k',str(source)],20);(d/'sdf-check.log').write_text(s.stdout+s.stderr);require(s.returncode==0,'SDF validation')
            gz=spawn('gazebo',['gz','sim','-s','-r','-v','4','--headless-rendering',str(source)])
            end=time.monotonic()+55
            while time.monotonic()<end and gz.poll() is None:
                topics=command(['gz','topic','-l'],5).stdout.splitlines()
                if '/ch15/cube/rgbd/image' in topics:break
                time.sleep(.5)
            else:raise RuntimeError('native camera topic missing')
            q=command(['gz','topic','-i','-t','/ch15/cube/rgbd/image'],8);require(q.returncode==0 and 'gz.msgs.Image' in q.stdout,'native type')
            write(d/'native.json',dict(topic='/ch15/cube/rgbd/image',type='gz.msgs.Image',source_sha256=source_hash))
            exe=str(Path(get_package_prefix('ros_gz_bridge'))/'lib/ros_gz_bridge/parameter_bridge')
            spawn('bridge',[exe,'/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock','/ch15/cube/rgbd/image@sensor_msgs/msg/Image[gz.msgs.Image',
                '--ros-args','-p','override_frame_id:=camera_optical','-r','/ch15/cube/rgbd/image:=/camera/image_raw'])
        rclpy.init();n=Node('ch16_g07_witness')
        n.create_subscription(Image,'/camera/image_raw',lambda m:capture(m,inputs),Q)
        n.create_subscription(Image,'/camera/debug_overlay',lambda m:capture(m,outputs),Q)
        args=['--ros-args','-p','trace_path:='+str(d/'overlay_trace.json')]
        if mode=='fixture':
            args+=['-p','expected_mission_id:=fixture-g07','-p','expected_epoch:=7']
            image_pub=n.create_publisher(Image,'/camera/image_raw',QoSProfile(depth=1,reliability=ReliabilityPolicy.BEST_EFFORT,durability=DurabilityPolicy.VOLATILE))
            status_pub=n.create_publisher(MissionStatus,'/ch15/mission_state',QoSProfile(depth=10,reliability=ReliabilityPolicy.RELIABLE,durability=DurabilityPolicy.TRANSIENT_LOCAL))
        exe=str(Path(get_package_prefix('ch16_visualization'))/'lib/ch16_visualization/debug_visualizer')
        spawn('overlay',[exe,*args])
        def spin_until(fn,seconds):
            end=time.monotonic()+seconds
            while time.monotonic()<end:
                require(all(p.poll() is None for _,p,_,_ in children),'unexpected child exit')
                rclpy.spin_once(n,timeout_sec=.01)
                if fn():return
            raise RuntimeError('observation deadline')
        def ep(t):
            return [dict(node=e.node_name,type=e.topic_type,reliability=e.qos_profile.reliability.name,
                         durability=e.qos_profile.durability.name,depth=e.qos_profile.depth)
                    for e in n.get_publishers_info_by_topic(t)]
        def safety():
            require(not any(n.count_publishers(t) for t in CONTROL),'control publisher observed')
            pubs=n.get_publisher_names_and_types_by_node('ch16_debug_visualizer','/')
            require(all(t in ('/camera/debug_overlay','/rosout','/parameter_events') for t,_ in pubs),'unexpected overlay publisher')
        spin_until(lambda:n.count_publishers('/camera/image_raw')==1 and n.count_publishers('/camera/debug_overlay')==1 and n.count_subscribers('/camera/image_raw')>=2,30)
        endpoint={t:ep(t) for t in ('/camera/image_raw','/camera/debug_overlay','/ch15/mission_state','/clock')}
        write(d/'endpoints.json',endpoint)
        out=endpoint['/camera/debug_overlay'];require(len(out)==1 and out[0]['node']=='ch16_debug_visualizer' and out[0]['type']=='sensor_msgs/msg/Image' and out[0]['reliability']=='BEST_EFFORT' and out[0]['durability']=='VOLATILE','overlay QoS/owner')
        require(out[0]['depth'] in (0,1),'unexpected overlay history')
        require(endpoint['/camera/image_raw'][0]['type']=='sensor_msgs/msg/Image','input type')
        safety()
        if mode=='camera':
            require(not endpoint['/ch15/mission_state'] and len(endpoint['/clock'])==1,'camera must be independent')
            spin_until(lambda:len(outputs)>=14,60)
        else:
            # Separate synthetic high-rate DDS test: wrong retained identity, valid fresh, then stale.
            require(len(endpoint['/ch15/mission_state'])==1 and not endpoint['/clock'],'fixture isolation')
            spin_until(lambda:status_pub.get_subscription_count()>=1,10)
            status_pub.publish(MissionStatus(mission_id='wrong-session',epoch=7,profile='mock',source='MOCK',state='COMPLETED'))
            began=time.monotonic();seq=0;sent_valid=False;next_frame=began
            while time.monotonic()-began<4.5:
                now=time.monotonic();elapsed=now-began
                if elapsed>=1.0 and not sent_valid:
                    status_pub.publish(MissionStatus(mission_id='fixture-g07',epoch=7,profile='mock',source='MOCK',state='IDLE'));sent_valid=True
                if now>=next_frame:
                    seq+=1
                    pix=np.full((120,320,3),seq%251,dtype=np.uint8)
                    m=cv.cv2_to_imgmsg(pix,encoding='bgr8');m.header.stamp.sec=1;m.header.stamp.nanosec=seq*1_000_000;m.header.frame_id='fixture_optical'
                    image_pub.publish(m);next_frame=now+.05
                rclpy.spin_once(n,timeout_sec=.01)
            # Drain existing callbacks while no new image published.
            until=time.monotonic()+.4
            while time.monotonic()<until:rclpy.spin_once(n,timeout_sec=.01)
            require(sent_valid and len(inputs)>=50 and len(outputs)>=10,'actual fixture DDS samples')
        safety()
        require(len(outputs)>=10,'actual overlay frames')
        require(len(ep('/camera/debug_overlay'))==1 and len(ep('/camera/image_raw'))==1,'publisher drift')
    except BaseException as exc:err=repr(exc)[:500]
    finally:
        for name,p,log,ident in reversed(children):
            forced=False;server_stop=None
            if name=='gazebo' and p.poll() is None:
                try:
                    s=command(['gz','service','-s','/server_control','--reqtype','gz.msgs.ServerControl','--reptype','gz.msgs.Boolean','--timeout','1500','--req','stop: true'],5)
                    (d/'server-stop.log').write_text(s.stdout+s.stderr);server_stop=s.returncode==0 and 'true' in s.stdout.lower()
                    if server_stop:p.wait(timeout=15)
                except (OSError,subprocess.SubprocessError):server_stop=False
            if p.poll() is None:forced=stop(p)
            log.close();exits.append(dict(name=name,pid=p.pid,start_identity=ident,exit_code=p.poll(),forced=forced,server_stop=server_stop))
        if n is not None:n.destroy_node();rclpy.try_shutdown()
        write(d/'process_result.json',exits)
        post=graph();write(d/'graph_post.json',post)
    clean=len(exits)==(3 if mode=='camera' else 1) and all(x['exit_code']==0 and not x['forced'] for x in exits) and not any(post)
    rows=[];stats={}
    try:
        require(not err,err);require(clean,'cleanup')
        if mode=='camera':require(source_hash==sha(source.read_bytes()),'source changed')
        trace=json.loads((d/'overlay_trace.json').read_text());frames=trace['frames'];counts=trace['counts']
        require(counts['invalid']==counts['trace_overflow']==0 and counts['published']==len(frames),'trace/callback errors')
        require(counts['input']==counts['published']+counts['throttled']+counts['invalid'],'input accounting')
        stamps=[r['emission_ns'] for r in frames];gaps=[b-a for a,b in zip(stamps,stamps[1:])]
        require(len(stamps)>=10 and min(gaps)>=200_000_000,'rate violation')
        emitted={tuple(r['header']):r for r in frames};require(len(emitted)==len(frames),'duplicate headers')
        require(all(r['header']==r['input_header'] and r['input_before_sha256']==r['input_after_sha256'] for r in frames),'header/input mutation')
        require(set(outputs)<=set(emitted) and set(outputs)<=set(inputs),'unmatched DDS header')
        # Validate each observed output against separately observed input, and reconstruct expected top bar.
        for h,b in outputs.items():
            a=inputs[h];r=emitted[h]
            require(a['serialized']==r['input_before_sha256'] and b['pixels']==r['output_sha256'],'payload hash mismatch')
            require(a['bgr'].shape==b['bgr'].shape and np.array_equal(a['bgr'][40:],b['bgr'][40:]),'pixels outside bar changed')
            expected=np.zeros_like(a['bgr'][:40]);cv2.putText(expected,r['label'],(8,26),cv2.FONT_HERSHEY_SIMPLEX,.55,(255,255,255),1,cv2.LINE_8)
            require(np.array_equal(expected,b['bgr'][:40]),'rendered text pixels differ')
            rows.append(dict(header=list(h),kind=r['kind'],label=r['label'],status_age_ns=r['status_age_ns'],emission_ns=r['emission_ns'],
                input_sha256=a['serialized'],output_sha256=b['pixels'],outside_bar_equal=True,header_equal=True))
        kinds={r['kind'] for r in rows}
        for r in frames:
            age=r['status_age_ns'];kind=r['kind']
            require((kind=='UNKNOWN' and age is None and r['label']=='UNKNOWN') or
                (kind=='FRESH' and 0<=age<=1_000_000_000 and r['label'].startswith('LAST RX: ')) or
                (kind=='STALE' and age>1_000_000_000 and r['label']=='STALE STATUS'),'freshness evidence')
            accepted=[s for s in trace['status'] if s['accepted'] and s['receive_ns']<=r['label_at_ns']]
            require((not accepted and kind=='UNKNOWN') or (accepted and age==r['label_at_ns']-accepted[-1]['receive_ns']),'status timing parity')
        if mode=='camera':require(kinds=={'UNKNOWN'} and not trace['status'] and all(h[2]=='camera_optical' and h[:2]!=(0,0) for h in outputs),'actual camera identity')
        else:require(kinds=={'UNKNOWN','FRESH','STALE'} and counts['status_accepted']==1 and counts['status_rejected']>=1 and counts['throttled']>0,'fixture transitions')
        stats=dict(input_observed=len(inputs),output_observed=len(outputs),published=len(frames),header_equal=len(rows),input_unmodified=len(frames),
            exact_pixel_pairs=len(rows),min_emission_gap_ns=min(gaps),max_rate_hz=1e9/min(gaps),kinds=sorted(kinds),counts=counts,
            output_unobserved=len(frames)-len(outputs),control_publishers=0,source_sha256=source_hash)
        write(d/'pair_summary.json',rows)
    except BaseException as exc:err=err or repr(exc)[:500]
    result=dict(verdict='PASS' if not err and clean else 'FAIL',reason=err,scope=manifest['profile'],source_sha=manifest['source_sha'],clean=clean,stats=stats)
    write(d/'result.json',result);print(json.dumps(result),flush=True)
    if err:
        for name in ('gazebo','bridge','overlay'):
            p=d/(name+'.log')
            if p.is_file():print(name,p.read_text(errors='replace')[-4000:],flush=True)
    return 0 if result['verdict']=='PASS' else 1
if __name__=='__main__':sys.exit(main())
