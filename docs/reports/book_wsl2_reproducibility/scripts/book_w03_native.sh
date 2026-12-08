#!/usr/bin/env bash
# W03 native source/build and representative GUI/physical runs; no installs or system mutation.
set -Eeuo pipefail
PIN=1931cac92585fc155357880b584c72c76d67257c
export LC_ALL=C GIT_TERMINAL_PROMPT=0 PYTHONDONTWRITEBYTECODE=1
unset AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH PYTHONPATH LD_LIBRARY_PATH ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION ROS_LOCALHOST_ONLY ROS_STATIC_PEERS
set +u; source /opt/ros/jazzy/setup.bash; set -u
[[ "$ROS_DISTRO" == jazzy && -n "${DISPLAY:-}" ]]
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST ROS_DOMAIN_ID=$((90+RANDOM%12))
uploads=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
[[ "$(basename "$uploads")" == uploads && -d "$uploads/../workspace" ]]
base="$uploads/../workspace/book_wsl2_reproducibility/evidence"
out=$(mktemp -d "$base/w03.XXXXXXXX")
work=$(mktemp -d "$HOME/book-w03.XXXXXXXX")
printf 'BOOK_W03_V1\nWORK=%s\nEVIDENCE=%s\nPIN=%s\nDOMAIN=%s\n' "$work" "$out" "$PIN" "$ROS_DOMAIN_ID"
finish() {
 local rc=$?; trap - EXIT; set +e
 (cd "$out" && find . -maxdepth 1 -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 -r sha256sum > SHA256SUMS) || rc=1
 cat "$out/SHA256SUMS"
 printf 'W03_FINAL_RC=%s; FRESH_OS_NOT_RUN; GUI_VISUAL_USER_REVIEW_NOT_RUN\n' "$rc"
 exit "$rc"
}
trap finish EXIT
trap 'exit 130' INT TERM
ps -eo comm= | awk 'tolower($0) ~ /gazebo|^gz$|gz-sim|rviz|turtlesim|mujoco|move_group|nav2|slam_toolbox/ {print}' > "$out/active_before.txt"
[[ ! -s "$out/active_before.txt" ]] || { cat "$out/active_before.txt"; exit 2; }
timeout 15s ros2 node list --no-daemon > "$out/graph_before.txt" 2>&1
[[ ! -s "$out/graph_before.txt" ]]
mkdir "$work/repo"; cd "$work/repo"
git init -q; git remote add origin https://github.com/silverbjin/Pysical_AI_ROS2.git
git sparse-checkout init --cone
git sparse-checkout set Ch03/ros2_ws/src/my_robot_description Ch04/ros2_ws/src/my_robot_tf Ch05/ros2_ws/src/manipulation_basics
timeout -k 5s 65s git -c credential.helper= fetch --depth=1 --filter=blob:none origin "$PIN" > "$out/fetch.log" 2>&1
timeout -k 5s 65s git -c credential.helper= checkout --detach FETCH_HEAD >> "$out/fetch.log" 2>&1
[[ "$(git rev-parse HEAD)" == "$PIN" && -z "$(git status --porcelain)" ]]
export CMAKE_BUILD_PARALLEL_LEVEL=2 MAKEFLAGS=-j2
for pair in 'Ch03 my_robot_description' 'Ch04 my_robot_tf' 'Ch05 manipulation_basics'; do
 read -r ch pkg <<< "$pair"
 mkdir -p "$work/$ch/src"
 cp -a "$work/repo/$ch/ros2_ws/src/$pkg" "$work/$ch/src/"
 (
  cd "$work/$ch"
  timeout -k 5s 20s rosdep check --from-paths src --ignore-src --rosdistro jazzy > "$out/rosdep_$ch.log" 2>&1 || printf 'ROSDEP_CHECK_%s_RC=%s\n' "$ch" "$?"
  timeout -k 5s 55s colcon build --symlink-install --executor sequential > "$out/build_$ch.log" 2>&1
 )
 cat "$out/rosdep_$ch.log" "$out/build_$ch.log"
