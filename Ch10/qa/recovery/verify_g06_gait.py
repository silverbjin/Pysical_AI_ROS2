#!/usr/bin/env python3
"""G06 actual Gazebo gait observation. Reuse G05 native-pose/contact observer."""
import argparse
import json
import math
import os
from pathlib import Path
import time
import numpy as np
import rclpy
from geometry_msgs.msg import Twist
from std_msgs.msg import String
from verify_g05_physics import Observer, LEGS, require
from verify_urdf_kinematics import read_model
from my_quadruped_bot.controller_core import JOINT_NAMES

def rotation(a):
    r,p,y=a
    cr,sr=math.cos(r),math.sin(r);cp,sp=math.cos(p),math.sin(p);cy,sy=math.cos(y),math.sin(y)
    return np.array([[cy*cp,cy*sp*sr-sy*cr,cy*sp*cr+sy*sr],
      [sy*cp,sy*sp*sr+cy*cr,sy*sp*cr-cy*sr],[-sp,cp*sr,cp*cr]])

def foot_height(row,leg):
    return float(row['odom']['p'][2]+(rotation(row['odom']['rpy'])@np.asarray(row['feet'][leg]))[2])

def delta_yaw(a,b):
    d=b-a
    return math.atan2(math.sin(d),math.cos(d))

