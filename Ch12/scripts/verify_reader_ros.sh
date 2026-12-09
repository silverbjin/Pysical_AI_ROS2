#!/usr/bin/env bash
# Normal chapter 12 reader lab verification; not a remote execution agent.
set -eo pipefail
umask 077
if [[ $# -ne 7 ]]; then
  echo "Usage: bash verify_reader_ros.sh REPO SOURCE_SHA VENV BUNDLE NEW_EMPTY_EVIDENCE MANIFEST_SHA256 BEST_SHA256" >&2
  exit 2
fi
REPO=$(realpath -e "$1")
PIN=$2
VENV=$(realpath -e "$3")
BUNDLE=$(realpath -e "$4")
OUT=$(realpath -e "$5")
MANIFEST_HASH=$6
BEST_HASH=$7
[[ $PIN =~ ^[0-9a-f]{40}$ && $MANIFEST_HASH =~ ^[0-9a-f]{64}$ && $BEST_HASH =~ ^[0-9a-f]{64}$ ]]
[[ -d "$OUT" && -w "$OUT" && -z $(ls -A "$OUT") ]]
[[ $(git -C "$REPO" rev-parse HEAD) == "$PIN" ]]
git -C "$REPO" diff --quiet HEAD --
[[ -r "$VENV/bin/activate" && -r "$REPO/Ch11/ros2_ws/install/setup.bash" ]]
trap 'rc=$?; printf "%s\n" "$rc" > "$OUT/exit_code.txt"; (cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 -r sha256sum) > "$OUT/SHA256SUMS"; printf "W07_ROS_RC=%s\nEVIDENCE=%s\n" "$rc" "$OUT"' EXIT
printf '%s\n' "$PIN" > "$OUT/source_pin.txt"
(cd "$BUNDLE" && printf '%s  manifest.json\n%s  best_model/best_model.zip\n' "$MANIFEST_HASH" "$BEST_HASH" | sha256sum -c -) | tee "$OUT/model-hash.log"
cd "$REPO"
source "$VENV/bin/activate"
unset AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH PYTHONPATH LD_LIBRARY_PATH ROS_STATIC_PEERS ROS_LOCALHOST_ONLY
source /opt/ros/jazzy/setup.bash
source Ch11/ros2_ws/install/setup.bash
export ROS_DOMAIN_ID=89 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST PYTHONNOUSERSITE=1
export ROS_LOG_DIR="$OUT/ros-logs"
ros2 node list --no-daemon > "$OUT/graph-before-build.txt"
test ! -s "$OUT/graph-before-build.txt"
python -c 'import numpy, torch, rclpy; assert numpy.__version__=="1.26.4" and torch.__version__=="2.5.1+cpu"'
(cd Ch12/ros2_ws && colcon build --symlink-install --executor sequential --packages-select quadruped_rl_ros) 2>&1 | tee "$OUT/build-ch12.log"
source Ch12/scripts/ros_env.sh
ros2 pkg prefix my_quadruped_bot | tee "$OUT/ch11-prefix.txt"
ros2 pkg prefix quadruped_rl_ros | tee "$OUT/ch12-prefix.txt"
[[ $(cat "$OUT/ch11-prefix.txt") == "$REPO/Ch11/ros2_ws/install/"* ]]
[[ $(cat "$OUT/ch12-prefix.txt") == "$REPO/Ch12/ros2_ws/install/"* ]]
python - "$REPO" <<'PY' | tee "$OUT/shutdown-module-check.log"
import hashlib, pathlib, sys
from quadruped_rl_ros import shutdown, rl_controller, mujoco_bridge
base=pathlib.Path(sys.argv[1])/'Ch12/ros2_ws/src/quadruped_rl_ros/quadruped_rl_ros'
for module in (shutdown, rl_controller, mujoco_bridge):
    installed=pathlib.Path(module.__file__)
    expected=base/installed.name
    assert installed.read_bytes()==expected.read_bytes(), str(installed)
    print(installed.name, hashlib.sha256(installed.read_bytes()).hexdigest())
PY
FAILED=0
for backend in mujoco gazebo; do
  ros2 node list --no-daemon > "$OUT/$backend-graph-before.txt"
  test ! -s "$OUT/$backend-graph-before.txt"
  rc=0
  python Ch12/scripts/verify_ros_integration.py --backend "$backend" --bundle "$BUNDLE" --output "$OUT/$backend" 2>&1 | tee "$OUT/$backend-console.log" || rc=$?
  printf '%s\n' "$rc" > "$OUT/$backend-rc.txt"
  ros2 node list --no-daemon > "$OUT/$backend-graph-after.txt"
  test ! -s "$OUT/$backend-graph-after.txt"
  if (( rc != 0 )); then
    FAILED=1
    if test -f "$OUT/$backend/launch.log"; then cat "$OUT/$backend/launch.log"; fi
  fi
done
test "$FAILED" -eq 0
printf 'W07_ROS_READER_COMPLETE\n' | tee "$OUT/completed.txt"
