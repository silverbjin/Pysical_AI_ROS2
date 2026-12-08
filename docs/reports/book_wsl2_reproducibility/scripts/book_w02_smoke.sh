#!/usr/bin/env bash
# Admission candidate: read-only disk/ABI checks and isolated installed ROS demos.
# No installation, clone, system configuration, or physical robot connection.
set -Eeuo pipefail
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1
unset AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH PYTHONPATH LD_LIBRARY_PATH ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION ROS_LOCALHOST_ONLY ROS_STATIC_PEERS
[[ -r /opt/ros/jazzy/setup.bash ]] || { echo 'BLOCKED_JAZZY'; exit 2; }
set +u; source /opt/ros/jazzy/setup.bash; set -u
[[ "$ROS_DISTRO" == jazzy && -n "${DISPLAY:-}" ]] || { echo 'BLOCKED_JAZZY_OR_DISPLAY'; exit 2; }
for c in timeout setsid ps df mktemp ros2 sha256sum find sort xargs; do command -v "$c" >/dev/null || { echo "BLOCKED_TOOL=$c"; exit 2; }; done
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST ROS_DOMAIN_ID=$((90+RANDOM%12))
upload_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
[[ "$(basename "$upload_dir")" == uploads && -d "$upload_dir/../workspace" ]] || { echo 'BLOCKED_EVIDENCE_ROOT'; exit 2; }
base="$upload_dir/../workspace/book_wsl2_reproducibility/evidence"; mkdir -p "$base"
out=$(mktemp -d "$base/w02-smoke.XXXXXXXX")
printf 'BOOK_W02_CANDIDATE\nEVIDENCE=%s\nDOMAIN=%s\n' "$out" "$ROS_DOMAIN_ID"
owned=()
stop_owned() {
  local p="$1" i rc=0 child_rc=0
  if kill -0 -- "-$p" 2>/dev/null; then
    kill -INT -- "-$p" 2>/dev/null || true
    for ((i=0;i<25;i++)); do kill -0 -- "-$p" 2>/dev/null || break; sleep .2; done
    if kill -0 -- "-$p" 2>/dev/null; then
      rc=1; kill -TERM -- "-$p" 2>/dev/null || true
      for ((i=0;i<15;i++)); do kill -0 -- "-$p" 2>/dev/null || break; sleep .2; done
    fi
    if kill -0 -- "-$p" 2>/dev/null; then
      rc=1; kill -KILL -- "-$p" 2>/dev/null || true; sleep .2
    fi
  fi
  wait "$p" 2>/dev/null || child_rc=$?
  if kill -0 -- "-$p" 2>/dev/null; then rc=1; fi
  printf 'OWNED_PGID=%s CLEANUP=%s CHILD_RC=%s\n' "$p" "$rc" "$child_rc"
  return "$rc"
}
finish() {
  local rc=$? p; trap - EXIT; set +e
  for p in "${owned[@]}"; do stop_owned "$p" || rc=1; done
  timeout 15s ros2 node list --no-daemon > "$out/graph_after.txt" 2>&1
  local graph_rc=$?
  if [[ "$graph_rc" != 0 || -s "$out/graph_after.txt" ]]; then rc=1; fi
  printf 'FINAL_RC=%s GRAPH_RC=%s\n' "$rc" "$graph_rc"
  for f in disk.txt versions.txt graph_before.txt talker.log listener.log pose.log spawn.log rotate.log window.txt graph_after.txt; do
    [[ ! -f "$out/$f" ]] || { printf '\n--- %s ---\n' "$f"; tail -n 24 "$out/$f"; }
  done
  (cd "$out" && find . -maxdepth 1 -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 -r sha256sum > SHA256SUMS) || rc=1
  cat "$out/SHA256SUMS"
  printf 'FINAL_RC=%s; GUI_VISUAL_USER_REVIEW_NOT_RUN; FRESH_OS_NOT_RUN\n' "$rc"
  exit "$rc"
}
start_owned() {
  local name="$1"; shift
  setsid "$@" > "$out/$name.log" 2>&1 &
  local p=$! pgid i
  for ((i=0;i<20;i++)); do
    pgid=$(ps -o pgid= -p "$p" | tr -d '[:space:]') || true
    [[ "$pgid" != "$p" ]] || break
    kill -0 "$p" 2>/dev/null || break
    sleep .1
  done
  if [[ "$pgid" != "$p" ]]; then
    # Never signal an unverified group. Terminate only the direct child.
    kill -TERM "$p" 2>/dev/null || true
    wait "$p" 2>/dev/null || true
    echo "BLOCKED_PROCESS_GROUP=$name"; return 1
  fi
  owned+=("$p")
}
# Reject occupied domain and active robot stack before starting any process.
ps -eo comm= | awk 'tolower($0) ~ /gazebo|^gz$|gz-sim|rviz|turtlesim|mujoco|move_group|nav2|slam_toolbox/ {print}' > "$out/active_before.txt"
[[ ! -s "$out/active_before.txt" ]] || { echo BLOCKED_ACTIVE_ROBOT_STACK; cat "$out/active_before.txt"; exit 2; }
timeout 15s ros2 node list --no-daemon > "$out/graph_before.txt" 2>&1
[[ ! -s "$out/graph_before.txt" ]] || { echo 'BLOCKED_DOMAIN_NOT_EMPTY'; cat "$out/graph_before.txt"; exit 2; }
trap finish EXIT
trap 'exit 130' INT TERM
# Corrected df syntax; WSL home filesystem, not Windows volume.
df -k --output=avail,target "$HOME" | tee "$out/disk.txt"
/usr/bin/python3 -c 'import rclpy, numpy; print("rclpy_import=OK numpy="+numpy.__version__)' | tee "$out/versions.txt"
for pkg in demo_nodes_cpp demo_nodes_py turtlesim; do timeout 12s ros2 pkg prefix "$pkg" | tee -a "$out/versions.txt"; done
start_owned talker ros2 run demo_nodes_cpp talker
start_owned listener ros2 run demo_nodes_py listener
# Compare actual published/received message IDs, no hard wall-rate requirement.
for ((i=0;i<30;i++)); do
  if /usr/bin/python3 - "$out" <<'PY'
