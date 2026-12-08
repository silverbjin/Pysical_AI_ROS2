#!/usr/bin/env bash
set -Eeuo pipefail
PIN=edb1e0e13e7aed4e155e38f1f631b2b408d1cb5c
export LC_ALL=C GIT_TERMINAL_PROMPT=0 PYTHONDONTWRITEBYTECODE=1 
unset AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH PYTHONPATH LD_LIBRARY_PATH ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION ROS_LOCALHOST_ONLY ROS_STATIC_PEERS
set +u; source /opt/ros/jazzy/setup.bash; set -u
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST ROS_DOMAIN_ID=$((90+RANDOM%12))
uploads=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
[[ "$(basename "$uploads")" == uploads && -d "$uploads/../workspace" ]]
out=$(mktemp -d "$uploads/../workspace/book_wsl2_reproducibility/evidence/w06-r03.XXXXXXXX")
work=$(mktemp -d "$HOME/book-w06-r03.XXXXXXXX")
echo "WORK=$work EVIDENCE=$out PIN=$PIN DOMAIN=$ROS_DOMAIN_ID"
finish(){ rc=$?; trap - EXIT; set +e; (cd "$out" && find . -maxdepth 1 -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 -r sha256sum > SHA256SUMS); cat "$out/SHA256SUMS"; echo "W06_RC=$rc"; exit "$rc"; }
trap finish EXIT
trap 'exit 130' INT TERM
active(){ ps -eo comm= | awk 'tolower($0) ~ /gazebo|^gz$|gz-sim|rviz|turtlesim|mujoco|move_group|nav2|slam_toolbox/ {print}'; }
active > "$out/active_before.txt"; [[ ! -s "$out/active_before.txt" ]]
timeout 15s ros2 node list --no-daemon > "$out/graph_before.txt" 2>&1; [[ ! -s "$out/graph_before.txt" ]]
mkdir "$work/repo"; cd "$work/repo"; git init -q; git remote add origin https://github.com/silverbjin/Pysical_AI_ROS2.git
git sparse-checkout init --no-cone
git sparse-checkout set '/Ch11/ros2_ws/src/'
timeout -k 5s 90s git -c credential.helper= fetch --depth=1 --filter=blob:none origin "$PIN" > "$out/fetch.log" 2>&1
timeout -k 5s 90s git -c credential.helper= checkout --detach FETCH_HEAD >> "$out/fetch.log" 2>&1
[[ "$(git rev-parse HEAD)" == "$PIN" && -z "$(git status --porcelain)" ]]
export RUN_SOURCE_SHA="$PIN"
rc=0
mkdir -p "$work/Ch11/src"; cp -a "$work/repo/Ch11/ros2_ws/src/." "$work/Ch11/src/"
cd "$work/Ch11"
/usr/bin/python3 -c 'import ast,pathlib; [ast.parse(p.read_text()) for p in pathlib.Path("src").rglob("*.py")]'
timeout -k 5s 35s rosdep check --from-paths src --ignore-src --rosdistro jazzy > "$out/rosdep.log" 2>&1 || rc=1
cat "$out/rosdep.log"
export CMAKE_BUILD_PARALLEL_LEVEL=2 MAKEFLAGS=-j2
timeout -k 8s 110s colcon build --symlink-install --executor sequential --packages-up-to my_quadruped_bot > "$out/build.log" 2>&1
echo CH11_BUILD_PASS
set +u; source install/setup.bash; set -u
export GZ_PARTITION="book_w06_$(basename "$out")"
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
node=rclpy.create_node('book_w06_probe')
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


from sensor_msgs.msg import Imu,LaserScan
from nav_msgs.msg import Odometry, OccupancyGrid
from lifecycle_msgs.srv import GetState
import yaml

def demo():
    vals=recv(Odometry,'/demo/odom')
    p,l=start('demo','ros2','run','my_quadruped_bot','command_odometry_demo')
    pub=node.create_publisher(Twist,'/demo/cmd_vel',10)
    try:
        wait_for(lambda:len(vals)>=3 and pub.get_subscription_count()>0,15)
        x=vals[-1].pose.pose.position.x
        cmd=Twist();cmd.linear.x=.1
        for _ in range(5):pub.publish(cmd);spin_for(.1)
        ensure(vals[-1].pose.pose.position.x>x,'demo integration')
        wait_for(lambda:abs(vals[-1].twist.twist.linear.x)<1e-9,1.5)
        return {'x_initial':x,'x_final':vals[-1].pose.pose.position.x,'expired_velocity':vals[-1].twist.twist.linear.x,'ground_truth':False}
    finally:node.destroy_publisher(pub)

