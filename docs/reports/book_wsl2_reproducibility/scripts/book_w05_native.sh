#!/usr/bin/env bash
set -Eeuo pipefail
PIN=1931cac92585fc155357880b584c72c76d67257c
export LC_ALL=C GIT_TERMINAL_PROMPT=0 PYTHONDONTWRITEBYTECODE=1 PIP_DISABLE_PIP_VERSION_CHECK=1
unset AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH PYTHONPATH LD_LIBRARY_PATH ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION ROS_LOCALHOST_ONLY ROS_STATIC_PEERS
set +u; source /opt/ros/jazzy/setup.bash; set -u
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST ROS_DOMAIN_ID=$((90+RANDOM%12))
uploads=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
[[ "$(basename "$uploads")" == uploads && -d "$uploads/../workspace" ]]
out=$(mktemp -d "$uploads/../workspace/book_wsl2_reproducibility/evidence/w05.XXXXXXXX")
work=$(mktemp -d "$HOME/book-w05.XXXXXXXX")
echo "WORK=$work EVIDENCE=$out PIN=$PIN DOMAIN=$ROS_DOMAIN_ID"
finish(){ rc=$?; trap - EXIT; set +e; (cd "$out" && find . -maxdepth 1 -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 -r sha256sum > SHA256SUMS); cat "$out/SHA256SUMS"; echo "W05_RC=$rc"; exit "$rc"; }
trap finish EXIT
trap 'exit 130' INT TERM
active(){ ps -eo comm= | awk 'tolower($0) ~ /gazebo|^gz$|gz-sim|rviz|turtlesim|mujoco|move_group|nav2|slam_toolbox/ {print}'; }
active > "$out/active_before.txt"; [[ ! -s "$out/active_before.txt" ]]
timeout 15s ros2 node list --no-daemon > "$out/graph_before.txt" 2>&1; [[ ! -s "$out/graph_before.txt" ]]
mkdir "$work/repo"; cd "$work/repo"; git init -q; git remote add origin https://github.com/silverbjin/Pysical_AI_ROS2.git
git sparse-checkout init --no-cone
git sparse-checkout set '/Ch08/ros2_ws/*.py' '/Ch08/ros2_ws/src/my_robot_description/' '/Ch09/ros2_ws/src/my_quadruped_bot/' '/ci/verify_ch08_env.py' '/ci/ch08_88_guard_once.py'
timeout -k 5s 90s git -c credential.helper= fetch --depth=1 --filter=blob:none origin "$PIN" > "$out/fetch.log" 2>&1
timeout -k 5s 90s git -c credential.helper= checkout --detach FETCH_HEAD >> "$out/fetch.log" 2>&1
[[ "$(git rev-parse HEAD)" == "$PIN" && -z "$(git status --porcelain)" ]]
export RUN_SOURCE_SHA="$PIN"
rc=0
if /usr/bin/python3 -m venv "$work/venv" && timeout -k 5s 210s "$work/venv/bin/python" -m pip install --timeout 20 --retries 1 'mujoco==3.3.7' 'gymnasium==1.1.1' 'numpy==2.2.6' > "$out/pip.log" 2>&1; then
 "$work/venv/bin/python" -m pip freeze > "$out/venv_freeze.txt"
 timeout 35s "$work/venv/bin/python" "$work/repo/ci/verify_ch08_env.py" > "$out/reach.log" 2>&1 || rc=1
 cat "$out/reach.log"
 timeout 20s "$work/venv/bin/python" "$work/repo/ci/ch08_88_guard_once.py" > "$out/guard.log" 2>&1 || rc=1
 cat "$out/guard.log"
 for f in extended/Ch08 ch08-88; do if [[ -f "$work/repo/ci-results/$f/result.json" ]]; then cp "$work/repo/ci-results/$f/result.json" "$out/$(basename "$f").json"; fi; done
 (cd "$work/repo/Ch08/ros2_ws"; timeout -k 10s 45s "$work/venv/bin/python" - <<'PY'
import mujoco, mujoco.viewer, numpy as np, time, subprocess, json
from my_robot_env import MuJoCoArmEnv
env=MuJoCoArmEnv()
try:
 o,i=env.reset(seed=42); assert o.shape==(12,) and np.isfinite(o).all()
 a=env.step(np.zeros(3,dtype=np.float32)); assert len(a)==5 and a[0].shape==(12,) and np.isfinite(a[0]).all() and np.isfinite(a[1])
 print('3DOF_API_PASS', flush=True)
finally:env.close()
m=mujoco.MjModel.from_xml_path('src/my_robot_description/urdf/hello_mujoco.xml');d=mujoco.MjData(m)
with mujoco.viewer.launch_passive(m,d) as v:
 assert v.is_running()
 for i in range(250):mujoco.mj_step(m,d);v.sync()
 time.sleep(.2)
 p=subprocess.run(['xwininfo','-root','-tree'],capture_output=True,text=True,timeout=10)
 print(p.stdout); assert p.returncode==0 and 'mujoco' in p.stdout.lower()
 assert abs(d.time-.5)<1e-8 and np.isfinite(d.qpos).all() and d.qpos[2]<.95
 print('VIEWER_PHYSICS_PASS',json.dumps({'steps':250,'sim_s':d.time,'z':float(d.qpos[2])}),flush=True)
print('VIEWER_CONTEXT_CLOSED',flush=True)
PY
 ) > "$out/viewer.log" 2>&1 || rc=1
 cat "$out/viewer.log"
