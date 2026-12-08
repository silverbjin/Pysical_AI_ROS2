#!/usr/bin/env bash
set -Eeuo pipefail
PIN=dc46aff214e5be5da7d1d8585a1ef0a25368b987
work=$(mktemp -d "$HOME/book-w04-fix.XXXXXXXX")
export LC_ALL=C GIT_TERMINAL_PROMPT=0 PYTHONDONTWRITEBYTECODE=1
unset AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH PYTHONPATH LD_LIBRARY_PATH ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION ROS_LOCALHOST_ONLY ROS_STATIC_PEERS
set +u; source /opt/ros/jazzy/setup.bash; set -u
[[ -n "${DISPLAY:-}" ]]
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST ROS_DOMAIN_ID=$((90+RANDOM%12))
uploads=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
[[ "$(basename "$uploads")" == uploads && -d "$uploads/../workspace" ]]
out=$(mktemp -d "$uploads/../workspace/book_wsl2_reproducibility/evidence/w04-fix.XXXXXXXX")
echo "WORK=$work EVIDENCE=$out PIN=$PIN DOMAIN=$ROS_DOMAIN_ID"
finish(){ rc=$?; trap - EXIT; set +e; (cd "$out" && find . -maxdepth 1 -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 -r sha256sum > SHA256SUMS); cat "$out/SHA256SUMS"; echo "W04_TARGETED_RC=$rc"; exit "$rc"; }
trap finish EXIT
trap 'exit 130' INT TERM
active(){ ps -eo comm= | awk 'tolower($0) ~ /gazebo|^gz$|gz-sim|rviz|turtlesim|mujoco|move_group|nav2|slam_toolbox/ {print}'; }
active > "$out/active_before.txt"; [[ ! -s "$out/active_before.txt" ]]
timeout 15s ros2 node list --no-daemon > "$out/graph_before.txt" 2>&1; [[ ! -s "$out/graph_before.txt" ]]
export BOOK_W04_ROOT="$work/repo"
rc=0
mkdir "$work/repo"; cd "$work/repo"; git init -q; git remote add origin https://github.com/silverbjin/Pysical_AI_ROS2.git
git sparse-checkout init --cone
git sparse-checkout set Ch07/ros2_ws/src/vision_basics ci
timeout -k 5s 90s git -c credential.helper= fetch --depth=1 --filter=blob:none origin "$PIN" > "$out/fetch.log" 2>&1
timeout -k 5s 90s git -c credential.helper= checkout --detach FETCH_HEAD >> "$out/fetch.log" 2>&1
[[ "$(git rev-parse HEAD)" == "$PIN" && -z "$(git status --porcelain)" ]]
export RUN_SOURCE_SHA="$PIN" CMAKE_BUILD_PARALLEL_LEVEL=2 MAKEFLAGS=-j2
mkdir -p "$work/Ch07/src"
cp -a "$work/repo/Ch07/ros2_ws/src/vision_basics" "$work/Ch07/src/"
cd "$work/Ch07"
timeout -k 8s 110s colcon build --symlink-install --executor sequential --packages-select vision_basics > "$out/build.log" 2>&1
echo BUILD_PASS
cat > "$out/probe.py" <<'PY'
import os, sys, time, signal, subprocess, pathlib, json, math, traceback, re
import rclpy
from std_msgs.msg import String
from rclpy.qos import QoSProfile, ReliabilityPolicy
from example_interfaces.srv import AddTwoInts
from turtlesim.msg import Pose
from turtlesim.srv import Spawn, Kill
from geometry_msgs.msg import Twist
from sensor_msgs.msg import JointState
from rosgraph_msgs.msg import Clock
from tf2_msgs.msg import TFMessage
from rclpy.qos import DurabilityPolicy
from tf2_ros import Buffer, TransformListener
from std_msgs.msg import Float64
from trajectory_msgs.msg import JointTrajectory
from controller_manager_msgs.srv import ListControllers

out=pathlib.Path(sys.argv[1]); mode=sys.argv[2]
rclpy.init()
node=rclpy.create_node('book_w04_probe')
owned=[]; results={}; cleanup=[]; subscriptions=[]
def ensure(test,msg):
    if not test: raise RuntimeError(msg)