done
(
 set +u; source "$work/Ch03/install/setup.bash"; set -u
 model="$work/Ch03/src/my_robot_description"
 xacro "$model/urdf/two_dof_arm.urdf.xacro" > "$out/ch03_expanded.urdf"
 python3 - "$model" "$out/ch03_expanded.urdf" <<'PY'
import sys,xml.etree.ElementTree as E,pathlib
base=pathlib.Path(sys.argv[1])
for f in [base/'urdf/two_dof_arm.urdf',pathlib.Path(sys.argv[2])]:
 r=E.parse(f).getroot(); j={e.get('name'):e for e in r.findall('joint')}
 assert j['joint1'].find('axis').get('xyz')=='0 0 1' and j['joint2'].find('axis').get('xyz')=='0 1 0'
 assert j['joint_ee'].get('type')=='fixed'
 print(f.name, 'links',len(r.findall('link')),'joints',len(j))
r=E.parse(base/'worlds/my_world.sdf').getroot().find('world')
assert r.get('name')=='my_first_world' and r.find("./model[@name='ground_plane']") is not None
print('MODEL_XML_PASS')
PY
 if command -v check_urdf >/dev/null; then
  check_urdf "$model/urdf/two_dof_arm.urdf" > "$out/check_urdf_raw.log"
  check_urdf "$out/ch03_expanded.urdf" > "$out/check_urdf_xacro.log"
  echo CHECK_URDF_PASS
 else echo CHECK_URDF_NOT_INSTALLED; fi
 gz sdf -k "$model/worlds/my_world.sdf" > "$out/sdf_check.log" 2>&1
 cat "$out/sdf_check.log"
) > "$out/model_static.log" 2>&1 || echo MODEL_STATIC_CHECK_FAIL
cat "$out/model_static.log"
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
node=rclpy.create_node('book_w02_probe')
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
        for sig,limit in [(signal.SIGINT,5),(signal.SIGTERM,3),(signal.SIGKILL,2)]:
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
    c={'file':path.name,'rc':rc,'forced':forced,'residual':group_alive(p.pid),'traceback':('Traceback (most recent call last)' in text)}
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
def model():
    vals=recv(JointState,'/joint_states')
    buf=Buffer(); listener=TransformListener(buf,node)
    start('display','ros2','launch','my_robot_description','display.launch.py','model:=two_dof_arm.urdf.xacro')
    wait_for(lambda:any(set(['joint1','joint2']).issubset(m.name) for m in vals),25)
    wait_for(lambda:buf.can_transform('base_link','link2',rclpy.time.Time()),20)
    t=buf.lookup_transform('base_link','link2',rclpy.time.Time())
    ensure(all(math.isfinite(v) for v in [t.transform.translation.x,t.transform.translation.y,t.transform.translation.z]),'invalid TF')
    nodes=node.get_node_names_and_namespaces()
    ensure(('joint_state_publisher_gui','/') in nodes,'joint GUI node missing')
    window('rviz','rviz')
    return {'joints':list(vals[-1].name),'tf_xyz':[t.transform.translation.x,t.transform.translation.y,t.transform.translation.z],'rviz_window':True,'manual_slider':'NOT_RUN'}
def clock_joint():
    clk=recv(Clock,'/clock',QoSProfile(depth=10,reliability=ReliabilityPolicy.BEST_EFFORT))
    js=recv(JointState,'/joint_states',QoSProfile(depth=20,reliability=ReliabilityPolicy.BEST_EFFORT))
    return clk,js
def stamps(clk):return [m.clock.sec+m.clock.nanosec*1e-9 for m in clk]
def pos(msg,names):
    return [float(msg.position[msg.name.index(n)]) for n in names]
def gazebo():
    names=['joint1','joint2']; clk,js=clock_joint()
    pub=[node.create_publisher(Float64,'/joint1/cmd_pos',10),node.create_publisher(Float64,'/joint2/cmd_pos',10)]
    start('spawn','ros2','launch','my_robot_description','spawn_robot.launch.py')
    wait_for(lambda:len(clk)>=5 and len(js)>=5 and set(names).issubset(js[-1].name),45)
    wait_for(lambda:all(p.get_subscription_count()>0 for p in pub),20)
    ensure(stamps(clk)[-1]>stamps(clk)[0],'clock not advancing')
    window('gazebo','gazebo')
    init=pos(js[-1],names)
    def send(x,y):
        pub[0].publish(Float64(data=x));pub[1].publish(Float64(data=y))
    send(.5,-.5)
    wait_for(lambda:pos(js[-1],names)[0]-init[0]>.05 and pos(js[-1],names)[1]-init[1]<-.05,20)
    spin_for(1.5); moved=pos(js[-1],names); send(0.,0.)
    wait_for(lambda:all(abs(p)<abs(m) for p,m in zip(pos(js[-1],names),moved)),20)
    after=pos(js[-1],names)
    ensure(all(abs(x[0])<=3.14 and abs(x[1])<=1.57 for x in [pos(m,names) for m in js if set(names).issubset(m.name)]),'joint limit exceeded')
    model_list=subprocess.run(['gz','model','--list'],capture_output=True,text=True,timeout=12)
    (out/'gazebo_models.txt').write_text(model_list.stdout+model_list.stderr)
    ensure(model_list.returncode==0 and model_list.stdout.count('my_robot')==1,'spawn model list')
    for x in pub:node.destroy_publisher(x)
    return {'clock_span_s':stamps(clk)[-1]-stamps(clk)[0],'joint_samples':len(js),'initial':init,'commanded_feedback':moved,'return_feedback':after,'model_count':1,'gui_window':True}
