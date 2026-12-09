#!/usr/bin/env python3
"""W08 component diagnostics; never a Basic mission or acceptance test.
Two fresh isolated processes: installed velocity smoother with synthetic clock;
then original platform+gateway+wire+policy with free scene and actual clock.
No product config, policy, actuator, collision or safety modification.
"""
import argparse
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import traceback

def delta(a,b):
    return math.atan2(math.sin(b-a),math.cos(b-a))

def summarize(rows,start_ns,end_ns):
    # start_ns is the last observed clock BEFORE changing the command.
    # A sample at that stamp belongs to the preceding phase, not this phase.
    selected=[r for r in rows if start_ns < round(r['sim_s']*1e9) <= end_ns]
    assert len(selected)>=50, 'insufficient engine samples'
    assert all(b['sim_s']>a['sim_s'] for a,b in zip(selected,selected[1:])), 'nonmonotonic engine'
    assert all(math.isfinite(v) for r in selected for v in [r['vx'],r['wz'],*r['qpos'][:7],*r['qvel'][:6]])
    assert all(r['mode']=='ARMED' and not r['fault'] for r in selected), 'engine guard not armed'
    assert max(abs(r['vx']) for r in selected)<=1e-12, 'unexpected forward policy input'
    assert any(abs(r['wz'])>=.05 for r in selected), 'no admitted yaw command'
    def yaw(q):
        w,x,y,z=q[3:7]
        return math.atan2(2*(w*z+x*y),1-2*(y*y+z*z))
    x,y=selected[0]['qpos'][:2]
    return dict(samples=len(selected),first_sim_s=selected[0]['sim_s'],last_sim_s=selected[-1]['sim_s'],
                max_abs_policy_vx=max(abs(r['vx']) for r in selected),
                min_policy_wz=min(r['wz'] for r in selected),max_policy_wz=max(r['wz'] for r in selected),
                net_xy_m=math.hypot(selected[-1]['qpos'][0]-x,selected[-1]['qpos'][1]-y),
                max_xy_m=max(math.hypot(r['qpos'][0]-x,r['qpos'][1]-y) for r in selected),
                path_xy_m=sum(math.hypot(b['qpos'][0]-a['qpos'][0],b['qpos'][1]-a['qpos'][1]) for a,b in zip(selected,selected[1:])),
                yaw_change_rad=sum(delta(yaw(a['qpos']),yaw(b['qpos'])) for a,b in zip(selected,selected[1:])))

def self_test():
    rows=[dict(sim_s=i*.02,vx=0.,wz=.1,mode='ARMED',fault='',qpos=[i*.001,0,.4,1.,0.,0.,0.],qvel=[.05,0,0,0,0,0]) for i in range(151)]
    rows[0].update(mode='DISARMED',wz=0.)
    r=summarize(rows,0,3_000_000_000)
    assert r['samples']==150 and abs(r['net_xy_m']-.149)<1e-12
    for key,val in [('vx',.001),('mode','FAULT'),('mode','DISARMED'),('fault','test'),('wz',float('nan'))]:
        bad=[dict(x) for x in rows];bad[70][key]=val
        try:summarize(bad,0,3_000_000_000)
        except AssertionError:pass
        else:raise AssertionError('negative fixture unexpectedly passed: '+key)
    print('SE2_ANALYSIS_FIXTURE_PASS')