def spin_for(seconds):
    end=time.monotonic()+seconds
    while time.monotonic()<end: rclpy.spin_once(node,timeout_sec=.1)
def wait_for(pred, seconds=15):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        if pred(): return
        rclpy.spin_once(node,timeout_sec=.1)
    ensure(pred(),'readiness timeout')
def run_case(name,fn):
    begin=len(owned); result={'status':'PASS'}
    try:
        result['metrics']=fn()
    except Exception as e:
        result={'status':'FAIL','error':str(e)}
        traceback.print_exc()
    finally:
        for p,fp,path in reversed(owned[begin:]):
            stop(p,fp,path)
        del owned[begin:]
        for sub in subscriptions[:]: node.destroy_subscription(sub)
        subscriptions.clear()
    results[name]=result
    print(name,json.dumps(result,ensure_ascii=True),flush=True)
    # Fail closed on residual group, not on a source exit error.
    ensure(not any(c['residual'] for c in cleanup),'owned process group residual')
def start(name,*args):
    path=out/(mode+'_'+name+'.log'); fp=path.open('wb')
    try: p=subprocess.Popen(args,stdout=fp,stderr=subprocess.STDOUT,start_new_session=True)
    except BaseException: fp.close(); raise
    owned.append((p,fp,path)); return p,path
def group_alive(pid):
    try: os.killpg(pid,0); return True
    except ProcessLookupError: return False
def stop(p,fp,path):
    forced=False
    if group_alive(p.pid):
        for sig,limit in [(signal.SIGINT,18 if len(p.args)>1 and p.args[1]=='launch' else 5),(signal.SIGTERM,3),(signal.SIGKILL,2)]:
            if not group_alive(p.pid): break
            if sig!=signal.SIGINT: forced=True
            try:
                if sig==signal.SIGINT and len(p.args)>1 and p.args[1]=='launch': p.send_signal(sig)
                else: os.killpg(p.pid,sig)
            except ProcessLookupError: break
            end=time.monotonic()+limit
            while time.monotonic()<end:
                p.poll()
                if not group_alive(p.pid): break
                time.sleep(.1)
    rc=p.poll(); fp.close()
    text=path.read_text(errors='replace')
    c={'file':path.name,'rc':rc,'forced':forced,'residual':group_alive(p.pid),'traceback':('Traceback (most recent call last)' in text),'launch_child_red':bool(re.search(r'process has died|failed to terminate .*SIGINT.*escalating',text))}
    cleanup.append(c); print('CLEANUP',json.dumps(c),flush=True)
def log(path): return path.read_text(errors='replace')
def recv(typ,topic,qos=10):
    values=[]
    sub=node.create_subscription(typ,topic,lambda msg:values.append(msg),qos)
    subscriptions.append(sub); return values
def call(typ,name,req,seconds=12):
    c=node.create_client(typ,name)
    try:
        ensure(c.wait_for_service(timeout_sec=seconds),'service unavailable '+name)
        f=c.call_async(req); wait_for(f.done,seconds)
        return f.result()
    finally: node.destroy_client(c)

def window(name,pattern):
    p=subprocess.run(['xwininfo','-root','-tree'],capture_output=True,text=True,timeout=10)
    (out/(name+'_windows.txt')).write_text(p.stdout+p.stderr)
    ensure(p.returncode==0 and re.search(pattern,p.stdout,re.I),'GUI window missing '+name)

from sensor_msgs.msg import Image,CameraInfo
root=pathlib.Path(os.environ['BOOK_W04_ROOT'])
def existing(name,file,envkey,seconds):
    receipt=out/(name+'_receipt.json')
    os.environ[envkey]=str(receipt)
    p,l=start(name,'/usr/bin/python3',str(root/file))
    wait_for(lambda:p.poll() is not None,seconds)
    ensure(p.returncode==0,name+' existing witness exit '+str(p.returncode))
    ensure(receipt.is_file(),name+' receipt missing')
    data=json.loads(receipt.read_text()); print(name+'_RECEIPT',json.dumps(data),flush=True)
    return data
