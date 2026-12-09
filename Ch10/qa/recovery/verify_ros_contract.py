#!/usr/bin/env python3
"""G04 actual ROS graph/transport test using explicitly synthetic clock/joint feedback.

This is NOT Gazebo, physical movement, or measured tracking evidence.
"""
import argparse
import json
import math
import os
from pathlib import Path
import time
import yaml
import rclpy
from rclpy.node import Node
from rclpy.executors import SingleThreadedExecutor
from rclpy.parameter import Parameter
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import JointState
from std_msgs.msg import Float64, String
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from my_robot_interfaces.srv import SetGait
from my_quadruped_bot.quadruped_controller_ros2 import QuadrupedControllerROS2
from my_quadruped_bot.controller_core import JOINT_NAMES,JOINT_LIMITS

ROOT=Path(__file__).resolve().parents[2]
def require(x,label):
    if not x:raise AssertionError(label)

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    result=dict(stage='G04',source_sha=os.environ.get('RUN_SOURCE_SHA'),fixture='synthetic /clock + joint_states; real ROS 2 transport',physical_runtime='NOT_RUN',chapter_accepted=False,checks=[],errors=[])
    rclpy.init();ex=SingleThreadedExecutor();controller=None;fixture=None
    try:
        cfg=yaml.safe_load((ROOT/'ros2_ws/src/my_quadruped_bot/config/ros_gz_bridge.yaml').read_text())
        commands={x['ros_topic_name'] for x in cfg if x['direction']=='ROS_TO_GZ' and x['ros_type_name']=='std_msgs/msg/Float64'}
        expected={f'/model/my_quadruped/joint/{n}/cmd_pos' for n in JOINT_NAMES}
        require(commands==expected,'bridge topic set')
        require(any(x['ros_topic_name']=='/joint_states' and x['direction']=='GZ_TO_ROS' for x in cfg),'feedback bridge')
        result['checks'].append('bridge_12_float64')
        controller=QuadrupedControllerROS2();fixture=Node('ch10_g04_fixture')
        ex.add_node(controller);ex.add_node(fixture)
        require(abs(controller.dt-.02)<1e-9 and controller.get_parameter('use_sim_time').value,'50Hz sim time')
        cp=fixture.create_publisher(Clock,'/clock',10)
        jp=fixture.create_publisher(JointState,'/joint_states',10)
        vp=fixture.create_publisher(Twist,'/cmd_vel',10)
        last={};counts={};states=[];odoms=[]
        subscriptions=[]
        def on_joint(n,m):
            lo,hi=JOINT_LIMITS[JOINT_NAMES.index(n)%3]
            require(math.isfinite(m.data) and lo<=m.data<=hi,'invalid joint command')
            last[n]=m.data;counts[n]=counts.get(n,0)+1
        for n in JOINT_NAMES:
            subscriptions.append(fixture.create_subscription(Float64,f'/model/my_quadruped/joint/{n}/cmd_pos',lambda m,n=n:on_joint(n,m),10))
        subscriptions.append(fixture.create_subscription(String,'/quadruped_controller/state',lambda m:states.append(json.loads(m.data)),10))
        subscriptions.append(fixture.create_subscription(Odometry,'/odom',lambda m:odoms.append(m),10))
        ns=0
        def tick(send_joint=True,vel=None,advance=40_000_000,lead_ns=0):
            nonlocal ns
            ns+=advance
            c=Clock();c.clock.sec=ns//1_000_000_000;c.clock.nanosec=ns%1_000_000_000;cp.publish(c)
            if send_joint:
                j=JointState();stamp=ns+lead_ns;j.header.stamp.sec=stamp//1_000_000_000;j.header.stamp.nanosec=stamp%1_000_000_000;j.name=list(JOINT_NAMES);j.position=[last.get(n,0.) for n in JOINT_NAMES];jp.publish(j)
            if vel is not None:
                m=Twist();m.linear.x=float(vel[0]);m.linear.y=float(vel[1]);m.angular.z=float(vel[2]);vp.publish(m)
            until=time.monotonic()+.026
            while time.monotonic()<until:ex.spin_once(timeout_sec=.002)
        for _ in range(12):tick(send_joint=False)
        require(not counts,'command before feedback')
        for _ in range(180):tick()
        require(len(counts)==12,'not all joint commands observed')
        require(states and states[-1]['state']=='STAND','stand fixture not reached')
        require(controller.count_publishers('/joint_states')==1,'feedback has second publisher')
        require(odoms and odoms[-1].child_frame_id=='base_footprint','TF child contract')
        require(all(controller.count_publishers(t)==1 for t in expected),'single command publisher')
        result['checks']+=['no_command_before_feedback','fixture_stand','12_finite_limit_commands','single_command_owner','measurement_only_joint_states','odom_base_footprint']
        require(not controller.set_parameters([Parameter('alpha',value=-.1)])[0].successful,'invalid alpha accepted')
        require(controller.set_parameters([Parameter('alpha',value=.2)])[0].successful and controller.alpha==.2,'alpha not applied')
        client=fixture.create_client(SetGait,'/set_gait')
        for _ in range(20):
            if client.service_is_ready():break
            tick()
        require(client.service_is_ready(),'SetGait not available')
        req=SetGait.Request();req.gait_name='pace';f=client.call_async(req)
        for _ in range(30):
            tick()
            if f.done():break
        require(f.done() and f.result().success,'gait service failed')
        for _ in range(8):tick()
        require(controller.controller.applied[0]=='pace','gait not applied')
        require(controller.set_parameters([Parameter('step_freq',value=1.5)])[0].successful,'freq rejected')
        for _ in range(8):tick()
        require(abs(controller.controller.applied[1]-1.5)<1e-9,'freq not applied')
        result['checks']+=['validated_params','SetGait_service','applied_frequency']
        for _ in range(45):tick(vel=(.15,0.,0.))
        require(controller.controller.state.name=='LOCOMOTION','fixture motion not reached')
        before=controller.feedback_order_fallbacks
        for _ in range(8):tick(vel=(.15,0.,0.),lead_ns=7_000_000)
        require(controller.controller.state.name=='LOCOMOTION','bounded arrival skew reset motion')
        require(controller.feedback_order_fallbacks>before,'causal fallback not observed')
        result['checks'].append('bounded_future_stamp_causal_fallback')
        # Command silence: both simulated and wall freshness are tested by continued clock.
        for _ in range(45):tick()
        require(controller.last_cmd_wall is None and controller.controller.state.name=='STAND','expiry did not recover')
        for _ in range(30):tick(vel=(0.,0.,.2))
        require(controller.controller.state.name=='LOCOMOTION','yaw command not active')
        for _ in range(35):tick(vel=(0.,0.,0.))
        require(controller.controller.state.name=='STAND','zero did not stop')
        for _ in range(25):tick(vel=(.1,0.,0.))
        tick(advance=-500_000_000)
        for _ in range(35):tick()
        require(controller.last_cmd_wall is None and controller.controller.state.name=='STAND','clock jump did not invalidate motion')
        result['checks']+=['fresh_cmd_motion','cmd_expiry','zero_stop','clock_jump_invalidation']
        conflict=fixture.create_publisher(Float64,next(iter(expected)),10)
        for _ in range(25):tick()
        require(controller.block_reason=='ownership','duplicate publisher not blocked')
        before=sum(counts.values())
        for _ in range(15):tick()
        require(sum(counts.values())==before,'commands during conflict')
        fixture.destroy_publisher(conflict)
        result['checks'].append('duplicate_publisher_fail_closed')
        for _ in range(180):tick()
        require(controller.controller.state.name=='STAND','recovery after duplicate publisher')
        for _ in range(25):tick(vel=(.1,0.,0.))
        for _ in range(5):tick(vel=(.1,0.,0.),lead_ns=200_000_000)
        require(controller.block_reason=='feedback','large future stamp not blocked')
        for _ in range(180):tick()
        for _ in range(25):tick(vel=(.1,0.,0.))
        for _ in range(25):tick(send_joint=False,vel=(.1,0.,0.))
        require(controller.block_reason=='feedback','real feedback loss not blocked')
        result['checks']+=['large_future_stamp_fail_closed','feedback_loss_fail_closed']
        result['command_sample_counts']=counts
        result['status']='G04_ROS_FIXTURE_SCOPED_PASS'
    except Exception as exc:
        result['status']='FAIL';result['errors'].append(repr(exc))
    finally:
        if controller is not None:ex.remove_node(controller);controller.destroy_node()
        if fixture is not None:ex.remove_node(fixture);fixture.destroy_node()
        ex.shutdown()
        if rclpy.ok():rclpy.shutdown()
        (a.out/'g04_receipt.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
        print(json.dumps(result,allow_nan=False))
    return 0 if result['status']=='G04_ROS_FIXTURE_SCOPED_PASS' else 1
if __name__=='__main__':raise SystemExit(main())
