"""Owned isolated Gazebo sensor experiment; actual bridge and clean stop."""
import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from uuid import uuid4
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Ch16/python'))
from g04_worlds import prepare
from experiment_runner import graph
from g04_observe import observe,write

def require(ok,why):
    if not ok:raise RuntimeError(why)

def main():
    p=argparse.ArgumentParser();p.add_argument('kind',choices=['light','imu'])
    p.add_argument('scale',type=float);p.add_argument('domain',type=int);p.add_argument('out',type=Path);a=p.parse_args()
    if not 1<=a.domain<=232 or os.environ.get('CH16_ISOLATED_DDS')!='1' or not a.out.is_absolute():return 2
    d=a.out;d.mkdir(parents=True,exist_ok=False)
    os.environ.update(ROS_DOMAIN_ID=str(a.domain),ROS_AUTOMATIC_DISCOVERY_RANGE='LOCALHOST',
                      GZ_IP='127.0.0.1',GZ_PARTITION='ch16_'+uuid4().hex,ROS_LOG_DIR=str(d/'ros-logs'),
                      QT_QPA_PLATFORM='offscreen',EGL_PLATFORM='surfaceless',LIBGL_ALWAYS_SOFTWARE='1')
    for key in ('ROS_LOCALHOST_ONLY','ROS_STATIC_PEERS','ROS_DISCOVERY_SERVER','RMW_IMPLEMENTATION',
                'CYCLONEDDS_URI','DISPLAY','FASTRTPS_DEFAULT_PROFILES_FILE','FASTDDS_DEFAULT_PROFILES_FILE'):
        os.environ.pop(key,None)
    source=os.environ['CH16_SOURCE_SHA'];children=[];exits=[];err=None;stage='preflight';capture=None
    manifest=dict(run_id=d.name,source_sha=source,profile='GZ_LIGHT' if a.kind=='light' else 'GZ_IMU',
                  scale=a.scale,domain=a.domain,seed=42,seed_scope='plan only; no bitwise engine RNG claim',
                  evidence_kind='ACTUAL_GAZEBO_BRIDGED_SENSOR',full_mission_success=False)
    write(d/'run_manifest.json',manifest)
    def spawn(name,args):
        log=(d/(name+'.log')).open('xb')
        proc=subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        ident=Path(f'/proc/{proc.pid}/stat').read_text().rsplit(')',1)[1].split()[19]
        children.append((name,proc,log,ident));return proc
    def run(args,seconds=10):
        return subprocess.run(args,capture_output=True,text=True,timeout=seconds)
    try:
        pre=graph();write(d/'graph_pre.json',pre);require(not any(pre),'domain not empty')
        stage='sdf';derived=prepare(a.kind,a.scale,d/'derived.sdf');write(d/'derived_receipt.json',derived)
        v=run(['gz','sdf','-k',str(d/'derived.sdf')],20)
        (d/'sdf-check.log').write_text(v.stdout+v.stderr);require(v.returncode==0,'gz sdf validation failed')
        stage='gazebo'
        args=['gz','sim','-s','-r','-v','4']
        if a.kind=='light':args.append('--headless-rendering')
        g=spawn('gazebo',args+[str(d/'derived.sdf')])
        wanted={'/ch15/cube/rgbd/image':'gz.msgs.Image','/ch15/cube/rgbd/depth_image':'gz.msgs.Image',
                '/ch15/cube/rgbd/camera_info':'gz.msgs.CameraInfo'} if a.kind=='light' else {'/ch16/imu_gz':'gz.msgs.IMU'}
        deadline=time.monotonic()+55;listed=set()
        while time.monotonic()<deadline and g.poll() is None:
            q=run(['gz','topic','-l'],5);listed=set(q.stdout.splitlines())
            if set(wanted)<=listed:break
            time.sleep(.5)
        require(set(wanted)<=listed and g.poll() is None,'Gazebo sensor topics missing')
        types={}
        for topic,typ in wanted.items():
            q=run(['gz','topic','-i','-t',topic],8)
            require(q.returncode==0 and typ in q.stdout,'Gazebo topic type mismatch: '+topic)
            types[topic]=typ
        write(d/'gz_topics.json',types)
        stage='bridge'
        q=run(['ros2','pkg','prefix','ros_gz_bridge']);require(q.returncode==0,'bridge package missing')
        exe=Path(q.stdout.strip())/'lib/ros_gz_bridge/parameter_bridge';require(exe.is_file(),'bridge executable')
        bridge=[str(exe),'/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock']
        if a.kind=='light':
            bridge+=['/ch15/cube/rgbd/image@sensor_msgs/msg/Image[gz.msgs.Image',
                      '/ch15/cube/rgbd/depth_image@sensor_msgs/msg/Image[gz.msgs.Image',
                      '/ch15/cube/rgbd/camera_info@sensor_msgs/msg/CameraInfo[gz.msgs.CameraInfo',
                      '--ros-args','-p','override_frame_id:=camera_optical',
                      '-r','/ch15/cube/rgbd/image:=/camera/image_raw',
                      '-r','/ch15/cube/rgbd/depth_image:=/camera/depth/image_raw',
                      '-r','/ch15/cube/rgbd/camera_info:=/camera/camera_info']
        else:bridge+=['/ch16/imu_gz@sensor_msgs/msg/Imu[gz.msgs.IMU','--ros-args','-r','/ch16/imu_gz:=/ch16/imu']
        b=spawn('bridge',bridge)
        stage='capture';capture=observe(a.kind,d);require(g.poll() is None and b.poll() is None,'early child exit')
        stage='complete'
    except BaseException as exc:err=repr(exc)[:500]
    finally:
        for name,proc,log,ident in reversed(children):
            forced=False;server_stop=None
            if proc.poll() is None:
                try:
                    if name=='gazebo':
                        s=run(['gz','service','-s','/server_control','--reqtype','gz.msgs.ServerControl',
                               '--reptype','gz.msgs.Boolean','--timeout','1500','--req','stop: true'],5)
                        (d/'server-stop.log').write_text(s.stdout+s.stderr)
                        server_stop=s.returncode==0 and 'true' in s.stdout.lower()
                        if not server_stop:os.killpg(proc.pid,signal.SIGINT)
                    else:os.killpg(proc.pid,signal.SIGINT)
                except (OSError,subprocess.SubprocessError):server_stop=False if name=='gazebo' else None
                try:proc.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    forced=True
                    for sig,wait in ((signal.SIGTERM,10),(signal.SIGKILL,5)):
                        try:os.killpg(proc.pid,sig)
                        except ProcessLookupError:pass
                        try:proc.wait(timeout=wait);break
                        except subprocess.TimeoutExpired:pass
            log.close()
            exits.append(dict(name=name,pid=proc.pid,start_identity=ident,exit_code=proc.poll(),
                              forced=forced,server_stop=server_stop))
        write(d/'process_result.json',exits)
        try:post=graph();write(d/'graph_post.json',post)
        except BaseException as exc:post=None;err=err or repr(exc)
        clean=len(exits)==2 and all(x['exit_code']==0 and not x['forced'] for x in exits) and post is not None and not any(post)
        result=dict(verdict='PASS' if not err and stage=='complete' and clean else 'FAIL',
                    stage=stage,reason=err,scope=manifest['profile'],source_sha=source,scale=a.scale,
                    capture=capture,clean=clean,full_mission_success=False)
        write(d/'result.json',result);print(json.dumps(result),flush=True)
        if result['verdict']!='PASS' and os.environ.get('CI')=='true':
            for name in ('gazebo','bridge'):
                f=d/(name+'.log')
                if f.exists():print(name,f.read_text(errors='replace')[-6000:],flush=True)
    return 0 if result['verdict']=='PASS' else 1
if __name__=='__main__':sys.exit(main())
