#!/usr/bin/env python3
"""Native original launch/50Hz/TF/parameter/SetGait/window verification.
No motion command. Actual original Gazebo/RSP, not a synthetic fixture.
"""
import argparse
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import time
import rclpy
from rclpy.qos import qos_profile_sensor_data
from rclpy.parameter import Parameter
from rclpy.time import Time
from rcl_interfaces.srv import SetParameters
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import JointState
from std_msgs.msg import Float64,String
from nav_msgs.msg import Odometry
from tf2_ros import Buffer, TransformListener
from my_robot_interfaces.srv import SetGait
from my_quadruped_bot.controller_core import JOINT_NAMES,JOINT_LIMITS

def require(ok,why):
    if not ok:raise AssertionError(why)
def alive(pid):
    result=subprocess.run(['ps','-eo','pgid=,stat='],capture_output=True,text=True,timeout=5)
    return any(int(x.split()[0])==pid and not x.split()[1].startswith('Z') for x in result.stdout.splitlines() if len(x.split())==2)

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--headless-ci',action='store_true');a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    result=dict(scope='original launch + installed 50Hz entrypoint + TF + parameters + SetGait',
        source_sha=os.environ.get('RUN_SOURCE_SHA'),gui_required=not a.headless_ci,physical_movement='NOT_REQUESTED',
        checks=[],errors=[],cleanup=[])
    owned=[];rclpy.init();node=rclpy.create_node('ch10_native_gui_observer')
    data={'clock':[],'joint':[],'state':[],'odom':[]};counts={};invalid=[]
    def sub(typ,t,k,convert=lambda x:x,qos=qos_profile_sensor_data):
        return node.create_subscription(typ,t,lambda m:data[k].append(convert(m)),qos)
    subscriptions=[sub(Clock,'/clock','clock',lambda m:m.clock.sec+m.clock.nanosec/1e9),
        sub(JointState,'/joint_states','joint',lambda m:dict(zip(m.name,m.position))),
        sub(String,'/quadruped_controller/state','state',lambda m:json.loads(m.data),10),
        sub(Odometry,'/odom','odom',lambda m:dict(frame=m.header.frame_id,child=m.child_frame_id),10)]
    buf=Buffer();listener=TransformListener(buf,node)
    def cmd(n,m):
        lo,hi=JOINT_LIMITS[JOINT_NAMES.index(n)%3]
        if not math.isfinite(m.data) or not lo<=m.data<=hi:invalid.append(n)
        counts[n]=counts.get(n,0)+1
    for n in JOINT_NAMES:
        subscriptions.append(node.create_subscription(Float64,f'/model/my_quadruped/joint/{n}/cmd_pos',lambda m,n=n:cmd(n,m),10))
    def spin_until(pred,sec,label):
        end=time.monotonic()+sec
        while time.monotonic()<end:
            rclpy.spin_once(node,timeout_sec=.03)
            if pred():return
            require(all(proc.poll() is None for _,proc,_ in owned),'unexpected owned process exit')
        raise AssertionError(label)
    def start(label,args):
        f=(a.out/(label+'.log')).open('w')
        try:proc=subprocess.Popen(args,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
        except Exception:f.close();raise
        owned.append((label,proc,f))
    def window():
        s=subprocess.run(['xwininfo','-root','-tree'],capture_output=True,text=True,timeout=5)
        (a.out/'gazebo_gui_windows.txt').write_text(s.stdout+s.stderr)
        return s.returncode==0 and 'gazebo' in s.stdout.lower()
    def service(typ,name,req):
        c=node.create_client(typ,name)
        try:
            spin_until(c.service_is_ready,15,name+' unavailable')
            f=c.call_async(req);spin_until(f.done,12,name+' timed out')
            return f.result()
        finally:node.destroy_client(c)
    try:
        cmdline=['ros2','launch','my_quadruped_bot','simulation.launch.py']
        if a.headless_ci:
            # The original launch defaults to GUI. This smoke has no headless
            # fallback: skip only from a separate scoped CI static check.
            raise AssertionError('original GUI launch cannot be claimed in headless CI')
        start('original_launch',cmdline)
        spin_until(lambda:len(data['clock'])>=3 and len(data['joint'])>=3,60,'original launch no clock/joint feedback')
        require(window(),'actual Gazebo GUI window missing')
        require(node.count_publishers('/joint_states')==1,'joint state authority')
        require(all(n in data['joint'][-1] and math.isfinite(data['joint'][-1][n]) for n in JOINT_NAMES),'real joint feedback missing')
        spin_until(lambda:buf.can_transform('base_footprint','base_link',Time()),15,'RSP static TF missing')
        result['checks']+=['original_launch_clock_joints','gazebo_gui_window','rsp_base_tf']
        start('controller_50hz',['ros2','run','my_quadruped_bot','quadruped_controller_ros2'])
        spin_until(lambda:data['state'] and data['state'][-1]['state']=='STAND' and len(counts)==12 and data['odom'],90,'50Hz measured-feedback stand not ready')
        require(not invalid,'invalid command frames')
        require(all(node.count_publishers(f'/model/my_quadruped/joint/{n}/cmd_pos')==1 for n in JOINT_NAMES),'joint command authority')
        require(node.count_publishers('/joint_states')==1 and node.count_publishers('/odom')==1,'measurement/odom authority')
        require(data['odom'][-1]=={'frame':'odom','child':'base_footprint'},'odom frame contract')
        spin_until(lambda:buf.can_transform('odom','base_link',Time()),15,'odom -> base link chain missing')
        result['checks']+=['installed_50hz_actual_stand','12_command_topics','one_odom_authority','odom_tf_chain']
        req=SetParameters.Request()
        req.parameters=[Parameter('alpha',value=.2).to_parameter_msg(),Parameter('step_freq',value=1.5).to_parameter_msg()]
        response=service(SetParameters,'/quadruped_controller/set_parameters',req)
        require(response and all(x.successful for x in response.results),'parameter update rejected')
        spin_until(lambda:abs(data['state'][-1]['frequency']-1.5)<1e-9,10,'frequency not applied')
        for gait in ('pace','bound','crawl','trot'):
            req=SetGait.Request();req.gait_name=gait
            reply=service(SetGait,'/set_gait',req)
            require(reply and reply.success,'SetGait request failed '+gait)
            spin_until(lambda:data['state'][-1]['requested_gait']==gait and data['state'][-1]['active_gait']==gait,10,'gait not applied '+gait)
            require(data['state'][-1]['state']=='STAND','non-trot test must remain STAND')
            result['checks'].append('stationary_set_gait_'+gait)
        result['checks'].append('parameter_applied')
        result.update(status='NATIVE_ORIGINAL_GUI_SCOPE_PASS',clock_samples=len(data['clock']),joint_samples=len(data['joint']),
                      state_samples=len(data['state']),cmd_counts=counts,final_state=data['state'][-1],odom=data['odom'][-1])
    except Exception as e:result['status']='FAIL';result['errors'].append(repr(e))
    finally:
        if owned:
            try:
                p=subprocess.run(['gz','service','-s','/server_control','--reqtype','gz.msgs.ServerControl','--reptype','gz.msgs.Boolean','--timeout','5000','--req','stop: true'],capture_output=True,text=True,timeout=8)
                (a.out/'server_stop.txt').write_text(p.stdout+p.stderr)
            except Exception as e:result['errors'].append('server stop diagnostic: '+repr(e))
        for label,proc,f in reversed(owned):
            forced=False
            for sig,seconds in ((signal.SIGINT,12),(signal.SIGTERM,3),(signal.SIGKILL,2)):
                if not alive(proc.pid):break
                if sig!=signal.SIGINT:forced=True
                try:os.killpg(proc.pid,sig)
                except ProcessLookupError:break
                end=time.monotonic()+seconds
                while time.monotonic()<end and alive(proc.pid):proc.poll();time.sleep(.1)
            proc.poll();f.close()
            remaining=alive(proc.pid)
            log=(a.out/(label+'.log')).read_text(errors='replace')
            red=forced or 'process has died' in log or 'Traceback (most recent call last)' in log
            result['cleanup'].append(dict(label=label,rc=proc.returncode,residual=remaining,diagnostic_red=red))
            if remaining:result['status']='FAIL';result['errors'].append('owned group remains '+label)
        node.destroy_node()
        if rclpy.ok():rclpy.shutdown()
        (a.out/'native_gui_receipt.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
        print(json.dumps(result,allow_nan=False))
    return 0 if result['status']=='NATIVE_ORIGINAL_GUI_SCOPE_PASS' else 1
if __name__=='__main__':raise SystemExit(main())
