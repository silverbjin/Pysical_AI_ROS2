#!/usr/bin/env bash
# W03 native source/build and representative GUI/physical runs; no installs or system mutation.
set -Eeuo pipefail
PIN=6197a979209c564a84dbe885d9b843c8424e5c11
prior=/home/jinho/book-w03.0Dy2BeWV
[[ "$(git -C "$prior/repo" rev-parse HEAD)" == 1931cac92585fc155357880b584c72c76d67257c ]]
export LC_ALL=C GIT_TERMINAL_PROMPT=0 PYTHONDONTWRITEBYTECODE=1
unset AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH PYTHONPATH LD_LIBRARY_PATH ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION ROS_LOCALHOST_ONLY ROS_STATIC_PEERS
set +u; source /opt/ros/jazzy/setup.bash; set -u
[[ "$ROS_DISTRO" == jazzy && -n "${DISPLAY:-}" ]]
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST ROS_DOMAIN_ID=$((90+RANDOM%12))
uploads=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
[[ "$(basename "$uploads")" == uploads && -d "$uploads/../workspace" ]]
base="$uploads/../workspace/book_wsl2_reproducibility/evidence"
out=$(mktemp -d "$base/w03-retest.XXXXXXXX")
work=$(mktemp -d "$HOME/book-w03-retest.XXXXXXXX")
printf 'BOOK_W03_TARGETED_V2\nWORK=%s\nEVIDENCE=%s\nPIN=%s\nDOMAIN=%s\n' "$work" "$out" "$PIN" "$ROS_DOMAIN_ID"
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
git sparse-checkout set Ch04/ros2_ws/src/my_robot_tf Ch05/ros2_ws/src/manipulation_basics
timeout -k 5s 65s git -c credential.helper= fetch --depth=1 --filter=blob:none origin "$PIN" > "$out/fetch.log" 2>&1
timeout -k 5s 65s git -c credential.helper= checkout --detach FETCH_HEAD >> "$out/fetch.log" 2>&1
[[ "$(git rev-parse HEAD)" == "$PIN" && -z "$(git status --porcelain)" ]]
export CMAKE_BUILD_PARALLEL_LEVEL=2 MAKEFLAGS=-j2
for pair in 'Ch04 my_robot_tf' 'Ch05 manipulation_basics'; do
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
    clk,js=clock_joint()
    start('spawn_teardown','ros2','launch','my_robot_description','spawn_robot.launch.py')
    wait_for(lambda:len(clk)>=5 and len(js)>=5,45)
    window('gazebo_teardown','gazebo')
    return {'scope':'teardown only, original motion evidence reused','clock_samples':len(clk),'joint_samples':len(js)}
def tf_case():
    static=recv(TFMessage,'/tf_static',QoSProfile(depth=10,durability=DurabilityPolicy.TRANSIENT_LOCAL,reliability=ReliabilityPolicy.RELIABLE))
    start('static','ros2','run','my_robot_tf','static_tf_broadcaster')
    wait_for(lambda:any(t.child_frame_id=='lidar_sensor_link' for m in static for t in m.transforms),15)
    a=next(t for m in static for t in m.transforms if t.child_frame_id=='lidar_sensor_link')
    ensure(a.header.frame_id=='base_link' and abs(a.transform.translation.x-.1)<1e-6 and abs(a.transform.translation.z-.2)<1e-6,'static mismatch')
    return {'scope':'static shutdown only; dynamic/listener R01 reused','translation':[a.transform.translation.x,a.transform.translation.y,a.transform.translation.z]}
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
    p,l=start('simple','ros2','run','manipulation_basics','simple_controller')
    wait_for(lambda:any(list(t.points[0].positions)==[0.,.5,.5,1.] for t in tr if t.points),25)
    wait_for(lambda:any(list(t.points[0].positions)==[0.,0.,0.,0.] for t in tr if t.points),25)
    wait_for(lambda:any(abs(pos(m,names)[1]-initial[1])>.10 for m in js[begin:] if set(names).issubset(m.name)),15)
    spin_for(2)
    (out/'ch05_simple_joint_trace.json').write_text(json.dumps([{'stamp':m.header.stamp.sec+m.header.stamp.nanosec*1e-9,'pos':pos(m,names)} for m in js[begin:] if set(names).issubset(m.name)]))
    span=max(abs(pos(m,names)[1]-initial[1]) for m in js[begin:] if set(names).issubset(m.name))
    ensure(span>.10,'joint2 did not respond')
    stop(p,owned[-1][1],l);owned.pop()
    wait_for(lambda:len(node.get_publishers_info_by_topic('/arm_controller/joint_trajectory'))==0,10)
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
for n in gazebo tf control; do
 case "$n" in model|gazebo) ch=Ch03;; tf) ch=Ch04;; control) ch=Ch05;; esac
 (
  export GZ_PARTITION="book_w03_${n}_$(basename "$out")"
  set +u; if [[ "$ch" == Ch03 ]]; then source "$prior/Ch03/install/setup.bash"; else source "$work/$ch/install/setup.bash"; fi; set -u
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
for n in ['gazebo','tf','control']:
 x=json.loads((p/(n+'_result.json')).read_text())
 assert len(x['cases'])==1 and all(v['status']=='PASS' for v in x['cases'].values()),n+' function failure'
 assert all(c['rc']==0 and not c['forced'] and not c['traceback'] and not c['residual'] and not c['launch_child_red'] for c in x['cleanup']),n+' shutdown failure'
PY
exit "$rc"