else echo VENV_INSTALL_FAILED; tail -25 "$out/pip.log" 2>/dev/null || true; rc=1; fi
active > "$out/active_after_mujoco.txt"; [[ ! -s "$out/active_after_mujoco.txt" ]] || exit 1
mkdir -p "$work/Ch09/src"; cp -a "$work/repo/Ch09/ros2_ws/src/my_quadruped_bot" "$work/Ch09/src/"
cd "$work/Ch09"
timeout -k 5s 35s rosdep check --from-paths src --ignore-src --rosdistro jazzy > "$out/rosdep.log" 2>&1 || rc=1
cat "$out/rosdep.log"
export CMAKE_BUILD_PARALLEL_LEVEL=2 MAKEFLAGS=-j2
timeout -k 8s 90s colcon build --symlink-install --executor sequential --packages-select my_quadruped_bot > "$out/build.log" 2>&1
echo QUADRUPED_BUILD_PASS
set +u; source install/setup.bash; set -u
export GZ_PARTITION="book_w05_$(basename "$out")"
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
node=rclpy.create_node('book_w05_probe')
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


def quadruped():
    clk=recv(Clock,'/clock',QoSProfile(depth=10,reliability=ReliabilityPolicy.BEST_EFFORT))
    js=recv(JointState,'/joint_states',QoSProfile(depth=20,reliability=ReliabilityPolicy.BEST_EFFORT))
    names=[f'{leg}_{kind}_joint' for leg in ('fr','fl','rr','rl') for kind in ('hip','thigh','calf')]
    start('launch','ros2','launch','my_quadruped_bot','simulation.launch.py')
    wait_for(lambda:len(clk)>=5 and any(set(names)<=set(m.name) for m in js),50)
    window('quadruped','gazebo')
    commands={n:recv(Float64,f'/model/my_quadruped/joint/{n}/cmd_pos') for n in names}
    p,l=start('stand','ros2','run','my_quadruped_bot','stand_up')
    wait_for(lambda:'STAND_UP_RAMP_COMPLETE_ORIGINAL_GOALS' in log(l),20)
    spin_for(1)
    ensure('STAND_UP_MEASURED_START_RAMP_6S' in log(l),'measured start missing')
    goals={'hip':0.,'thigh':-.6,'calf':1.2}
    for n in names:
        ensure(len(commands[n])>=3 and abs(commands[n][-1].data-goals[n.split('_')[1]])<1e-6,'command '+n)
        ensure(len(node.get_publishers_info_by_topic(f'/model/my_quadruped/joint/{n}/cmd_pos'))==1,'publisher ownership '+n)
    good=[m for m in js if set(names)<=set(m.name) and all(math.isfinite(x) for x in m.position)]
    ensure(len(good)>=5,'joint samples')
    m=good[-1]; actual={n:m.position[m.name.index(n)] for n in names}
    t=lambda c:c.clock.sec+c.clock.nanosec*1e-9
    ensure(t(clk[-1])>t(clk[0]),'clock')
    return {'joints':actual,'joint_samples':len(good),'clock_span_s':t(clk[-1])-t(clk[0]),'commands_per_joint':{n:len(commands[n]) for n in names},'ramp_complete':True,'actual_gui':True,'contact_scope':'historical raw static contact reused, not measured here'}
try:run_case('quadruped',quadruped)
finally:
    for p,fp,path in reversed(owned):stop(p,fp,path)
    node.destroy_node()
    if rclpy.ok():rclpy.shutdown()
    (out/'quadruped_result.json').write_text(json.dumps({'cases':results,'cleanup':cleanup},indent=2)+'\n')
PY
/usr/bin/python3 -c 'import ast,sys;ast.parse(open(sys.argv[1]).read())' "$out/probe.py"
timeout -k 30s 125s /usr/bin/python3 "$out/probe.py" "$out" quadruped > "$out/quadruped.log" 2>&1 || rc=1
cat "$out/quadruped.log"
timeout 15s ros2 node list --no-daemon > "$out/graph_after.txt" 2>&1 || rc=1
active > "$out/active_after.txt"
[[ ! -s "$out/graph_after.txt" && ! -s "$out/active_after.txt" ]] || rc=1
/usr/bin/python3 - "$out/quadruped_result.json" <<'PY' || rc=1
import json,sys
d=json.load(open(sys.argv[1])); assert d['cases']['quadruped']['status']=='PASS'
assert all(c['rc']==0 and not c['forced'] and not c['traceback'] and not c['residual'] and not c['launch_child_red'] for c in d['cleanup']),'termination RED'
PY
exit "$rc"
