#!/usr/bin/env python3
"""Independent standing disturbance, actual native Gazebo world-control + transport receipt.

The receipt is simulator force-command evidence, not a force sensor measurement.
"""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import time
import numpy as np
import rclpy
from verify_g05_physics import Observer, LEGS, require
from verify_urdf_kinematics import read_model
from my_quadruped_bot.controller_core import JOINT_NAMES

WORLD='/world/my_empty_world'
ENTITY='name: "my_quadruped" type: MODEL'
def main():
    p=argparse.ArgumentParser();p.add_argument('--scenario',choices=['force10','force50'],required=True)
    p.add_argument('--urdf',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    force=int(a.scenario[5:])
    result=dict(stage='G06',scenario=a.scenario,source_sha=os.environ.get('RUN_SOURCE_SHA'),
                requested_force_N=[0,force,0],torque_Nm=[0,0,0],requested_duration_sim_s=.2,
                target='my_quadruped canonical body link',force_sensor_measurement=False,
                physical_runtime='GAZEBO_GUI' if os.environ.get('CH10_GUI')=='1' else 'GAZEBO_HEADLESS',chapter_accepted=False,errors=[],transport=[])
    rclpy.init();node=None;monitor=None;monitor_file=None;needs_clear=False
    try:
        with (a.out/'raw_observations.jsonl').open('w') as raw:
            node=Observer('stand',read_model(a.urdf),raw)
            n=0
            def spin():
                nonlocal n
                rclpy.spin_once(node,timeout_sec=.005)
                node.sample()
                if len(node.rows)>n:
                    node.write('joined_sample',node.rows[-1]);n=len(node.rows)
            def wait_for(predicate,seconds,label):
                end=time.monotonic()+seconds
                while time.monotonic()<end:
                    spin()
                    if predicate():return
                raise AssertionError(label)
            def native(args,label,timeout=8):
                start=node.sim
                proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
                end=time.monotonic()+timeout
                while proc.poll() is None and time.monotonic()<end:spin()
                if proc.poll() is None:proc.kill()
                output=proc.communicate(timeout=2)[0]
                (a.out/(label+'.txt')).write_text(output)
                rec=dict(label=label,argv=args,rc=proc.returncode,sim_before=start,sim_after=node.sim,output=output)
                result['transport'].append(rec);node.write('native_operation',rec)
                require(proc.returncode==0,label+' transport exit failure')
                return output
            def control(req,label):
                s=native(['gz','service','-s',WORLD+'/control','--reqtype','gz.msgs.WorldControl',
                          '--reptype','gz.msgs.Boolean','--timeout','5000','--req',req],label)
                require('data: true' in s,label+' no world-control ACK')
            def publish(topic,typ,msg,label):
                native(['gz','topic','-t',WORLD+topic,'-m',typ,'-p',msg],label)
            def fall(row):
                return row['odom']['p'][2]<.12 or max(abs(x) for x in row['odom']['rpy'][:2])>math.radians(20)
            wait_for(lambda:node.start_window is not None and node.rows and node.rows[-1]['t']-node.start_window>=2.,65,'actual stand not ready')
            before=node.rows[-1];require(not fall(before),'invalid pre-force posture')
            require(node.count_publishers('/joint_states')==1 and set(node.counts)==set(JOINT_NAMES),'measured/command authority')
            require(all(node.count_publishers(f'/model/my_quadruped/joint/{n}/cmd_pos')==1 for n in JOINT_NAMES),'joint command authority')
            topics=native(['gz','topic','-l'],'native_topics')
            for suffix in ('/wrench/persistent','/wrench/clear'):
                info=native(['gz','topic','-i','-t',WORLD+suffix],suffix.split('/')[-1]+'_info')
                require('Subscribers' in info or 'subscribers' in info,'force topic subscriber info missing')
            # Pause before arming and use exact 200 native physics steps of 1 ms.
            control('pause: true','pause_ack')
            last=node.sim;stable_since=time.monotonic()
            def stable():
                nonlocal last,stable_since
                if node.sim!=last:last=node.sim;stable_since=time.monotonic()
                return time.monotonic()-stable_since>=.2
            wait_for(stable,3.,'clock did not pause')
            t0=node.sim
            before=node.rows[-1]
            monitor_file=(a.out/'persistent_wire.txt').open('w')
            monitor=subprocess.Popen(['gz','topic','-e','-t',WORLD+'/wrench/persistent','-n','1'],stdout=monitor_file,stderr=subprocess.STDOUT)
            # Transport discovery is asynchronous (native topic info itself
            # took ~2 wall seconds in the first CI). Do not publish until BOTH
            # the ApplyLinkWrench system and independent monitor are visible.
            for attempt in range(3):
                info=native(['gz','topic','-i','-t',WORLD+'/wrench/persistent'],
                            f'persistent_monitor_ready_{attempt}')
                endpoints=[line.strip() for line in info.splitlines()
                           if line.strip().startswith('tcp://')]
                # gz topic -e is a generic protobuf subscriber, not a typed
                # EntityWrench subscription. R02 actual topic-info confirms both.
                typed={line.split(',')[0] for line in endpoints if 'gz.msgs.EntityWrench' in line}
                generic={line.split(',')[0] for line in endpoints if 'google.protobuf.Message' in line}
                if typed and generic and len(typed|generic)>=2:break
                require(monitor.poll() is None,'native force monitor exited during discovery')
            else:raise AssertionError('native force monitor subscription not discovered')
            require(monitor.poll() is None,'native force monitor did not start')
            needs_clear=True
            publish('/wrench/persistent','gz.msgs.EntityWrench',
                'entity: {'+ENTITY+'} wrench: {force: {x: 0 y: '+str(force)+' z: 0} torque: {x: 0 y: 0 z: 0}}','force_publish')
            wait_for(lambda:monitor.poll() is not None,8.,'native force message not independently observed')
            monitor_file.close();monitor_file=None
            wire=(a.out/'persistent_wire.txt').read_text()
            require(monitor.returncode==0 and 'my_quadruped' in wire and ('y: '+str(force)) in wire,'wire force evidence mismatch')
            require(abs(node.sim-t0)<=.002,'clock moved before force stepping')
            control('pause: true multi_step: 200','force_steps_ack')
            wait_for(lambda:node.sim>=t0+.198,8.,'force step clock not observed')
            last=node.sim;stable_since=time.monotonic()
            wait_for(stable,4.,'clock did not settle after force steps')
            t1=node.sim
            require(abs(t1-t0-.2)<=.002,'force duration differs from 200 native 1ms steps')
            publish('/wrench/clear','gz.msgs.Entity',ENTITY,'clear_publish')
            needs_clear=False
            result.update(force_start_sim=t0,force_end_sim=t1,observed_duration_sim_s=t1-t0,
                          independent_native_wire=True,native_world_step_ack=True,force_cleared=True)
            # Capture actual response within the bounded impulse. If fallen, keep
            # world paused and allow runner to destroy this isolated model.
            impulse=[row for row in node.rows if t0-.034<=row['t']<=t1+.002]
            require(len(impulse)>=3,'insufficient synchronized actual response during force')
            fell=any(fall(row) for row in impulse)
            post=[]
            if not fell:
                control('pause: false','resume_ack')
                end=time.monotonic()+15.
                while time.monotonic()<end and node.sim<t1+3.:
                    spin()
                    if node.rows and node.rows[-1]['t']>t1 and fall(node.rows[-1]):
                        fell=True;control('pause: true','fall_pause_ack');break
                post=[row for row in node.rows if row['t']>t1]
                require(fell or (post and post[-1]['t']-t1>=2.9),'post force observation incomplete')
            obs=impulse+post
            require(not node.errors,'joint state/command limit violation')
            result.update(samples=len(obs),impulse_samples=len(impulse),post_samples=len(post),
                min_base_z_m=min(x['odom']['p'][2] for x in obs),
                max_tilt_deg=math.degrees(max(abs(v) for x in obs for v in x['odom']['rpy'][:2])),
                max_lateral_displacement_m=max(abs(x['odom']['p'][1]-before['odom']['p'][1]) for x in obs),
                peak_lateral_speed_m_s=max(abs(x['odom']['v'][1]) for x in obs),
                contact_counts={leg:sum(leg in feet for t,feet in node.contacts if t>=t0) for leg in LEGS},
                fell_or_posture_abort=fell,final_state=node.state,robustness_claim=False,
                outcome='POSTURE_ABORT_RESET_REQUIRED' if fell else 'NO_POSTURE_ABORT_IN_OBSERVED_WINDOW')
            result['status']='G06_FORCE_EXPERIMENT_SCOPED_PASS'
    except Exception as e:
        result['status']='FAIL';result['errors'].append(repr(e))
    finally:
        if monitor is not None and monitor.poll() is None:
            monitor.terminate()
            try:monitor.wait(timeout=2)
            except subprocess.TimeoutExpired:monitor.kill();monitor.wait()
        if monitor_file is not None:monitor_file.close()
        if needs_clear:
            try:
                subprocess.run(['gz','topic','-t',WORLD+'/wrench/clear','-m','gz.msgs.Entity','-p',ENTITY],timeout=5,check=True)
            except Exception as e:result['errors'].append('clear cleanup: '+repr(e))
        if node is not None:node.destroy_node()
        if rclpy.ok():rclpy.shutdown()
        (a.out/'physics_receipt.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
        print(json.dumps(result,allow_nan=False))
    return 0 if result['status'].endswith('_PASS') else 1
if __name__=='__main__':raise SystemExit(main())