def tf_case():
    static=recv(TFMessage,'/tf_static',QoSProfile(depth=10,durability=DurabilityPolicy.TRANSIENT_LOCAL,reliability=ReliabilityPolicy.RELIABLE))
    dynamic=recv(TFMessage,'/tf')
    start('static','ros2','run','my_robot_tf','static_tf_broadcaster')
    start('dynamic','ros2','run','my_robot_tf','dynamic_tf_broadcaster')
    p,l=start('listener','ros2','run','my_robot_tf','tf_listener')
    wait_for(lambda:any(t.child_frame_id=='lidar_sensor_link' for m in static for t in m.transforms),15)
    a=next(t for m in static for t in m.transforms if t.child_frame_id=='lidar_sensor_link')
    ensure(a.header.frame_id=='base_link' and abs(a.transform.translation.x-.1)<1e-6 and abs(a.transform.translation.z-.2)<1e-6,'static mismatch')
    wait_for(lambda:len([t for m in dynamic for t in m.transforms if t.child_frame_id=='turtle_frame'])>=35 and log(l).count('Distance: 2.00m')>=3,20)
    arr=[t for m in dynamic for t in m.transforms if t.header.frame_id=='world' and t.child_frame_id=='turtle_frame']
    xy=[(t.transform.translation.x,t.transform.translation.y) for t in arr]
    radius=max(abs(math.hypot(x,y)-2) for x,y in xy)
    stamps_set={(t.header.stamp.sec,t.header.stamp.nanosec) for t in arr if (t.header.stamp.sec,t.header.stamp.nanosec)!=(0,0)}
    qerr=max(abs(math.sqrt(sum(v*v for v in [t.transform.rotation.x,t.transform.rotation.y,t.transform.rotation.z,t.transform.rotation.w]))-1) for t in arr)
    yawerr=max(abs(math.atan2(math.sin(2*math.atan2(t.transform.rotation.z,t.transform.rotation.w)-math.atan2(y,x)-math.pi/2),math.cos(2*math.atan2(t.transform.rotation.z,t.transform.rotation.w)-math.atan2(y,x)-math.pi/2))) for t,(x,y) in zip(arr,xy))
    spans=[max(a)-min(a) for a in zip(*xy)]
    ensure(radius<=.02 and qerr<=.001 and yawerr<=.015 and len(stamps_set)>=35 and min(spans)>=.5,'dynamic TF contract')
    return {'samples':len(arr),'distinct_stamps':len(stamps_set),'radius_max_error':radius,'quaternion_norm_max_error':qerr,'yaw_max_error':yawerr,'xy_spans':spans,'listener_logs':log(l).count('Distance: 2.00m')}
