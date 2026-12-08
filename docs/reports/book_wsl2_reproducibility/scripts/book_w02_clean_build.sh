#!/usr/bin/env bash
# W02 native clean workspace build; no apt/pip/sudo or changes to existing checkout.
set -Eeuo pipefail
export LC_ALL=C GIT_TERMINAL_PROMPT=0 PYTHONDONTWRITEBYTECODE=1
PIN=1931cac92585fc155357880b584c72c76d67257c
unset AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH PYTHONPATH LD_LIBRARY_PATH ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION ROS_LOCALHOST_ONLY ROS_STATIC_PEERS
set +u; source /opt/ros/jazzy/setup.bash; set -u
[[ "$ROS_DISTRO" == jazzy ]]
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST ROS_DOMAIN_ID=$((90+RANDOM%12))
uploads=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
[[ "$(basename "$uploads")" == uploads && -d "$uploads/../workspace" ]]
base="$uploads/../workspace/book_wsl2_reproducibility/evidence"
mkdir -p "$base"
out=$(mktemp -d "$base/w02-build.XXXXXXXX")
work=$(mktemp -d "$HOME/book-w02-build.XXXXXXXX")
printf 'BOOK_W02_BUILD_V1\nWORK=%s\nEVIDENCE=%s\nPIN=%s\n' "$work" "$out" "$PIN"
finish() {
  local rc=$?; trap - EXIT; set +e
  for f in fetch.log pin.txt rosdep_ch01.log rosdep_ch02.log build_ch01.log build_ch02.log build_generated.log interfaces.log; do
    [[ ! -f "$out/$f" ]] || { printf '\n--- %s ---\n' "$f"; tail -n 30 "$out/$f"; }
  done
  (cd "$out" && find . -maxdepth 1 -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 -r sha256sum > SHA256SUMS) || rc=1
  cat "$out/SHA256SUMS"
  printf 'BUILD_FINAL_RC=%s; FRESH_OS_NOT_RUN\n' "$rc"
  exit "$rc"
}
trap finish EXIT
trap 'exit 130' INT TERM
# No other robot stack on this host; no other workspace or process cleanup.
ps -eo comm= | awk 'tolower($0) ~ /gazebo|^gz$|gz-sim|rviz|turtlesim|mujoco|move_group|nav2|slam_toolbox/ {print}' > "$out/active_before.txt"
[[ ! -s "$out/active_before.txt" ]] || { echo BLOCKED_ACTIVE_STACK; exit 2; }
mkdir "$work/repo"
cd "$work/repo"
git init -q
git remote add origin https://github.com/silverbjin/Pysical_AI_ROS2.git
git sparse-checkout init --cone
git sparse-checkout set Ch01/robot_ws/src/my_robot_controller Ch01/robot_ws/src/examples/rclpy/topics/minimal_publisher Ch02/ros2_ws/src/my_robot_interfaces Ch02/ros2_ws/src/my_robot_system
timeout -k 5s 95s git -c credential.helper= fetch --depth=1 --filter=blob:none origin "$PIN" > "$out/fetch.log" 2>&1
timeout -k 5s 95s git -c credential.helper= checkout --detach FETCH_HEAD >> "$out/fetch.log" 2>&1
git rev-parse HEAD > "$out/pin.txt"
[[ "$(cat "$out/pin.txt")" == "$PIN" ]]
[[ -z "$(git status --porcelain)" ]]
mkdir -p "$work/ch01/src" "$work/ch02/src" "$work/generated/src"
cp -a Ch01/robot_ws/src/my_robot_controller Ch01/robot_ws/src/examples/rclpy/topics/minimal_publisher "$work/ch01/src/"
cp -a Ch02/ros2_ws/src/my_robot_interfaces Ch02/ros2_ws/src/my_robot_system "$work/ch02/src/"
printf 'SOURCE_TREE_CLEAN_AND_PIN_MATCH\n'
export CMAKE_BUILD_PARALLEL_LEVEL=2 MAKEFLAGS=-j2
# Read-only rosdep check; missing/stale cache is separate from actual build.
for n in ch01 ch02; do
  cd "$work/$n"
  timeout -k 5s 25s rosdep check --from-paths src --ignore-src --rosdistro jazzy > "$out/rosdep_$n.log" 2>&1 || printf 'ROSDEP_CHECK_%s_RC=%s\n' "$n" "$?"
  timeout -k 10s 140s colcon build --symlink-install --executor sequential > "$out/build_$n.log" 2>&1
  printf 'COLCON_%s_PASS\n' "$n"
done
# Generated tutorial package is separate from the final package.
cd "$work/generated/src"
ros2 pkg create --build-type ament_python --license Apache-2.0 --node-name simple_controller my_robot_controller --dependencies rclpy std_msgs > "$out/generated_create.log" 2>&1
cd "$work/generated"
timeout -k 5s 60s colcon build --symlink-install --executor sequential > "$out/build_generated.log" 2>&1
# Source each overlay in distinct processes; never mix duplicate package names.
for n in ch01 ch02 generated; do
  (
    set +u; source "$work/$n/install/setup.bash"; set -u
    case "$n" in
      ch01)
        ros2 pkg executables my_robot_controller
        ros2 pkg executables examples_rclpy_minimal_publisher
        [[ "$(ros2 pkg prefix my_robot_controller)" == "$work/ch01/install/my_robot_controller" ]]
        test -f "$work/ch01/install/my_robot_controller/share/my_robot_controller/package.xml"
        ;;
      ch02)
        ros2 pkg executables my_robot_system
        ros2 interface show my_robot_interfaces/msg/HardwareStatus
        ros2 interface show my_robot_interfaces/srv/ComputeRectangleArea
        ros2 interface show my_robot_interfaces/action/CountUntil
        /usr/bin/python3 -c 'from my_robot_interfaces.msg import HardwareStatus; from my_robot_interfaces.srv import ComputeRectangleArea; from my_robot_interfaces.action import CountUntil; assert set(HardwareStatus.get_fields_and_field_types())=={"machine_id","temperature_warning","debug_message"}; ComputeRectangleArea.Request(); CountUntil.Goal(); print("GENERATED_INTERFACE_IMPORT_PASS")'
        for f in my_turtle.launch.py remap_test.launch.py remap_fixed.launch.py; do test -f "$work/ch02/install/my_robot_system/share/my_robot_system/launch/$f"; done
        ;;
      generated)
        ros2 pkg executables my_robot_controller
        [[ "$(ros2 pkg prefix my_robot_controller)" == "$work/generated/install/my_robot_controller" ]]
        ;;
    esac
  ) >> "$out/interfaces.log" 2>&1
done
grep -Fq 'my_robot_controller test_node' "$out/interfaces.log"
grep -Fq 'my_robot_controller simple_controller' "$out/interfaces.log"
grep -Fq 'examples_rclpy_minimal_publisher publisher_member_function' "$out/interfaces.log"
grep -Fq GENERATED_INTERFACE_IMPORT_PASS "$out/interfaces.log"
[[ -z "$(git -C "$work/repo" status --porcelain)" ]]
printf 'W02_THREE_CLEAN_BUILDS_AND_INSTALLED_INTERFACES_PASS\n'
