#!/usr/bin/env bash
# W02 actual custom node tests in the already validated clean workspaces.
set -Eeuo pipefail
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1
PIN=8c9759e35d36779db8a2c9699d5c0a927da56a01
prior=/home/jinho/book-w02-build.3IctfeUd
[[ "$(git -C "$prior/repo" rev-parse HEAD)" == 1931cac92585fc155357880b584c72c76d67257c ]]
work=$(mktemp -d "$HOME/book-w02-fix.XXXXXXXX")
export GIT_TERMINAL_PROMPT=0
unset AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH PYTHONPATH LD_LIBRARY_PATH ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION ROS_LOCALHOST_ONLY ROS_STATIC_PEERS
set +u; source /opt/ros/jazzy/setup.bash; set -u
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST ROS_DOMAIN_ID=$((90+RANDOM%12))
uploads=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
[[ "$(basename "$uploads")" == uploads && -d "$uploads/../workspace" ]]
out=$(mktemp -d "$uploads/../workspace/book_wsl2_reproducibility/evidence/w02-fix.XXXXXXXX")
printf 'BOOK_W02_TARGETED_FIX_V2\nEVIDENCE=%s\nDOMAIN=%s\nWORK=%s\nPIN=%s\n' "$out" "$ROS_DOMAIN_ID" "$work" "$PIN"
ps -eo comm= | awk 'tolower($0) ~ /gazebo|^gz$|gz-sim|rviz|turtlesim|mujoco|move_group|nav2|slam_toolbox/ {print}' > "$out/active_before.txt"
[[ ! -s "$out/active_before.txt" ]] || { echo BLOCKED_ACTIVE_STACK; exit 2; }
timeout 15s ros2 node list --no-daemon > "$out/graph_before.txt" 2>&1
[[ ! -s "$out/graph_before.txt" ]] || { echo BLOCKED_DOMAIN_NOT_EMPTY; exit 2; }
# Fetch exact corrective commit. Reuse the unchanged generated interfaces from R01.
mkdir "$work/repo"
cd "$work/repo"
git init -q
git remote add origin https://github.com/silverbjin/Pysical_AI_ROS2.git
git sparse-checkout init --cone
git sparse-checkout set Ch01/robot_ws/src/examples/rclpy/topics/minimal_publisher Ch02/ros2_ws/src/my_robot_system
timeout -k 5s 80s git -c credential.helper= fetch --depth=1 --filter=blob:none origin "$PIN" > "$out/fetch.log" 2>&1
timeout -k 5s 60s git -c credential.helper= checkout --detach FETCH_HEAD >> "$out/fetch.log" 2>&1
[[ "$(git rev-parse HEAD)" == "$PIN" && -z "$(git status --porcelain)" ]]
mkdir -p "$work/ch01/src" "$work/ch02/src"
cp -a Ch01/robot_ws/src/examples/rclpy/topics/minimal_publisher "$work/ch01/src/"
cp -a Ch02/ros2_ws/src/my_robot_system "$work/ch02/src/"
for n in ch01 ch02; do
  (
    cd "$work/$n"
    if [[ "$n" == ch02 ]]; then set +u; source "$prior/ch02/install/my_robot_interfaces/share/my_robot_interfaces/local_setup.bash"; set -u; fi
    timeout -k 5s 60s colcon build --symlink-install --executor sequential
  ) > "$out/build_$n.log" 2>&1 || { cat "$out/build_$n.log"; exit 1; }
  cat "$out/build_$n.log"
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
from action_msgs.msg import GoalStatus
from rclpy.action import ActionClient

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
def heartbeat():
    p,l=start('heartbeat','ros2','run','my_robot_controller','test_node')
    wait_for(lambda:len(re.findall(r'Heartbeat: \d+',log(l)))>=3)
    ensure(('my_robot_node','/') in node.get_node_names_and_namespaces(),'heartbeat node missing')
    return {'heartbeat_count':len(re.findall(r'Heartbeat: \d+',log(l)))}
def publisher():
    vals=recv(String,'/topic')
    p,l=start('publisher','ros2','run','examples_rclpy_minimal_publisher','publisher_member_function')
    wait_for(lambda:len(vals)>=3)
    ensure(all('Hello World' in m.data for m in vals[:3]),'unexpected payload')
    return {'received':[m.data for m in vals[:3]]}
def generated():
    p,l=start('generated','ros2','run','my_robot_controller','simple_controller')
    wait_for(lambda:p.poll() is not None,10)
    ensure(p.returncode==0,'generated entrypoint exit nonzero')
    return {'exit':p.returncode,'stdout':log(l).strip()}
