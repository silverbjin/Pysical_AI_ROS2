#!/usr/bin/env bash
# G06 actual dynamic gait; one scenario per process, existing pinned image, owned groups only.
set -Eeuo pipefail
ROOT="${CH10_ROOT:-/work}"
SCENARIO="$1"
OUT="$ROOT/ci-results/ch10/g06/$SCENARIO"
mkdir -p "$OUT"
case "$SCENARIO" in preview) export ROS_DOMAIN_ID=93 ;; mission) export ROS_DOMAIN_ID=94 ;; *) exit 2 ;; esac
export GZ_IP=127.0.0.1
if [[ "${CH10_GUI:-0}" == 1 ]];then
  unset ROS_LOCALHOST_ONLY ROS_STATIC_PEERS
  export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST QT_QPA_PLATFORM=xcb
  test -n "${DISPLAY:-}"
else
  export ROS_LOCALHOST_ONLY=1 QT_QPA_PLATFORM=offscreen LIBGL_ALWAYS_SOFTWARE=1
fi
export GZ_PARTITION="ch10_g06_${GITHUB_RUN_ID:-local}_${SCENARIO}_$$"
WS="$ROOT/Ch10/ros2_ws"
PKG="$WS/src/my_quadruped_bot"
set +u; source /opt/ros/jazzy/setup.bash; source "$WS/install/setup.bash"; set -u
OWNED=()
NAMES=()
STAGE=INIT
stage(){ STAGE="$1"; echo "STAGE=$STAGE" | tee -a "$OUT/stages.log"; }
start(){
  local name="$1";shift
  setsid python3 -c 'import os,signal,sys;signal.signal(signal.SIGINT,signal.SIG_DFL);os.execvp(sys.argv[1],sys.argv[1:])' "$@" > "$OUT/$name.log" 2>&1 &
  OWNED+=("$!");NAMES+=("$name")
}
alive(){ ps -eo pgid=,stat= | awk -v g="$1" '$1==g && $2 !~ /^Z/ {a=1} END {exit !a}'; }
cleanup(){
  local rc="$?" red=0 remaining=0 i pid
  trap - EXIT
  set +e
  timeout 10s gz service -s /server_control --reqtype gz.msgs.ServerControl --reptype gz.msgs.Boolean --timeout 6000 --req 'stop: true' > "$OUT/server_stop.log" 2>&1
  for ((i=${#OWNED[@]}-1;i>=0;i--)); do
    pid="${OWNED[$i]}"
    if alive "$pid";then kill -INT -- "-$pid" 2>/dev/null;fi
    for _ in $(seq 1 25);do alive "$pid" || break;sleep .2;done
    if alive "$pid";then red=1;kill -TERM -- "-$pid" 2>/dev/null;fi
    for _ in $(seq 1 15);do alive "$pid" || break;sleep .2;done
    if alive "$pid";then red=1;kill -KILL -- "-$pid" 2>/dev/null;fi
    wait "$pid" 2>/dev/null
    if alive "$pid";then remaining=1;fi
  done
  if [[ "$remaining" == 1 && "$rc" == 0 ]];then rc=75;fi
  python3 - "$OUT/lifecycle.json" "$STAGE" "$rc" "$red" "$remaining" <<'PY'
import json,sys
from pathlib import Path
Path(sys.argv[1]).write_text(json.dumps(dict(last_stage=sys.argv[2],exit_code=int(sys.argv[3]),
    shutdown_diagnostic_red=bool(int(sys.argv[4])),remaining_owned_groups=bool(int(sys.argv[5]))),indent=2)+'\n')
PY
  exit "$rc"
}
trap cleanup EXIT
trap 'exit 130' INT TERM
stage GENERATE_TEST_FIXTURE
python3 "$ROOT/Ch10/qa/recovery/prepare_physics_fixture.py" --urdf "$ROOT/ci-results/ch10/robot.urdf" \
  --world "$PKG/worlds/empty_world.sdf" --out "$OUT" --scenario gait
MODEL="$(cat "$OUT/model_path.txt")"
Z=.5
stage START_GAZEBO
if [[ "${CH10_GUI:-0}" == 1 ]];then
  start gazebo gz sim -r -v 2 "$OUT/measurement_world.sdf"
else
  start gazebo gz sim -s -r -v 2 "$OUT/measurement_world.sdf"
fi
ready=0
for _ in $(seq 1 35);do
  if timeout 4s gz service -l | grep -Fxq /world/my_empty_world/create;then ready=1;break;fi
  sleep .3
done
test "$ready" = 1
if [[ "${CH10_GUI:-0}" == 1 ]];then
  stage GUI_WINDOW
  window_ready=0
  for _ in $(seq 1 30);do
    timeout 5s xwininfo -root -tree > "$OUT/gui_windows.txt" 2>&1 || true
    if grep -qi 'Gazebo' "$OUT/gui_windows.txt";then window_ready=1;break;fi
    sleep .4
  done
  test "$window_ready" = 1
fi
stage SPAWN
timeout 40s ros2 run ros_gz_sim create -world my_empty_world -name my_quadruped -file "$MODEL" -z "$Z" 2>&1 | tee "$OUT/spawn.log"
grep -q 'Entity creation successful' "$OUT/spawn.log"
stage BRIDGES
start command_bridge ros2 run ros_gz_bridge parameter_bridge --ros-args -r __node:=ch10_command_bridge -p config_file:="$PKG/config/ros_gz_bridge.yaml"
start qa_bridge ros2 run ros_gz_bridge parameter_bridge \
  '/model/my_quadruped/odometry@nav_msgs/msg/Odometry[gz.msgs.Odometry' \
  '/model/my_quadruped/pose@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V' \
  '/world/my_empty_world/model/ground_plane/link/link/sensor/book_ch10_ground_contact/contact@ros_gz_interfaces/msg/Contacts[gz.msgs.Contacts' \
  --ros-args -r __node:=ch10_qa_bridge -r /model/my_quadruped/odometry:=/qa/ground_truth \
  -r /model/my_quadruped/pose:=/qa/link_poses \
  -r /world/my_empty_world/model/ground_plane/link/link/sensor/book_ch10_ground_contact/contact:=/qa/contacts
timeout 25s ros2 topic echo /joint_states sensor_msgs/msg/JointState --once > "$OUT/joint_ready.txt"
timeout 15s ros2 topic echo /clock rosgraph_msgs/msg/Clock --once > "$OUT/clock_ready.txt"
gz topic -l > "$OUT/gz_topics.txt"
stage START_OBSERVER
start observer python3 "$ROOT/Ch10/qa/recovery/verify_g06_gait.py" --scenario "$SCENARIO" --urdf "$ROOT/ci-results/ch10/robot.urdf" --out "$OUT"
observer_pid="${OWNED[-1]}"
sleep 1
stage START_ORIGINAL_ENTRYPOINT
if [[ "$SCENARIO" == preview ]];then
  start controller ros2 run my_quadruped_bot trot_gait_preview --ros-args -p gait_period:=0.8 -p step_height:=0.07 -p locomotion_crouch:=0.06 -p locomotion_x_bias:=0.15
else
  start controller ros2 run my_quadruped_bot trot_controllerFSM --ros-args -p gait_period:=0.8 -p step_height:=0.07 -p locomotion_crouch:=0.06 -p locomotion_x_bias:=0.15
fi
stage PHYSICAL_OBSERVATION
wait "$observer_pid"
cat "$OUT/observer.log"
stage PHYSICAL_SCOPE_PASS