import pathlib,re,sys
p=pathlib.Path(sys.argv[1]); a,b=[set(re.findall(r'Hello World: (\d+)',(p/f).read_text(errors='replace'))) for f in ('talker.log','listener.log')]
if len(a&b)<3: sys.exit(1)
print('DDS_MATCHED_COUNT='+str(len(a&b)))
PY
  then break; fi
  sleep 1
  [[ "$i" != 29 ]] || { echo 'DDS_MATCH_FAIL'; exit 1; }
done
start_owned turtlesim ros2 run turtlesim turtlesim_node
for ((i=0;i<5;i++)); do
  timeout 12s ros2 topic echo /turtle1/pose --once >> "$out/pose.log" 2>&1
done
[[ $(grep -c '^x:' "$out/pose.log") -ge 5 ]] || { echo 'POSE_SAMPLE_FAIL'; exit 1; }
timeout 20s ros2 service call /spawn turtlesim/srv/Spawn "{x: 5.0, y: 5.0, theta: 0.0, name: 'lab_turtle'}" > "$out/spawn.log" 2>&1
grep -E 'name[=:].*lab_turtle' "$out/spawn.log" >/dev/null
timeout 25s ros2 action send_goal /turtle1/rotate_absolute turtlesim/action/RotateAbsolute '{theta: 1.57}' --feedback > "$out/rotate.log" 2>&1
grep -qi 'SUCCEEDED' "$out/rotate.log"
if command -v xwininfo >/dev/null; then
  timeout 10s xwininfo -root -tree > "$out/window.txt" 2>&1 || true
  if grep -qi turtlesim "$out/window.txt"; then echo 'TURTLESIM_X11_WINDOW_OBSERVED'; else echo 'TURTLESIM_X11_WINDOW_NOT_VERIFIED'; fi
else echo 'XWININFO_NOT_INSTALLED'; fi
printf 'W02_INSTALLED_DDS_TURTLESIM_FUNCTION_CANDIDATE_PASS\n'