def sensors():
    from my_robot_interfaces.msg import HardwareStatus
    vals=recv(HardwareStatus,'/hardware_status')
    p,l=start('joint','ros2','run','my_robot_system','joint_sensor')
    start('hardware','ros2','run','my_robot_system','hw_status_publisher')
    start('add','ros2','run','my_robot_system','add_two_ints_server')
    s=call(AddTwoInts,'/add_two_ints',AddTwoInts.Request(a=5,b=10))
    ensure(s.sum==15,'sum mismatch')
    wait_for(lambda:len(re.findall('Joint Angle:',log(l)))>=3 and len(vals)>=3)
    ensure(all(v.machine_id==101 and not v.temperature_warning and v.debug_message=='All Systems Nominal' for v in vals[:3]),'hardware values mismatch')
    ensure(('joint_sensor','/') in node.get_node_names_and_namespaces(),'joint_sensor not discovered')
    return {'sum':s.sum,'joint_logs':len(re.findall('Joint Angle:',log(l))),'hardware_samples':len(vals)}
def action_cases():
    from my_robot_interfaces.action import CountUntil
    start('action_server','ros2','run','my_robot_system','count_until_server')
    c=ActionClient(node,CountUntil,'/count_until')
    try:
        ensure(c.wait_for_server(timeout_sec=15),'action server unavailable')
        def goal(target,period,fb):
            f=c.send_goal_async(CountUntil.Goal(target_number=target,period=period),feedback_callback=lambda m:fb.append(m.feedback.current_number)); wait_for(f.done,10); return f.result()
        fb=[]; g=goal(5,1.0,fb); ensure(g.accepted,'valid goal rejected')
        f=g.get_result_async(); wait_for(f.done,15); a=f.result()
        ensure(a.status==GoalStatus.STATUS_SUCCEEDED and a.result.reached_number==5 and fb==[1,2,3,4,5],'valid action contract mismatch')
        ensure(not goal(0,1.0,[]).accepted,'invalid target accepted')
        ensure(not goal(5,-1.0,[]).accepted,'invalid period accepted')
        cf=[]; cg=goal(20,.5,cf); ensure(cg.accepted,'cancel goal rejected')
        wait_for(lambda:len(cf)>=2,10)
        cancel=cg.cancel_goal_async(); wait_for(cancel.done,10); ensure(len(cancel.result().goals_canceling)>0,'cancel not accepted')
        result=cg.get_result_async(); wait_for(result.done,10); cr=result.result()
        ensure(cr.status==GoalStatus.STATUS_CANCELED and cr.result.reached_number<20,'cancel contract mismatch')
        return {'feedback':fb,'reached':a.result.reached_number,'status':a.status,'invalid_rejected':2,'cancel_status':cr.status,'cancel_reached':cr.result.reached_number}
    finally: c.destroy()
def no_action():
    p,l=start('action_no_server','ros2','run','my_robot_system','count_until_client')
    wait_for(lambda:p.poll() is not None,15)
    ensure('Action server unavailable' in log(l),'missing-server failure not reported')
    return {'exit':p.returncode,'bounded_failure':True}
def no_spawn():
    p,l=start('spawn_no_server','ros2','run','my_robot_system','turtle_spawn_client')
    wait_for(lambda:p.poll() is not None,15)
    ensure('Service call failed:' in log(l),'missing-service failure not reported')
    return {'exit':p.returncode,'bounded_failure':True}
def turtle(mode_name):
    vals=recv(Pose,'/turtle1/pose')
    topic='/turtle1/cmd_vel' if mode_name=='normal' else '/cmd_vel_custom'
    cmds=recv(Twist,topic)
    if mode_name=='normal':
        start('normal_launch','ros2','launch','my_robot_system','my_turtle.launch.py')
    elif mode_name=='mismatch':
        start('mismatch_launch','ros2','launch','my_robot_system','remap_test.launch.py')
    else:
        start('fixed_launch','ros2','launch','my_robot_system','remap_fixed.launch.py')
    wait_for(lambda:len(vals)>=5 and len(cmds)>=3,20)
    start_pose=vals[0]; span=max(math.hypot(v.x-start_pose.x,v.y-start_pose.y) for v in vals)
    if mode_name=='mismatch':
        spin_for(2); span=max(math.hypot(v.x-start_pose.x,v.y-start_pose.y) for v in vals)
        ensure(span<.02,'mismatched remap unexpectedly moved')
    else:
        wait_for(lambda:max(math.hypot(v.x-start_pose.x,v.y-start_pose.y) for v in vals)>.10,10)
        span=max(math.hypot(v.x-start_pose.x,v.y-start_pose.y) for v in vals)
    pubs=node.get_publishers_info_by_topic(topic); subs=node.get_subscriptions_info_by_topic(topic)
    result={'pose_count':len(vals),'cmd_count':len(cmds),'xy_span_m':span,'pub_nodes':[p.node_name for p in pubs],'sub_nodes':[s.node_name for s in subs]}
    if mode_name=='normal':
        p,l=start('spawn','ros2','run','my_robot_system','turtle_spawn_client')
        wait_for(lambda:p.poll() is not None,15)
        ensure('Success! Spawning Turtle: robot_turtle' in log(l),'spawn name not confirmed')
        dup,dl=start('spawn_duplicate','ros2','run','my_robot_system','turtle_spawn_client')
        wait_for(lambda:dup.poll() is not None,15)
        ensure('Spawn rejected: server returned an empty name' in log(dl) and 'Success!' not in log(dl),'duplicate failure not reported correctly')
        call(Kill,'/kill',Kill.Request(name='robot_turtle'))
        p2,l2=start('spawn_after_kill','ros2','run','my_robot_system','turtle_spawn_client')
        wait_for(lambda:p2.poll() is not None,15)
        ensure('Success! Spawning Turtle: robot_turtle' in log(l2),'respawn failed')
        result['spawn']='name confirmed and kill/respawn';result['duplicate_log']=log(dl).strip()
    return result