def control():
    names=['joint1','joint2','joint3','joint4']; clk,js=clock_joint()
    tr=recv(JointTrajectory,'/arm_controller/joint_trajectory')
    start('manipulation','ros2','launch','manipulation_basics','manipulation_system.launch.py')
    wait_for(lambda:len(clk)>=5 and len(js)>=5 and set(names).issubset(js[-1].name),65)
    c=node.create_client(ListControllers,'/controller_manager/list_controllers')
    try:
        ensure(c.wait_for_service(timeout_sec=20),'controller list absent')
        end=time.monotonic()+35
        states={}
        while time.monotonic()<end:
            f=c.call_async(ListControllers.Request()); wait_for(f.done,8)
            states={a.name:a.state for a in f.result().controller}
            if states.get('joint_state_broadcaster')=='active' and states.get('arm_controller')=='active':break
            spin_for(.5)
        ensure(states.get('joint_state_broadcaster')=='active' and states.get('arm_controller')=='active','controllers not active')
    finally:node.destroy_client(c)
    window('control','gazebo')
    window('control_rviz','rviz')
    initial=pos(js[-1],names); begin=len(js)
    p,l=start('simple','ros2','run','manipulation_basics','simple_controller','--ros-args','-p','use_sim_time:=true')
    wait_for(lambda:any(list(t.points[0].positions)==[0.,.5,.5,1.] for t in tr if t.points),25)
    wait_for(lambda:any(list(t.points[0].positions)==[0.,0.,0.,0.] for t in tr if t.points),25)
    span=max(abs(pos(m,names)[1]-initial[1]) for m in js[begin:] if set(names).issubset(m.name))
    ensure(span>.10,'joint2 did not respond')
    stop(p,owned[-1][1],l);owned.pop()
    # Existing physical wave proof retained; repeat only short real local start gate and motion.
    tr.clear(); start_n=len(js)
    os.environ['CH05_WAVE_MIN_SUBSCRIBERS']='2'
    p,l=start('wave','ros2','run','manipulation_basics','wave_hello','--ros-args','-p','use_sim_time:=true')
    wait_for(lambda:'CH05_56_START_POSE_MEASURED_WITHIN_TOLERANCE' in log(l) or 'CH05_56_START_POSE_BLOCKED' in log(l),40)
    ensure('CH05_56_START_POSE_MEASURED_WITHIN_TOLERANCE' in log(l),'safe wave start blocked')
    wait_for(lambda:len([t for t in tr if t.points and t.points[0].time_from_start.nanosec==20000000])>=20,20)
    ramps=[t for t in tr if t.points and t.points[0].time_from_start.sec==3]
    ensure(len(ramps)==1,'ramp evidence not exactly one')
    return {'controllers':states,'clock_span_s':stamps(clk)[-1]-stamps(clk)[0],'joint2_motion_rad':span,'wave_ramp_count':len(ramps),'wave_command_count':len(tr),'wave_start_gate':'PASS','gazebo_rviz_windows':True,'long_wave_historical_scope':'REUSE_NOT_REPEATED'}
try:
    if mode=='model':run_case('model',model)
    elif mode=='gazebo':run_case('gazebo',gazebo)
    elif mode=='tf':run_case('tf',tf_case)
    else:run_case('control',control)
finally:
    for p,fp,path in reversed(owned):stop(p,fp,path)
    node.destroy_node()
    if rclpy.ok():rclpy.shutdown()
    (out/(mode+'_result.json')).write_text(json.dumps({'cases':results,'cleanup':cleanup},indent=2)+'\n')
    print('CASE_COUNTS',mode,len(results),sum(v['status']=='PASS' for v in results.values()),flush=True)
PY
python3 -c 'import ast,sys;ast.parse(open(sys.argv[1]).read())' "$out/probe.py"
rc=0
for n in model gazebo tf control; do
 case "$n" in model|gazebo) ch=Ch03;; tf) ch=Ch04;; control) ch=Ch05;; esac
 (
  export GZ_PARTITION="book_w03_${n}_$(basename "$out")"
  set +u; source "$work/$ch/install/setup.bash"; set -u
  timeout -k 12s 155s /usr/bin/python3 "$out/probe.py" "$out" "$n"
 ) > "$out/$n.probe.log" 2>&1 || rc=1
 cat "$out/$n.probe.log"
 timeout 15s ros2 node list --no-daemon > "$out/graph_after_$n.txt" 2>&1 || { rc=1; break; }
 if [[ -s "$out/graph_after_$n.txt" ]]; then echo "BLOCKED_GRAPH_RESIDUAL=$n"; cat "$out/graph_after_$n.txt"; rc=1; break; fi
 ps -eo comm= | awk 'tolower($0) ~ /gazebo|^gz$|gz-sim|rviz|turtlesim|mujoco|move_group|nav2|slam_toolbox/ {print}' > "$out/active_after_$n.txt"
 if [[ -s "$out/active_after_$n.txt" ]]; then cat "$out/active_after_$n.txt"; rc=1; break; fi
done
python3 - "$out" <<'PY' || rc=1
import pathlib,json,sys
p=pathlib.Path(sys.argv[1])
for n in ['model','gazebo','tf','control']:
 x=json.loads((p/(n+'_result.json')).read_text())
 assert len(x['cases'])==1 and all(v['status']=='PASS' for v in x['cases'].values()),n+' function failure'
 assert all(c['rc']==0 and not c['forced'] and not c['traceback'] and not c['residual'] for c in x['cleanup']),n+' shutdown failure'
PY
exit "$rc"
