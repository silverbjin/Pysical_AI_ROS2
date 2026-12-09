#!/usr/bin/env bash
# Final fixed-SHA native WSL2. No install/sudo/global changes. Existing agent upload path only.
set -Eeuo pipefail
PIN="${1:?exact accepted source SHA required}"
MODE="${2:?foundation|repair_foundation|dynamic|force required}"
BASE="${3:?dedicated absolute workspace root required}"
[[ "$PIN" =~ ^[0-9a-f]{40}$ && "$BASE" == /* && "$MODE" =~ ^(foundation|repair_foundation|dynamic|force)$ ]]
export LC_ALL=C GIT_TERMINAL_PROMPT=0 PYTHONDONTWRITEBYTECODE=1
unset AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH PYTHONPATH LD_LIBRARY_PATH ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION ROS_LOCALHOST_ONLY ROS_STATIC_PEERS MPLBACKEND
set +u; source /opt/ros/jazzy/setup.bash; set -u
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST ROS_DOMAIN_ID=97 GZ_IP=127.0.0.1
export GZ_PARTITION="ch10_native_${PIN:0:12}_${MODE}_$$" QT_QPA_PLATFORM=xcb
export CH10_GUI=1 RUN_SOURCE_SHA="$PIN"
test -n "${DISPLAY:-}"
mkdir -p "$BASE"; BASE="$(realpath "$BASE")"
[[ "$BASE" != / && "$BASE" != "$HOME" ]]
ROOT="$BASE/repo-$PIN"; EVID="$BASE/evidence-$PIN-$MODE"
test ! -e "$EVID"; mkdir "$EVID"
exec > >(tee "$EVID/console.log") 2>&1
export CH10_ROOT="$ROOT"
export CMAKE_BUILD_PARALLEL_LEVEL=2 MAKEFLAGS=-j2
viewer_pid=""
active(){ ps -eo comm= | awk 'tolower($0) ~ /gazebo|^gz$|gz-sim|rviz|turtlesim|mujoco|move_group|nav2|slam_toolbox/ {print}'; }
finish(){
  rc=$?;trap - EXIT;set +e
  if [[ -n "$viewer_pid" ]];then
    kill -TERM -- "-$viewer_pid" 2>/dev/null
    wait "$viewer_pid" 2>/dev/null
  fi
  # Preserve partial raw scenario files even when the first case fails.
  case "$MODE" in
    foundation|repair_foundation) [[ ! -d "$ROOT/ci-results/ch10/g05" ]] || cp -a "$ROOT/ci-results/ch10/g05" "$EVID/" ;;
    dynamic) for case_name in preview mission;do
        [[ ! -d "$ROOT/ci-results/ch10/g06/$case_name" ]] || cp -a "$ROOT/ci-results/ch10/g06/$case_name" "$EVID/"
      done ;;
    force) for case_name in force10 force50;do
        [[ ! -d "$ROOT/ci-results/ch10/g06/$case_name" ]] || cp -a "$ROOT/ci-results/ch10/g06/$case_name" "$EVID/"
      done ;;
  esac
  # Record all relevant ROS domains even on an early scenario failure.
  for domain in 91 92 93 94 95 96 97;do
    if ! ROS_DOMAIN_ID="$domain" timeout 8s ros2 node list --no-daemon > "$EVID/graph_after_domain_$domain.txt" 2>&1;then rc=75;fi
    if [[ -s "$EVID/graph_after_domain_$domain.txt" ]];then rc=75;fi
  done
  active > "$EVID/active_after.txt"
  if [[ -s "$EVID/active_after.txt" ]];then rc=75;fi
  (cd "$EVID";find . -type f ! -name SHA256SUMS ! -name console.log -print0 | sort -z | xargs -0 -r sha256sum > SHA256SUMS)
  printf 'G08_MODE=%s RC=%s SOURCE=%s\n' "$MODE" "$rc" "$PIN"
  exit "$rc"
}
trap finish EXIT
trap 'exit 130' INT TERM
active > "$EVID/active_before.txt";test ! -s "$EVID/active_before.txt"
timeout 15s ros2 node list --no-daemon > "$EVID/graph_before.txt" 2>&1;test ! -s "$EVID/graph_before.txt"
uname -a > "$EVID/uname.txt";cat /etc/os-release > "$EVID/os-release.txt"
gz sim --version > "$EVID/gz_version.txt" 2>&1
printf 'ROS_DISTRO=%s\nDISPLAY=%s\nWAYLAND_DISPLAY=%s\n' "$ROS_DISTRO" "$DISPLAY" "${WAYLAND_DISPLAY:-}" > "$EVID/env.txt"
timeout 10s xwininfo -root -tree > "$EVID/windows_before.txt"
! grep -qi Gazebo "$EVID/windows_before.txt"
if [[ "$MODE" == foundation || "$MODE" == repair_foundation ]];then
  test ! -e "$ROOT";mkdir "$ROOT";cd "$ROOT"
  git init -q;git remote add origin https://github.com/silverbjin/Pysical_AI_ROS2.git
  git sparse-checkout init --no-cone;git sparse-checkout set '/Ch10/'
  timeout -k 5s 90s git -c credential.helper= fetch --depth=1 --filter=blob:none origin "$PIN"
  timeout -k 5s 90s git -c credential.helper= checkout --detach FETCH_HEAD
  test "$(git rev-parse HEAD)" = "$PIN";test -z "$(git status --porcelain)"
  mkdir -p "$ROOT/ci-results/ch10"
  xacro Ch10/ros2_ws/src/my_quadruped_bot/urdf/robot.urdf.xacro > "$ROOT/ci-results/ch10/robot.urdf"
  check_urdf "$ROOT/ci-results/ch10/robot.urdf" | tee "$EVID/check_urdf.txt"
  cd "$ROOT/Ch10/ros2_ws"
  timeout -k 5s 45s rosdep check --from-paths src --ignore-src --rosdistro jazzy | tee "$EVID/rosdep.log"
  timeout -k 8s 180s colcon build --symlink-install --executor sequential --packages-up-to my_quadruped_bot | tee "$EVID/build.log"
  printf '%s\n' "$PIN" > "$BASE/build-pin.txt"
else
  cd "$ROOT"
  test "$(git rev-parse HEAD)" = "$PIN"
  git diff --quiet HEAD --
  test "$(cat "$BASE/build-pin.txt")" = "$PIN"
fi
cd "$ROOT/Ch10/ros2_ws"
set +u;source install/setup.bash;set -u
test "$(ros2 pkg prefix my_quadruped_bot)" = "$ROOT/Ch10/ros2_ws/install/my_quadruped_bot"
ros2 pkg executables my_quadruped_bot > "$EVID/entrypoints.txt"
sha256sum "$ROOT/ci-results/ch10/robot.urdf" > "$EVID/urdf.sha256"
cd "$ROOT"
case "$MODE" in
 repair_foundation)
   # The single-leg node, viewers, geometry and phase CLI are unchanged.
   # The shared feedback adapter affects original 50Hz and stand only.
   timeout -k 15s 210s python3 Ch10/qa/recovery/verify_native_gui.py --out "$EVID/original_gui"
   timeout --signal=TERM --kill-after=15s 200s bash Ch10/qa/recovery/run_g05_physics.sh stand
   ;;
 foundation)
   timeout -k 15s 210s python3 Ch10/qa/recovery/verify_native_gui.py --out "$EVID/original_gui"
   timeout 15s ros2 run my_quadruped_bot gait_planner | tee "$EVID/gait_cli.log"
   grep -Fq FL "$EVID/gait_cli.log"
   # Viewer verification: headless callbacks/PNG evidence already joined; actual
   # native window here is separate and must not be replaced by Agg.
   cd "$ROOT/Ch10/ros2_ws"
   for script in test_ik.py test_ik_interactive.py test_trajectory.py;do
     output="$EVID/${script%.py}_gui.log"
     timeout 5s xwininfo -root -tree > "$EVID/${script%.py}_before_windows.txt"
     setsid python3 "$script" > "$output" 2>&1 & pid=$!;viewer_pid="$pid"
     found=0
     for _ in $(seq 1 20);do
       kill -0 "$pid" 2>/dev/null || break
       timeout 5s xwininfo -root -tree > "$EVID/${script%.py}_windows.txt"
       # Only a new window relative to the pre-launch snapshot counts.
       if bash "$ROOT/Ch10/qa/recovery/has_new_viewer_window.sh" "$EVID/${script%.py}_before_windows.txt" "$EVID/${script%.py}_windows.txt" > "$EVID/${script%.py}_new_window.txt";then
         found=1;break
       fi
       sleep .3
     done
     kill -TERM -- "-$pid" 2>/dev/null || true
     wait "$pid" || true
     if ps -eo pgid=,stat= | awk -v g="$pid" '$1==g && $2 !~ /^Z/ {a=1} END {exit !a}';then
       kill -KILL -- "-$pid" 2>/dev/null || true
       exit 75
     fi
     viewer_pid=""
     test "$found" = 1
   done
   cd "$ROOT"
   timeout --signal=TERM --kill-after=15s 200s bash Ch10/qa/recovery/run_g05_physics.sh single
   timeout --signal=TERM --kill-after=15s 200s bash Ch10/qa/recovery/run_g05_physics.sh stand
   ;;
 dynamic)
   timeout --signal=TERM --kill-after=15s 250s bash Ch10/qa/recovery/run_g06_gait.sh preview
   timeout --signal=TERM --kill-after=15s 250s bash Ch10/qa/recovery/run_g06_gait.sh mission
   ;;
 force)
   timeout --signal=TERM --kill-after=15s 250s bash Ch10/qa/recovery/run_g06_disturbance.sh force10
   timeout --signal=TERM --kill-after=15s 250s bash Ch10/qa/recovery/run_g06_disturbance.sh force50
   ;;
esac
timeout 15s ros2 node list --no-daemon > "$EVID/graph_after.txt" 2>&1
test ! -s "$EVID/graph_after.txt"