def run(root,out,kind):
    import rclpy
    from rclpy.node import Node
    from ament_index_python.packages import get_package_prefix
    from geometry_msgs.msg import TwistStamped
    from nav_msgs.msg import Odometry
    from rosgraph_msgs.msg import Clock
    from std_msgs.msg import String
    from std_srvs.srv import Trigger
    from lifecycle_msgs.srv import ChangeState, GetState
    from lifecycle_msgs.msg import Transition
    from rclpy.parameter import Parameter
    from rcl_interfaces.srv import GetParameters
    from ch13_navigation_reuse.command_gateway import N,ns,set_stamp
    # Reuse the existing R2 bounded service-call implementation.
    sys.path.insert(0,str(root/'Ch13/scripts/reuse_13_5'))
    from run_r2_probe import service_call
    out.mkdir(parents=True,exist_ok=False)
    s=dict(scope=kind,status='FAIL_OR_INCOMPLETE',mission_reexecuted=False,physical_acceptance=False,events=[],phases=[])
    children=[]; logs=[]; observations=[]; statuses=[]; clocks=0; state=None
    command=0.; gateway={}; platform={}; node=None; initialized=False; shutdown_ack=False
    def spawn(name,argv):
        f=(out/(name+'.log')).open('w');logs.append(f)
        p=subprocess.Popen(argv,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
        children.append((name,p));s['events'].append(dict(event='spawn',name=name,pid=p.pid,argv=argv))
        return p
    def active_children():
        return all(p.poll() is None for _,p in children)
    def on_clock(m):
        nonlocal clocks
        clocks=ns(m.clock)
    def on_state(m):
        nonlocal state
        state=m
        p=m.pose.pose.position;q=m.pose.pose.orientation;v=m.twist.twist.linear;w=m.twist.twist.angular
        observations.append(dict(topic='odom',stamp_ns=ns(m.header.stamp),wall_ns=time.monotonic_ns(),x=p.x,y=p.y,yaw=math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z)),vx=v.x,vy=v.y,wz=w.z))
    def on_status(m,key):
        nonlocal gateway,platform
        value=json.loads(m.data);statuses.append(dict(topic=key,receipt_wall_ns=time.monotonic_ns(),value=value))
        if key=='gateway':gateway=value
        else:platform=value
    def on_twist(m,key):
        observations.append(dict(topic=key,stamp_ns=ns(m.header.stamp),clock_ns=clocks,wall_ns=time.monotonic_ns(),vx=m.twist.linear.x,wz=m.twist.angular.z))
    def until(predicate,timeout,guard=False):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            rclpy.spin_once(node,timeout_sec=.01)
            if guard:
                assert active_children(),'child exited during measurement'
                assert not (gateway.get('fault') or platform.get('fault')),'guard fault during measurement'
            if predicate():return True
        return False
    clients={}
    def call(name,request,service=Trigger,timeout=5):
        return service_call(node,name,request,until,clients,service=service,timeout=timeout)
    try:
        rclpy.init();initialized=True;node=Node('w08_isolated_se2')
        if kind=='smoother':
            # No engine or controller, synthetic /clock, isolated DDS domain.
            cfg=root/'Ch13/ros2_ws/src/ch13_navigation_reuse/config'
            executable=Path(get_package_prefix('nav2_velocity_smoother'))/'lib/nav2_velocity_smoother/velocity_smoother'
            spawn('smoother',[str(executable),'--ros-args','--params-file',str(cfg/'nav2_params.yaml'),'--params-file',str(cfg/'level2_velocity_limits.yaml'),'-r','cmd_vel:=/w08_fixture/input','-r','cmd_vel_smoothed:=/w08_fixture/output'])
            clock_pub=node.create_publisher(Clock,'/clock',1)
            pub=node.create_publisher(TwistStamped,'/w08_fixture/input',1)
            node.create_subscription(TwistStamped,'/w08_fixture/output',lambda m:on_twist(m,'smoothed'),10)
            def send():
                nonlocal clocks
                clocks+=20_000_000
                c=Clock();set_stamp(c.clock,clocks);clock_pub.publish(c)
                m=TwistStamped();set_stamp(m.header.stamp,clocks);m.header.frame_id='reuse/nav_base';m.twist.angular.z=command
                pub.publish(m)
            node.create_timer(.02,send)
            for transition in [Transition.TRANSITION_CONFIGURE,Transition.TRANSITION_ACTIVATE]:
                req=ChangeState.Request();req.transition.id=transition
                assert call('/velocity_smoother/change_state',req,ChangeState).success
            req=GetParameters.Request();req.names=['enable_stamped_cmd_vel','feedback','scale_velocities','max_velocity','min_velocity','max_accel','max_decel','smoothing_frequency']
            values=call('/velocity_smoother/get_parameters',req,GetParameters).values
            effective=dict(stamped=values[0].bool_value,feedback=values[1].string_value,scale=values[2].bool_value,max=list(values[3].double_array_value),min=list(values[4].double_array_value),accel=list(values[5].double_array_value),decel=list(values[6].double_array_value),frequency=values[7].double_value)
            s['effective_parameters']=effective
            assert effective==dict(stamped=True,feedback='OPEN_LOOP',scale=False,max=[.2,0.,.1],min=[0.,0.,-.1],accel=[.3,0.,.5],decel=[-.3,0.,-.5],frequency=20.)
            for name,target,duration in [('zero',0.,1.),('negative',-.1,3.),('stop1',0.,1.),('positive',.1,3.),('stop2',0.,1.)]:
                command=target;begin=clocks
                assert until(lambda:clocks-begin>=round(duration*1e9),duration+5,True)
                r=[x for x in observations if x['topic']=='smoothed' and begin<=x['clock_ns']<=clocks]
                assert len(r)>=max(5,int(duration*8)),(name,len(r))
                assert all(math.isfinite(x['vx']) and math.isfinite(x['wz']) and abs(x['vx'])<=1e-12 for x in r)
                assert max(abs(x['wz']) for x in r)<=.10000001
                if target:assert any(abs(x['wz']-target)<1e-6 for x in r),name
                else:assert abs(r[-1]['wz'])<1e-6,name
                s['phases'].append(dict(name=name,target_wz=target,samples=len(r),max_abs_vx=max(abs(x['vx']) for x in r),last_wz=r[-1]['wz']))
            req=ChangeState.Request();req.transition.id=Transition.TRANSITION_DEACTIVATE
            assert call('/velocity_smoother/change_state',req,ChangeState).success
            req=ChangeState.Request();req.transition.id=Transition.TRANSITION_CLEANUP
            assert call('/velocity_smoother/change_state',req,ChangeState).success
            s['status']='SMOOTHER_ZERO_VX_FIXTURE_PASS'
        else:
            # Same installed gateway/ingress/platform/policy, no Nav2 or mission.
            # Free scene (not Level2 pick scene) intentionally separates response.
            spawn('ingress',[str(Path(get_package_prefix('ch13_reuse_wire'))/'lib/ch13_reuse_wire/ingress'),'--navigation-only'])
            spawn('gateway',[sys.executable,'-m','ch13_navigation_reuse.command_gateway'])
            engine_cmd=[sys.executable,'-m','ch13_navigation_reuse.platform_adapter']
            if os.environ.get('W08_POLICY_CONTACT_TRACE')=='1':
                engine_cmd=[sys.executable,str(root/'Ch13/scripts/diagnose_w08_policy_contact_trace.py')]
            engine=spawn('platform',engine_cmd+['--repo-root',str(root),'--scene','free','--max-sim-s','35','--report',str(out/'engine.json')])
            node.create_subscription(Clock,'/clock',on_clock,1)
            node.create_subscription(Odometry,N+'/odometry',on_state,1)
            node.create_subscription(String,N+'/gateway/status',lambda m:on_status(m,'gateway'),1)
            node.create_subscription(String,N+'/platform/status',lambda m:on_status(m,'platform'),1)
            node.create_subscription(TwistStamped,N+'/cmd_vel_safe',lambda m:on_twist(m,'safe'),10)
            pub=node.create_publisher(TwistStamped,N+'/cmd_vel_raw',1)
            def send():
                if not clocks:return
                m=TwistStamped();set_stamp(m.header.stamp,clocks);m.header.frame_id='reuse/nav_base';m.twist.angular.z=command
                pub.publish(m)
                on_twist(m,'raw')
            node.create_timer(.02,send)
            assert until(lambda:state is not None and clocks>2_000_000_000 and gateway.get('ready_for_arm') and platform.get('stationary_ready') and platform.get('counts',{}).get('safe')==1,45,True),'startup admission'
            for name in ['gateway','platform']:
                assert call(N+'/'+name+'/arm',Trigger.Request()).success,name
            assert until(lambda:gateway.get('mode')=='ARMED' and platform.get('mode')=='ARMED',5,True),'arm status not observed'
            for target in [-.1,.1]:
                assert until(lambda:platform.get('stationary_ready'),8,True),'not settled before turn'
                start_ns=clocks; x0=state.pose.pose.position.x;y0=state.pose.pose.position.y
                command=target
                def boundary():
                    return clocks-start_ns>=3_000_000_000 or math.hypot(state.pose.pose.position.x-x0,state.pose.pose.position.y-y0)>.25
                assert until(boundary,15,True),'turn deadline'
                end_ns=clocks;command=0.
                s['phases'].append(dict(target_wz=target,start_ns=start_ns,end_ns=end_ns,displacement_bound_triggered=math.hypot(state.pose.pose.position.x-x0,state.pose.pose.position.y-y0)>.25))
                assert until(lambda:platform.get('stationary_ready'),8,True),'actual stop not settled'
                assert clocks-end_ns<=5_000_000_000,'actual stop exceeded sim bound'
                s['phases'][-1]['settled_ns']=clocks
                if s['phases'][-1]['displacement_bound_triggered']:break
            shutdown_ack=call(N+'/platform/shutdown',Trigger.Request()).success
            assert shutdown_ack,'shutdown not acknowledged'
            engine.wait(timeout=12);assert engine.returncode==0
            report=json.loads((out/'engine.json').read_text())
            assert report['result']=='COMPLETED' and report['normal_shutdown_requested'] and report['rx_joined'] and report['upstream_threads_joined'] and report.get('camera_worker_joined',True)
            rows=[json.loads(line) for line in (out/'engine_observations.jsonl').read_text().splitlines() if line]
            for phase in s['phases']:
                phase['measurement']=summarize(rows,phase['start_ns'],phase['end_ns'])
            s['compiled_model_sha256']=report['compiled_model_sha256'];s['policy_hashes']=report['policy_hashes']
            s['status']='COMPONENT_MEASURED' if len(s['phases'])==2 and not any(p['displacement_bound_triggered'] for p in s['phases']) else 'DIAGNOSTIC_DISPLACEMENT_BOUND_STOP'
    except BaseException:
        s['error']=traceback.format_exc();s['status']='FAIL_OR_INCOMPLETE'
    finally:
        command=0.
        if node is not None and kind=='platform' and not shutdown_ack and active_children():
            try:
                if until(lambda:platform.get('stationary_ready'),8):shutdown_ack=call(N+'/platform/shutdown',Trigger.Request(),timeout=2).success
            except BaseException:s['cleanup_error']=traceback.format_exc()
        s['shutdown_ack']=shutdown_ack
        if node is not None:node.destroy_node()
        if initialized:rclpy.try_shutdown()
        for name,p in reversed(children):
            if p.poll() is None:
                os.killpg(p.pid,signal.SIGINT)
                try:p.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(p.pid,signal.SIGTERM)
                    try:p.wait(timeout=3)
                    except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait(timeout=3)
            try:os.killpg(p.pid,0);residual=True
            except ProcessLookupError:residual=False
            s.setdefault('children',[]).append(dict(name=name,pid=p.pid,rc=p.returncode,residual_group=residual))
        for f in logs:f.close()
        if any(c['residual_group'] for c in s.get('children',[])):s['status']='FAIL_OR_INCOMPLETE'
        (out/'observations.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in observations))
        (out/'status.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in statuses))
        (out/'result.json').write_text(json.dumps(s,indent=2)+'\n')
        print(json.dumps(s,indent=2),flush=True)
    return 0 if s['status'] in ('SMOOTHER_ZERO_VX_FIXTURE_PASS','COMPONENT_MEASURED') else 1

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--self-test',action='store_true');p.add_argument('--root',type=Path);p.add_argument('--out',type=Path);p.add_argument('--kind',choices=['smoother','platform'])
    a=p.parse_args()
    if a.self_test:self_test()
    else:
        assert a.root and a.out and a.kind
        # env.sh fixes domain 135, override only for synthetic fixture process.
        if a.kind=='smoother':os.environ['ROS_DOMAIN_ID']='136'
        assert os.environ.get('ROS_LOCALHOST_ONLY')=='1'
        sys.exit(run(a.root.resolve(),a.out.resolve(),a.kind))