def moveit_case():
    start('launch','ros2','launch','my_robot_moveit_config','Gazebo_moveit.launch.py','use_sim_time:=true')
    clk=recv(Clock,'/clock',QoSProfile(depth=10,reliability=ReliabilityPolicy.BEST_EFFORT))
    js=recv(JointState,'/joint_states',QoSProfile(depth=20,reliability=ReliabilityPolicy.BEST_EFFORT))
    c=node.create_client(ListControllers,'/controller_manager/list_controllers')
    try:
        ensure(c.wait_for_service(timeout_sec=50),'controller manager unavailable')
        end=time.monotonic()+65
        states={}
        while time.monotonic()<end:
            f=c.call_async(ListControllers.Request()); wait_for(f.done,10)
            states={a.name:a.state for a in f.result().controller}
            if states.get('arm_group_controller')=='active' and states.get('joint_state_broadcaster')=='active':break
            spin_for(.5)
        ensure(states.get('arm_group_controller')=='active' and states.get('joint_state_broadcaster')=='active','controllers not active')
    finally:node.destroy_client(c)
    wait_for(lambda:len(clk)>=5 and len(js)>=5,25)
    p=subprocess.run(['ros2','control','list_hardware_components','-c','/controller_manager'],capture_output=True,text=True,timeout=15)
    (out/'hardware.txt').write_text(p.stdout+p.stderr)
    ensure(p.returncode==0 and 'GazeboSimSystem' in p.stdout and 'FakeSystem' not in p.stdout,'not actual Gazebo hardware')
    p=subprocess.run(['ros2','action','list','-t'],capture_output=True,text=True,timeout=15)
    (out/'actions.txt').write_text(p.stdout+p.stderr)
    ensure('/arm_group_controller/follow_joint_trajectory [control_msgs/action/FollowJointTrajectory]' in p.stdout,'action unavailable')
    window('moveit_gazebo','gazebo');window('moveit_rviz','rviz')
    os.environ['CH06_66_GAZEBO_VERIFIED']='1'
    d=existing('ompl','ci/ch06_66_moveit_gazebo_probe.py','CH06_66_MOVEIT_RECEIPT',140)
    ensure(d['planning']=='PASS' and d['execution']=='SUCCEEDED' and d['joint_goal']=='PASS','OMPL result')
    ensure(len(d['per_joint_error_rad'])==5 and all(math.isfinite(v) and v<=.06 for v in d['per_joint_error_rad'].values()),'joint error')
    return {'controllers':states,'actual_gui_windows':True,'max_joint_error_rad':d['max_joint_error_rad'],'moveitpy_destructor':d['moveitpy_destructor']}
def camera_case():
    start('camera_launch','ros2','launch','vision_basics','gazebo_camera.launch.py')
    sensor=QoSProfile(depth=10,reliability=ReliabilityPolicy.BEST_EFFORT)
    rgb=[];info=[];tf=[]
    subs=[node.create_subscription(Image,'/camera/image_raw',lambda m:rgb.append((m.width,m.height,m.encoding,len(m.data),m.header.frame_id,m.header.stamp.sec*1000000000+m.header.stamp.nanosec)),sensor),
    node.create_subscription(CameraInfo,'/camera/camera_info',lambda m:info.append((m.width,m.height,m.k[0],m.k[4],m.header.frame_id)),sensor),
    node.create_subscription(TFMessage,'/tf_static',lambda m:tf.extend((t.header.frame_id,t.child_frame_id) for t in m.transforms),QoSProfile(depth=10,durability=DurabilityPolicy.TRANSIENT_LOCAL))]
    try:
        wait_for(lambda:len({v[-1] for v in rgb})>=3 and len(info)>=3 and ('camera_link','camera_optical_frame') in tf,50)
        window('camera_gazebo','gazebo');window('camera_rviz','rviz')
        ensure(all(v[:2]==(640,480) and v[2] in ('rgb8','bgr8') and v[3]==921600 and v[4]=='camera_optical_frame' and v[5]>0 for v in rgb),'RGB contract')
        ensure(all(v[:2]==(640,480) and all(math.isfinite(x) and x>0 for x in v[2:4]) and v[4]=='camera_optical_frame' for v in info),'CameraInfo contract')
        return {'rgb_count':len(rgb),'info_count':len(info),'rgb_first':rgb[0],'info_first':info[0],'optical_tf':True,'actual_gui_windows':True,'depth_cloud_scope':'historical optical fixture reused; no whole alignment claim'}
    finally:
        (out/'camera_samples.json').write_text(json.dumps({'rgb':rgb,'info':info,'tf':tf}))
        for sub in subs:node.destroy_subscription(sub)