def qos():
    start('qos_pub','ros2','run','my_robot_system','qos_test_node')
    p,rl=start('qos_reliable','ros2','run','my_robot_system','qos_compare_sub','--ros-args','-r','__node:=book_reliable','-p','reliability:=reliable')
    p,bl=start('qos_best_effort','ros2','run','my_robot_system','qos_compare_sub','--ros-args','-r','__node:=book_best_effort','-p','reliability:=best_effort')
    wait_for(lambda:log(bl).count('Received frame:')>=3,20)
    wait_for(lambda:any(p.qos_profile.reliability==ReliabilityPolicy.BEST_EFFORT for p in node.get_publishers_info_by_topic('/video_stream')),10)
    ensure('Received frame:' not in log(rl),'incompatible reliable subscriber received frame')
    subs=node.get_subscriptions_info_by_topic('/video_stream')
    ensure(any(s.node_name=='book_reliable' and s.qos_profile.reliability==ReliabilityPolicy.RELIABLE for s in subs),'reliable endpoint not discovered')
    return {'best_effort_received':log(bl).count('Received frame:'),'reliable_received':0,'endpoint_incompatible':True}
try:
    if mode=='ch01':
        run_case('publisher',publisher)
    elif mode=='generated':run_case('generated_entry',generated)
    else:
        run_case('sensor_service_interfaces',sensors)
        for n in ['normal','mismatch','fixed']:run_case('turtle_'+n,lambda n=n:turtle(n))
        run_case('qos',qos)
finally:
    for p,fp,path in reversed(owned):stop(p,fp,path)
    node.destroy_node()
    if rclpy.ok():rclpy.shutdown()
    (out/(mode+'_result.json')).write_text(json.dumps({'cases':results,'cleanup':cleanup},indent=2,ensure_ascii=True)+'\n')
    print('CASE_COUNTS',mode,len(results),sum(v['status']=='PASS' for v in results.values()),flush=True)
PY
# Validate embedded Python syntax before launching any lab process.
python3 -c 'import ast,sys;ast.parse(open(sys.argv[1]).read())' "$out/probe.py"
rc=0
for n in ch01 ch02; do
  (
    set +u; source "$work/$n/install/setup.bash"; set -u
    if [[ "$n" == ch01 ]]; then [[ "$(ros2 pkg prefix examples_rclpy_minimal_publisher)" == "$work/ch01/install/examples_rclpy_minimal_publisher" ]]; else [[ "$(ros2 pkg prefix my_robot_system)" == "$work/ch02/install/my_robot_system" ]]; fi
    timeout -k 12s 150s /usr/bin/python3 "$out/probe.py" "$out" "$n"
  ) > "$out/$n.probe.log" 2>&1 || rc=1
  cat "$out/$n.probe.log"
done
timeout 15s ros2 node list --no-daemon > "$out/graph_after.txt" 2>&1 || rc=1
[[ ! -s "$out/graph_after.txt" ]] || rc=1
python3 - "$out" <<'PY' || rc=1
import pathlib,json,sys
p=pathlib.Path(sys.argv[1]); expected={'ch01':1,'ch02':5}
for n,count in expected.items():
    x=json.loads((p/(n+'_result.json')).read_text())
    assert len(x['cases'])==count and all(v['status']=='PASS' for v in x['cases'].values()), n+' function failure'
    assert all(c['rc']==0 and not c['forced'] and not c['traceback'] and not c['residual'] for c in x['cleanup']), n+' shutdown failure'
PY
(cd "$out" && find . -maxdepth 1 -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 -r sha256sum > SHA256SUMS)
cat "$out/SHA256SUMS"
printf 'W02_CUSTOM_FINAL_RC=%s; FRESH_OS_NOT_RUN\n' "$rc"
exit "$rc"