class GaitObserver(Observer):
    def __init__(self,mode,chains,raw):
        super().__init__('stand',chains,raw)
        self.destroy_subscription(self.subs[5])
        self.mode='gait'
        self.scenario=mode
        name='/trot_gait_preview/state' if mode=='preview' else '/trot_controller/state'
        self.subs[5]=self.create_subscription(String,name,self.on_state,10)
        self.velocity_pub=self.create_publisher(Twist,'/cmd_vel',10)
        self.phase='WAIT_STAND'
        self.phase_start=None
        self.last_send=-1.
        self.stage_rows={}
        self.windows={}
        self.done_flag=False
        self.abort_reason=None

    def transition(self,name):
        if self.phase_start is not None:
            self.windows[self.phase]=[self.phase_start,self.sim]
        self.phase=name;self.phase_start=self.sim
        self.write('scenario_transition',dict(phase=name))

    def send(self,v):
        if self.sim-self.last_send<.05:return
        self.last_send=self.sim
        m=Twist();m.linear.x=float(v[0]);m.linear.y=float(v[1]);m.angular.z=float(v[2])
        self.velocity_pub.publish(m)
        self.write('scenario_cmd_vel',dict(phase=self.phase,velocity=v))

    def advance(self):
        if self.state is None or self.odom is None or self.sim<=0:return
        if self.phase=='WAIT_STAND':
            if self.rows and (self.state.get('state')=='STAND' or
                (self.scenario=='preview' and self.state.get('preview_start_sim_ns') is not None and
                 self.state.get('state')=='LOCOMOTION')):
                self.transition('PREVIEW' if self.scenario=='preview' else 'STAND_PRE')
            return
        p=self.odom['p'];r=self.odom['rpy']
        if p[2]<.12 or max(abs(v) for v in r[:2])>math.radians(20):
            self.abort_reason='physical safety posture gate'
        if self.state.get('fault'):
            self.abort_reason='controller fault: '+self.state['fault']
        if self.abort_reason:
            self.send((0,0,0))
            self.done_flag=True
            return
        elapsed=self.sim-self.phase_start
        if self.phase=='PREVIEW':
            if elapsed>=6.:
                self.transition('DONE');self.done_flag=True
        elif self.phase=='STAND_PRE':
            self.send((0,0,0))
            if elapsed>=2.:self.transition('FORWARD')
        elif self.phase=='FORWARD':
            self.send((.15,0,0))
            if elapsed>=4.:self.transition('ZERO_STOP')
        elif self.phase=='ZERO_STOP':
            self.send((0,0,0))
            if elapsed>=4.:self.transition('YAW')
        elif self.phase=='YAW':
            self.send((0,0,.2))
            if elapsed>=4.:self.transition('EXPIRY_STOP')
        elif self.phase=='EXPIRY_STOP':
            # Intentionally no Twist, including no zero. Test actual expiry.
            if elapsed>=4.:self.transition('DONE');self.done_flag=True

    def sample(self):
        n=len(self.rows)
        super().sample()
        if len(self.rows)>n:
            row=self.rows[-1];row['scenario_phase']=self.phase
            self.stage_rows.setdefault(self.phase,[]).append(row)
            self.write('joined_sample',row)

    def finish(self,result):
        result.update(samples=len(self.rows),stage_windows=self.windows,
            command_counts=self.counts,contact_messages=self.contact_messages,
            observer_errors=self.errors,final_state=self.state,abort_reason=self.abort_reason)
        require(self.done_flag,'scenario did not finish before wall timeout')
        require(not self.abort_reason,self.abort_reason)
        require(not self.errors,'invalid command or measured joint')
        require(set(self.counts)==set(JOINT_NAMES),'12 joint commands missing')
        require(self.count_publishers('/joint_states')==1,'joint state authority')
        require(all(self.count_publishers(f'/model/my_quadruped/joint/{n}/cmd_pos')==1 for n in JOINT_NAMES),'joint command authority')
        active=[row for row in self.rows if row['scenario_phase'] not in ('WAIT_STAND','DONE')]
        require(len(active)>=100,'insufficient synchronized actual data')
        result['min_base_z_m']=min(row['odom']['p'][2] for row in active)
        result['max_tilt_deg']=math.degrees(max(abs(v) for row in active for v in row['odom']['rpy'][:2]))
        result['max_foot_fk_error_m']=max(e for row in active for e in row['fk_error'].values())
        require(result['min_base_z_m']>=.12 and result['max_tilt_deg']<=20.,'posture limits')
        require(result['max_foot_fk_error_m']<=.02,'actual pose/FK agreement')
        if self.scenario=='preview':
            rows=self.stage_rows.get('PREVIEW',[])
            moving=[row for row in rows if row['state'].get('state')=='LOCOMOTION' and row['state'].get('amplitude',0)>=.95]
            require(len(moving)>=25,'no fully active stationary trot')
            # A STAND state can be shorter than the status publication period.
            # Use the last actual pre-preview samples as the standing reference.
            prior=self.stage_rows.get('WAIT_STAND',[])
            reference=prior[-5:] if len(prior)>=5 else rows[:min(5,len(rows))]
            baseline={leg:float(np.median([foot_height(row,leg) for row in reference])) for leg in LEGS}
            # Foot lift above the measured initial standing sole-centre height.
            pairs=(('fl','rr'),('fr','rl'))
            switches=[];peaks={leg:0. for leg in LEGS}
            for row in moving:
                t=row['t']; near=[feet for ct,feet in self.contacts if abs(ct-t)<=.025]
                if not near:continue
                supported=set().union(*map(set,near))
                h={leg:foot_height(row,leg)-baseline[leg] for leg in LEGS}
                for leg in LEGS:peaks[leg]=max(peaks[leg],h[leg])
                for i,pair in enumerate(pairs):
                    if all(h[leg]>=.02 and leg not in supported for leg in pair) and all(leg in supported for leg in pairs[1-i]):
                        if not switches or switches[-1][1]!=i:switches.append((t,i))
            drift=np.asarray(rows[-1]['odom']['p'][:2])-np.asarray(rows[0]['odom']['p'][:2])
            result['stationary_trot']=dict(active_window_s=moving[-1]['t']-moving[0]['t'],lift_m=peaks,
                actual_xy_displacement_m=drift.tolist(),actual_xy_drift_m=float(np.linalg.norm(drift)),
                diagonal_switches=switches,baseline_foot_center_z_m=baseline)
            require(len(switches)>=4 and moving[-1]['t']-moving[0]['t']>=1.,'two actual diagonal cycles not demonstrated')
            require(self.state.get('state')=='STAND','preview did not recover to stand')
        else:
            for name in ('FORWARD','YAW','ZERO_STOP','EXPIRY_STOP'):
                rows=self.stage_rows.get(name,[])
                require(len(rows)>=50,'insufficient '+name+' samples')
                require(rows[-1]['t']-rows[0]['t']>=3.8,'short '+name+' window')
                first,last=rows[0],rows[-1]
                p0=np.asarray(first['odom']['p']);p1=np.asarray(last['odom']['p'])
                yaw0=first['odom']['rpy'][2];dyaw=delta_yaw(yaw0,last['odom']['rpy'][2])
                signed=float(np.dot(p1[:2]-p0[:2],[math.cos(yaw0),math.sin(yaw0)]))
                tail=[row for row in rows if row['t']>=last['t']-2.]
                v=max(math.hypot(*row['odom']['v'][:2]) for row in tail)
                w=max(abs(row['odom']['w'][2]) for row in tail)
                support={leg:sum(leg in feet for t,feet in self.contacts if tail[0]['t']<=t<=tail[-1]['t']) for leg in LEGS}
                result[name]=dict(samples=len(rows),duration=last['t']-first['t'],signed_forward_m=signed,
                    yaw_rad=dyaw,tail_speed_m_s=v,tail_yaw_rate_rad_s=w,tail_support_counts=support,
                    final_state=last['state'])
            for name in ('FORWARD','YAW'):
                require(any(row['state'].get('state')=='LOCOMOTION' for row in self.stage_rows[name]),name+' no active locomotion')
            require(result['FORWARD']['signed_forward_m']>=.05,'forward displacement gate')
            require(result['YAW']['yaw_rad']>=.10,'yaw displacement gate')
            for name in ('ZERO_STOP','EXPIRY_STOP'):
                row=result[name]
                require(row['tail_speed_m_s']<=.05 and row['tail_yaw_rate_rad_s']<=.10,name+' actual stop velocity')
                require(all(v>=3 for v in row['tail_support_counts'].values()),name+' ground support')
                require(row['final_state'].get('state')=='STAND',name+' FSM stop')
            require(not result['EXPIRY_STOP']['final_state'].get('command_fresh'),'command did not expire')
        result['status']='G06_'+self.scenario.upper()+'_PHYSICS_SCOPED_PASS'

def main():
    p=argparse.ArgumentParser();p.add_argument('--scenario',choices=['preview','mission'],required=True)
    p.add_argument('--urdf',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    result=dict(stage='G06',scenario=a.scenario,source_sha=os.environ.get('RUN_SOURCE_SHA'),
                physical_runtime='GAZEBO_GUI' if os.environ.get('CH10_GUI')=='1' else 'GAZEBO_HEADLESS',chapter_accepted=False,errors=[])
    rclpy.init();node=None
    try:
        with (a.out/'raw_observations.jsonl').open('w') as raw:
            node=GaitObserver(a.scenario,read_model(a.urdf),raw)
            deadline=time.monotonic()+110.
            while time.monotonic()<deadline and not node.done_flag:
                rclpy.spin_once(node,timeout_sec=.005);node.sample();node.advance()
            node.finish(result)
    except Exception as e:
        result['status']='FAIL';result['errors'].append(repr(e))
    finally:
        if node is not None:node.destroy_node()
        if rclpy.ok():rclpy.shutdown()
        (a.out/'physics_receipt.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
        print(json.dumps(result,allow_nan=False))
    return 0 if result['status'].endswith('_PASS') else 1
if __name__=='__main__':raise SystemExit(main())