def cv():
    start('vision_processor','ros2','run','vision_basics','vision_processor','--ros-args','-p','show_gui:=false')
    d=existing('roundtrip','ci/ch07_73_image_roundtrip.py','CH07_73_RECEIPT',40)
    ensure(d['real_processed_messages_verified']>=3 and d['exact_pixels_matched'] and d['exact_header_stamp_preserved'],'cv contract')
    return {'processed':d['real_processed_messages_verified']}
def detector():
    start('detector','ros2','run','vision_basics','object_detector','--ros-args','-p','min_area_px2:=500.0')
    d=existing('red','ci/ch07_74_red_objects_probe.py','CH07_74_RECEIPT',60)
    ensure(d['status']=='SCOPED_PASS' and d['empty']['target_count']==0,'detector contract')
    return {'one_red':d['one_red'],'two_red':d['two_red_largest'],'empty':d['empty']}
def projection():
    start('static','ros2','run','tf2_ros','static_transform_publisher','--x','0.2','--y','0.1','--z','0.4','--roll','0','--pitch','0','--yaw','0','--frame-id','base_link','--child-frame-id','camera_optical_frame')
    start('transformer','ros2','run','vision_basics','coord_transformer')
    d=existing('projection','ci/ch07_75_depth_projection_probe.py','CH07_75_RECEIPT',100)
    ensure(d['accepted_valid_count']==2 and d['invalid_cases_with_no_3d_publication']==7 and all(math.isfinite(x['xyz_error_m']) and x['xyz_error_m']<=.002 for x in d['results'][:2]),'projection contract')
    return {'valid':2,'invalid':7}
def gate():
    start('mission_gate','ros2','run','vision_basics','mission_controller','--ros-args','-p','use_sim_time:=false')
    d=existing('target_gate','ci/ch07_77_g01_ros_probe.py','CH07_77_G01_RECEIPT',80)
    ensure(d['invalid_count']==7 and d['actual_ros_ready_count']==1 and d['arm_goals']==d['gripper_goals']==0,'no goal contract')
    return {'invalid':7,'ready':1,'arm_goals':0,'gripper_goals':0}
try:
    run_case(mode,{'moveit':moveit_case,'camera':camera_case,'cv':cv,'detector':detector,'projection':projection,'gate':gate}[mode])
finally:
    for p,fp,path in reversed(owned):stop(p,fp,path)
    node.destroy_node()
    if rclpy.ok():rclpy.shutdown()
    (out/(mode+'_result.json')).write_text(json.dumps({'cases':results,'cleanup':cleanup},indent=2)+'\n')
PY
python3 -c 'import ast,sys;ast.parse(open(sys.argv[1]).read())' "$out/probe.py"
for n in camera cv detector; do
 if [[ "$n" == moveit ]]; then ch=Ch06; lim=320; else ch=Ch07; lim=145; fi
 (
  export GZ_PARTITION="book_w04_${n}_$(basename "$out")"
  set +u; source "$work/$ch/install/setup.bash"; set -u
  timeout -k 30s "${lim}s" /usr/bin/python3 "$out/probe.py" "$out" "$n"
 ) > "$out/$n.probe.log" 2>&1 || rc=1
 cat "$out/$n.probe.log"
 timeout 15s ros2 node list --no-daemon > "$out/graph_after_$n.txt" 2>&1 || { rc=1; break; }
 active > "$out/active_after_$n.txt"
 if [[ -s "$out/graph_after_$n.txt" || -s "$out/active_after_$n.txt" ]]; then echo "BLOCKED_RESIDUAL=$n"; rc=1; break; fi
done
python3 - "$out" <<'PY' || rc=1
import pathlib,json,sys
p=pathlib.Path(sys.argv[1])
for n in ['camera','cv','detector']:
 x=json.loads((p/(n+'_result.json')).read_text())
 assert all(v['status']=='PASS' for v in x['cases'].values()),n+' function failure'
 assert all(c['rc']==0 and not c['forced'] and not c['traceback'] and not c['residual'] and not c['launch_child_red'] for c in x['cleanup']),n+' shutdown failure'
PY
exit "$rc"
