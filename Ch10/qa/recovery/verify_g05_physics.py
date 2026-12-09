#!/usr/bin/env python3
"""Real Gazebo G05 observation; no command-integrated odom accepted as truth."""
import argparse
import json
import math
import os
from pathlib import Path
import time
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import JointState
from std_msgs.msg import Float64,String
from nav_msgs.msg import Odometry
from tf2_msgs.msg import TFMessage
from ros_gz_interfaces.msg import Contacts
from verify_urdf_kinematics import read_model,fk
from my_quadruped_bot.controller_core import JOINT_NAMES,JOINT_LIMITS

LEGS=('fl','fr','rl','rr')
def stamp(s):return s.sec+s.nanosec/1e9
def qrot(q):
    x,y,z,w=(q.x,q.y,q.z,q.w);norm=math.sqrt(x*x+y*y+z*z+w*w)
    if not math.isfinite(norm) or norm<1e-8:raise ValueError('invalid quaternion')
    x,y,z,w=np.array([x,y,z,w])/norm
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
      [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
      [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def xyz(v):return np.array([v.x,v.y,v.z])
def rpy(R):
    return [math.atan2(R[2,1],R[2,2]),math.asin(float(np.clip(-R[2,0],-1,1))),math.atan2(R[1,0],R[0,0])]
def short(n):return n.replace('::','/').split('/')[-1]
def require(b,s):
    if not b:raise AssertionError(s)

class Observer(Node):
    def __init__(self,mode,chains,raw):
        super().__init__('ch10_g05_observer')
        self.mode=mode;self.chains=chains;self.raw=raw
        self.sim=0.;self.joint=None;self.jtime=None;self.pose=None;self.ptime=None
        self.odom=None;self.otime=None;self.state=None;self.cmd={};self.counts={}
        self.errors=[];self.contacts=[];self.contact_messages=0;self.holds=[]
        self.rows=[];self.start_window=None;self.initial_odom=None;self.last_row=None
        self.subs=[]
        def sub(t,typ,fn,qos=qos_profile_sensor_data):
            self.subs.append(self.create_subscription(typ,t,fn,qos))
        sub('/clock',Clock,lambda m:setattr(self,'sim',stamp(m.clock)))
        sub('/joint_states',JointState,self.on_joint)
        sub('/qa/link_poses',TFMessage,self.on_pose)
        sub('/qa/ground_truth',Odometry,self.on_odom)
        sub('/qa/contacts',Contacts,self.on_contact)
        name='/single_leg_mover/state' if mode=='single' else '/stand_up_node/state'
        sub(name,String,self.on_state,10)
        for n in JOINT_NAMES:
            sub(f'/model/my_quadruped/joint/{n}/cmd_pos',Float64,lambda m,n=n:self.on_cmd(n,m),10)

    def write(self,kind,data):
        self.raw.write(json.dumps(dict(kind=kind,sim=self.sim,data=data),allow_nan=False)+'\n')

    def on_joint(self,m):
        v=dict(zip(m.name,m.position))
        if not all(n in v and math.isfinite(v[n]) for n in JOINT_NAMES):return
        q=[float(v[n]) for n in JOINT_NAMES]
        self.joint=q;self.jtime=stamp(m.header.stamp)
        if self.state is not None and any(not lo-.01<=val<=hi+.01 for i,val in enumerate(q) for lo,hi in [JOINT_LIMITS[i%3]]):
            if 'measured joint limit' not in self.errors:self.errors.append('measured joint limit')
        self.write('joint',dict(stamp=self.jtime,q=q))

    def on_pose(self,m):
        data={}
        for t in m.transforms:
            n=short(t.child_frame_id)
            if n in ('base_link','base_footprint') or any(n in (f'{l}_calf_link',f'{l}_foot') for l in LEGS):
                data[n]=(t.header.frame_id,stamp(t.header.stamp),xyz(t.transform.translation),qrot(t.transform.rotation))
        base=data.get('base_link',data.get('base_footprint'))
        if base is None:return
        if not all(f'{l}_foot' in data or f'{l}_calf_link' in data for l in LEGS):return
        feet={}
        for leg in LEGS:
            actual=data.get(f'{leg}_foot')
            if actual is not None:frame,ts,pos,R=actual
            else:
                frame,ts,pos,R=data[f'{leg}_calf_link']
                pos=pos+R@np.array(self.chains[leg][-1]['xyz'])
            # PosePublisher links share model parent. Never silently treat unknown
            # frames as world/body; reject evidence instead.
            if frame!=base[0] or not frame or abs(ts-base[1])>.02:return
            feet[leg]=(base[3].T@(pos-base[2])).tolist()
        self.pose=feet;self.ptime=base[1]
        self.write('link_pose_body',dict(stamp=self.ptime,parent=base[0],feet=feet))

    def on_odom(self,m):
        p=m.pose.pose;R=qrot(p.orientation)
        self.otime=stamp(m.header.stamp)
        self.odom=dict(p=xyz(p.position).tolist(),rpy=rpy(R),v=xyz(m.twist.twist.linear).tolist(),
            w=xyz(m.twist.twist.angular).tolist())
        if self.initial_odom is None:self.initial_odom=self.odom
        self.write('ground_truth',dict(stamp=self.otime,**self.odom))

    def on_contact(self,m):
        self.contact_messages+=1
        pairs=[]
        for c in m.contacts:
            a=c.collision1.name;b=c.collision2.name
            if 'ground_plane' not in a and 'ground_plane' not in b:continue
            for leg in LEGS:
                if f'{leg}_foot' in a or f'{leg}_foot' in b:
                    pairs.append(leg)
        self.contacts.append((self.sim,sorted(set(pairs))))
        self.write('contacts',dict(feet=sorted(set(pairs))))

    def on_state(self,m):
        self.state=json.loads(m.data)
        self.write('controller_state',self.state)

    def on_cmd(self,n,m):
        val=float(m.data);lo,hi=JOINT_LIMITS[JOINT_NAMES.index(n)%3]
        if not math.isfinite(val) or not lo<=val<=hi:
            if 'invalid command' not in self.errors:self.errors.append('invalid command')
            return
        self.cmd[n]=val;self.counts[n]=self.counts.get(n,0)+1

    def sample(self):
        if self.state is None or self.odom is None or self.joint is None or self.pose is None:return
        if self.ptime is None or self.jtime is None or self.otime is None:return
        if self.ptime<=0 or self.jtime<=0 or abs(self.ptime-self.jtime)>.05 or abs(self.ptime-self.otime)>.10:return
        if self.last_row is not None and self.ptime-self.last_row<.025:return
        self.last_row=self.ptime
        row=dict(t=self.ptime,odom=self.odom,q=self.joint.copy(),feet=self.pose.copy(),
            state=self.state.copy(),cmd=self.cmd.copy())
        for leg in LEGS:
            start=LEGS.index(leg)*3
            row.setdefault('fk_error',{})[leg]=float(np.linalg.norm(
                fk(self.chains[leg],self.joint[start:start+3],body=True)-np.array(self.pose[leg])))
        self.rows.append(row)
        if self.mode=='single':
            t=self.state.get('elapsed',-1);phase=self.state.get('stage')
            if (phase=='HOLD1' and 1.7<=t<2.5) or (phase=='HOLD2' and 4.2<=t<5.):
                self.holds.append(row)
        elif self.state.get('state')=='STAND':
            if self.start_window is None:self.start_window=self.ptime

    def done(self):
        if self.mode=='single':return self.state is not None and self.state.get('stage')=='DONE' and self.state.get('elapsed',0)>=6.5
        return self.start_window is not None and self.rows and self.rows[-1]['t']-self.start_window>=10.

def main():
    p=argparse.ArgumentParser();p.add_argument('--scenario',choices=['single','stand'],required=True)
    p.add_argument('--urdf',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    result=dict(stage='G05',scenario=a.scenario,source_sha=os.environ.get('RUN_SOURCE_SHA'),
                physical_runtime='GAZEBO_GUI' if os.environ.get('CH10_GUI')=='1' else 'GAZEBO_HEADLESS',chapter_accepted=False,errors=[])
    rclpy.init();node=None
    try:
        with (a.out/'raw_observations.jsonl').open('w') as raw:
            node=Observer(a.scenario,read_model(a.urdf),raw)
            deadline=time.monotonic()+85.
            while time.monotonic()<deadline and not node.done():
                rclpy.spin_once(node,timeout_sec=.02);node.sample()
            result.update(samples=len(node.rows),joint_command_counts=node.counts,contact_messages=node.contact_messages,
                observer_errors=node.errors,controller_state=node.state,sim_end=node.sim)
            require(node.done(),'scenario did not complete within bounded wall time')
            require(len(node.rows)>=30,'insufficient synchronized physical poses')
            require(not node.errors,'invalid measured or command state')
            expected=['fr_thigh_joint'] if a.scenario=='single' else list(JOINT_NAMES)
            require(set(node.counts)==set(expected),'wrong actual command topics')
            require(node.count_publishers('/joint_states')==1,'multiple joint-state publishers')
            require(all(node.count_publishers(f'/model/my_quadruped/joint/{n}/cmd_pos')==(1 if n in expected else 0)
                        for n in JOINT_NAMES),'command authority')
            if a.scenario=='single':
                h1=[r for r in node.holds if r['state']['stage']=='HOLD1']
                h2=[r for r in node.holds if r['state']['stage']=='HOLD2']
                require(len(h1)>=5 and len(h2)>=5,'missing steady hold data')
                idx=JOINT_NAMES.index('fr_thigh_joint')
                excursion=abs(np.mean([r['q'][idx] for r in h1])-np.mean([r['q'][idx] for r in h2]))
                track=max(abs(r['q'][idx]-r['cmd']['fr_thigh_joint']) for r in node.holds)
                foot=max(r['fk_error']['fr'] for r in node.holds)
                drift=max(np.linalg.norm(np.asarray(r['odom']['p'])-np.asarray(node.rows[0]['odom']['p'])) for r in node.rows)
                result.update(hold_samples=[len(h1),len(h2)],actual_excursion_rad=float(excursion),
                    max_tracking_error_rad=float(track),max_foot_fk_error_m=float(foot),isolated_base_drift_m=float(drift))
                require(excursion>=.15 and track<=.10 and foot<=.02 and drift<=.02,'single leg tracking/FK/isolation gate')
            else:
                rows=[r for r in node.rows if r['t']>=node.start_window]
                duration=rows[-1]['t']-rows[0]['t']
                heights=[r['odom']['p'][2] for r in rows]
                tilt=math.degrees(max(abs(v) for r in rows for v in r['odom']['rpy'][:2]))
                drift=max(np.linalg.norm(np.asarray(r['odom']['p'][:2])-np.asarray(rows[0]['odom']['p'][:2])) for r in rows)
                counts={leg:sum(leg in feet for t,feet in node.contacts if t>=node.start_window) for leg in LEGS}
                foot_error=max(r['fk_error'][leg] for r in rows for leg in LEGS)
                result.update(stand_window_sim_s=duration,min_base_z_m=min(heights),height_spread_m=max(heights)-min(heights),
                    max_tilt_deg=tilt,max_xy_drift_m=float(drift),contact_counts=counts,max_foot_fk_error_m=foot_error)
                require(duration>=10. and len(rows)>=150,'10 simulated second stand window')
                require(min(heights)>=.12 and max(heights)-min(heights)<=.08 and tilt<=20. and drift<=.20,'stand physical stability')
                require(all(n>=3 for n in counts.values()),'actual four-foot ground contact missing')
                require(foot_error<=.02,'stand actual foot pose vs FK')
            result['status']='G05_'+a.scenario.upper()+'_PHYSICS_SCOPED_PASS'
    except Exception as exc:
        result['status']='FAIL';result['errors'].append(repr(exc))
    finally:
        if node is not None:node.destroy_node()
        if rclpy.ok():rclpy.shutdown()
        (a.out/'physics_receipt.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
        print(json.dumps(result,allow_nan=False))
    return 0 if result['status'].endswith('_PASS') else 1
if __name__=='__main__':raise SystemExit(main())
