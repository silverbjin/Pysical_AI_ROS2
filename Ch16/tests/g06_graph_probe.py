"""Actual idle Mock graph/TF audit; no Trigger, action Goal, or command publisher."""
import json,os,subprocess,sys,time
from pathlib import Path
from ament_index_python.packages import get_package_prefix
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile,ReliabilityPolicy,DurabilityPolicy
from tf2_msgs.msg import TFMessage
from geometry_msgs.msg import Twist
from ch15_interfaces.msg import MissionStatus
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'Ch16/scripts'))
from experiment_runner import graph,write
from g05_single_runner import env,stop
P={
'/scan':('ch15_mock_servers','sensor_msgs/msg/LaserScan','BEST_EFFORT','VOLATILE',1),
'/ch15/ready':('ch15_readiness_monitor','ch15_interfaces/msg/ReadyState','RELIABLE','VOLATILE',1),
'/ch15/stop_request':('ch15_sensor_watchdog','std_msgs/msg/Bool','RELIABLE','VOLATILE',10),
'/ch15/cmd_vel_in':('ch15_mock_servers','geometry_msgs/msg/TwistStamped','RELIABLE','VOLATILE',1),
'/cmd_vel':('ch15_command_arbiter','geometry_msgs/msg/Twist','RELIABLE','VOLATILE',1),
'/ch15/safety_state':('ch15_command_arbiter','ch15_interfaces/msg/SafetyState','RELIABLE','TRANSIENT_LOCAL',10),
'/ch15/mission_state':('ch15_mission_executor','ch15_interfaces/msg/MissionStatus','RELIABLE','TRANSIENT_LOCAL',10),
'/ch15/mission_event':('ch15_mission_executor','ch15_interfaces/msg/MissionEvent','RELIABLE','VOLATILE',100),
'/ch15/mission_block':('ch15_mission_executor','std_msgs/msg/Bool','RELIABLE','VOLATILE',10),
'/ch15/target_observation':('ch15_mock_servers','ch15_interfaces/msg/TargetObservation','RELIABLE','VOLATILE',1),
'/ch15/target_pose':('ch15_mission_executor','geometry_msgs/msg/PoseStamped','RELIABLE','VOLATILE',1),
'/ch15/gait_state':('ch15_mock_servers','std_msgs/msg/String','RELIABLE','TRANSIENT_LOCAL',1)}
def main():
    d=Path(sys.argv[1]);d.mkdir();env(160);pre=graph();write(d/'graph_pre.json',pre);assert not any(pre)
    children=[];exits=[];error=None;receipts={};tf=[];states=[];vel=[]
    rclpy.init();n=Node('ch16_icd_observer')
    tl=QoSProfile(depth=10,reliability=ReliabilityPolicy.RELIABLE,durability=DurabilityPolicy.TRANSIENT_LOCAL)
    n.create_subscription(TFMessage,'/tf_static',lambda m:tf.extend(dict(parent=x.header.frame_id,child=x.child_frame_id,
        t=[x.transform.translation.x,x.transform.translation.y,x.transform.translation.z],
        q=[x.transform.rotation.x,x.transform.rotation.y,x.transform.rotation.z,x.transform.rotation.w]) for x in m.transforms),tl)
    n.create_subscription(MissionStatus,'/ch15/mission_state',lambda m:states.append(dict(profile=m.profile,state=m.state,full=m.full_mission_success)),tl)
    n.create_subscription(Twist,'/cmd_vel',lambda m:vel.append(all(v==0 for v in (m.linear.x,m.linear.y,m.linear.z,m.angular.x,m.angular.y,m.angular.z))),10)
    def spawn(pkg,exe,args=()):
        log=(d/(exe+'.log')).open('xb');p=subprocess.Popen([str(Path(get_package_prefix(pkg))/'lib'/pkg/exe),*args],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        children.append((exe,p,log))
    def snapshot():
        return {t:[(e.node_name,e.topic_type,e.qos_profile.reliability.name,e.qos_profile.durability.name,e.qos_profile.depth)
                   for e in n.get_publishers_info_by_topic(t)] for t in P}
    try:
        spawn('ch15_adapters','mock_servers')
        spawn('ch15_safety','sensor_watchdog')
        spawn('ch15_safety','command_arbiter',['--ros-args','-p','require_mission_authorization:=true'])
        spawn('ch15_safety','readiness_monitor')
        spawn('ch15_mission','mission_executor',['--ros-args','-p','auto_start:=false','-p','evidence_dir:='+str(d/'executor')])
        deadline=time.monotonic()+30
        while time.monotonic()<deadline:
            assert all(p.poll() is None for _,p,_ in children),'unexpected child exit'
            rclpy.spin_once(n,timeout_sec=.05)
            receipts=snapshot()
            # DDS endpoint depth may be unknown for a remote writer; exact offered
            # history is recorded and source config remains authoritative.
            if all(len(receipts[k])==1 and receipts[k][0][:4]==v[:4] for k,v in P.items()) and tf and len(states)>=3 and len(vel)>=10:break
        else:raise RuntimeError('graph/TF discovery incomplete')
        assert all(len(receipts[k])==1 and receipts[k][0][:4]==v[:4] for k,v in P.items())
        assert all(x['parent']=='map' and x['child']=='base_link' and x['t']==[0.,0.,0.] and x['q']==[0.,0.,0.,1.] for x in tf)
        assert all(x==dict(profile='mock',state='IDLE',full=False) for x in states) and all(vel)
        assert n.count_publishers('/clock')==0
    except BaseException as exc:error=repr(exc)
    finally:
        for name,p,log in reversed(children):
            forced=stop(p);exits.append(dict(name=name,exit_code=p.poll(),forced=forced));log.close()
        n.destroy_node();rclpy.try_shutdown()
        write(d/'endpoints.json',receipts);write(d/'tf.json',tf);write(d/'idle.json',dict(states=states,zero=vel,trigger_calls=0));write(d/'process_result.json',exits)
    post=graph();write(d/'graph_post.json',post)
    clean=len(exits)==5 and all(x['exit_code']==0 and not x['forced'] for x in exits) and not any(post)
    write(d/'result.json',dict(verdict='PASS' if not error and clean else 'FAIL',reason=error,
        endpoints=len(receipts),expected_endpoints=len(P),tf_edges=len(tf),idle_samples=len(states),zero_samples=len(vel),
        clean_children=len(exits),graph_cleanup=clean,source_sha=os.environ['CH16_SOURCE_SHA'],scope='actual idle DDS graph, no mission start'))
    assert not error and clean,(error,exits,receipts)
    print('G06_ACTUAL_IDLE_ICD_PASS',len(P),len(tf),flush=True)
if __name__=='__main__':main()