def original_mapping_not_run():
    sensor=QoSProfile(depth=10,reliability=ReliabilityPolicy.BEST_EFFORT)
    clk=recv(Clock,'/clock',sensor);imu=recv(Imu,'/imu/data_raw',sensor);scan=recv(LaserScan,'/scan',sensor);filtered=recv(LaserScan,'/scan_stabilized',sensor)
    odom=recv(Odometry,'/odom',sensor);maps=recv(OccupancyGrid,'/map',QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL))
    buf=Buffer();tl=TransformListener(buf,node)
    start('mapping','ros2','launch','my_quadruped_bot','mapping_total.launch.py','start_explorer:=false','rviz:=true','output_dir:='+str(out/'unused_explorer'))
    wait_for(lambda:len(clk)>=5 and len(imu)>=3 and len(scan)>=3 and len(filtered)>=3 and len(odom)>=3 and len(maps)>0,80)
    ensure(all(math.isfinite(v) for m in imu[-3:] for v in [m.orientation.x,m.orientation.y,m.orientation.z,m.orientation.w,m.linear_acceleration.z,m.angular_velocity.x]),'IMU nonfinite')
    ensure(len(scan[-1].ranges)==360,'scan length')
    ensure(any(math.isfinite(x) for x in scan[-1].ranges),'no finite range')
    ensure(all(math.isfinite(v) for m in odom[-3:] for v in [m.pose.pose.position.x,m.pose.pose.position.y,m.pose.pose.orientation.w]),'odom nonfinite')
    ensure(len(node.get_publishers_info_by_topic('/odom'))==1,'odom ownership')
    wait_for(lambda:buf.can_transform('map','base_footprint',rclpy.time.Time()),20)
    state=call(GetState,'/slam_toolbox/get_state',GetState.Request())
    ensure(state.current_state.label=='active','SLAM not active')
    m=maps[-1];ensure(m.info.width*m.info.height==len(m.data) and any(v>=0 for v in m.data),'empty map')
    window('gazebo','gazebo');window('rviz','rviz')
    ensure(not any(x.node_name=='autonomous_explorer' for x in node.get_publishers_info_by_topic('/cmd_vel')),'explorer unexpectedly active')
    pref=out/'map'
    p=subprocess.run(['ros2','run','nav2_map_server','map_saver_cli','-f',str(pref),'--ros-args','-p','save_map_timeout:=15.0','-p','map_subscribe_transient_local:=true'],capture_output=True,text=True,timeout=35)
    (out/'map_saver.log').write_text(p.stdout+p.stderr)
    ensure(p.returncode==0,'map saver rc '+str(p.returncode))
    y=yaml.safe_load((out/'map.yaml').read_text()); pgm=out/'map.pgm'
    ensure(pathlib.Path(y['image']).name=='map.pgm' and pgm.stat().st_size>20 and pgm.read_bytes()[:2] in (b'P5',b'P2'),'invalid saved files')
    return {'imu':len(imu),'scan_samples':len(scan),'rays':len(scan[-1].ranges),'filtered':len(filtered),'odom':len(odom),'slam_state':state.current_state.label,'map_wh':[m.info.width,m.info.height],'known_cells':sum(v>=0 for v in m.data),'map_to_base_tf':True,'saved_map_bytes':pgm.stat().st_size,'map_saver_cli_rc':p.returncode,'explorer':False,'gui':True}
def sim_shutdown():
    p,l=start('sim_odometry','ros2','run','my_quadruped_bot','sim_odometry')
    wait_for(lambda:len(node.get_publishers_info_by_topic('/odom/raw'))==1 and 'SIMULATION ONLY' in log(l),15)
    return {'actual_node_ready':True,'scope':'shutdown regression only; real mapping evidence reused'}
try:run_case(mode,demo if mode=='demo' else sim_shutdown)
finally:
    for p,fp,path in reversed(owned):stop(p,fp,path)
    node.destroy_node()
    if rclpy.ok():rclpy.shutdown()
    (out/(mode+'_result.json')).write_text(json.dumps({'cases':results,'cleanup':cleanup},indent=2)+'\n')
PY
/usr/bin/python3 -c 'import ast,sys;ast.parse(open(sys.argv[1]).read())' "$out/probe.py"
for n in sim_shutdown; do
 timeout -k 30s 190s /usr/bin/python3 "$out/probe.py" "$out" "$n" > "$out/$n.log" 2>&1 || rc=1
 cat "$out/$n.log"
 timeout 15s ros2 node list --no-daemon > "$out/graph_after_$n.txt" 2>&1 || { rc=1; break; }
 active > "$out/active_after_$n.txt"
 [[ ! -s "$out/graph_after_$n.txt" && ! -s "$out/active_after_$n.txt" ]] || { rc=1; break; }
done
/usr/bin/python3 - "$out" <<'PY' || rc=1
import json,sys,pathlib
p=pathlib.Path(sys.argv[1])
for n in ['sim_shutdown']:
 d=json.loads((p/(n+'_result.json')).read_text()); assert d['cases'][n]['status']=='PASS',n+' function'
 assert all(c['rc']==0 and not c['forced'] and not c['traceback'] and not c['residual'] and not c['launch_child_red'] for c in d['cleanup']),n+' termination RED'
PY
exit "$rc"
