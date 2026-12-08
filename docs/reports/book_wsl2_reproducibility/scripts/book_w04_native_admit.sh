#!/usr/bin/env bash
set -Eeuo pipefail
PIN=1931cac92585fc155357880b584c72c76d67257c
export LC_ALL=C GIT_TERMINAL_PROMPT=0 PYTHONDONTWRITEBYTECODE=1
unset AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH PYTHONPATH LD_LIBRARY_PATH ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION ROS_LOCALHOST_ONLY ROS_STATIC_PEERS
set +u; source /opt/ros/jazzy/setup.bash; set -u
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST ROS_DOMAIN_ID=$((90+RANDOM%12))
uploads=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
[[ "$(basename "$uploads")" == uploads && -d "$uploads/../workspace" ]]
out=$(mktemp -d "$uploads/../workspace/book_wsl2_reproducibility/evidence/w04-admit.XXXXXXXX")
work=$(mktemp -d "$HOME/book-w04.XXXXXXXX")
echo "WORK=$work EVIDENCE=$out PIN=$PIN DOMAIN=$ROS_DOMAIN_ID"
finish(){ rc=$?; trap - EXIT; set +e; (cd "$out" && find . -maxdepth 1 -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 -r sha256sum > SHA256SUMS); cat "$out/SHA256SUMS"; echo "W04_ADMISSION_RC=$rc"; exit "$rc"; }
trap finish EXIT
trap 'exit 130' INT TERM
ps -eo comm= | awk 'tolower($0) ~ /gazebo|^gz$|gz-sim|rviz|turtlesim|mujoco|move_group|nav2|slam_toolbox/ {print}' > "$out/active_before.txt"
[[ ! -s "$out/active_before.txt" ]]
timeout 15s ros2 node list --no-daemon > "$out/graph_before.txt" 2>&1
[[ ! -s "$out/graph_before.txt" ]]
mkdir "$work/repo"; cd "$work/repo"; git init -q; git remote add origin https://github.com/silverbjin/Pysical_AI_ROS2.git
git sparse-checkout init --cone
git sparse-checkout set Ch06/ros2_ws/src Ch07/ros2_ws/src ci
timeout -k 5s 90s git -c credential.helper= fetch --depth=1 --filter=blob:none origin "$PIN" > "$out/fetch.log" 2>&1
timeout -k 5s 90s git -c credential.helper= checkout --detach FETCH_HEAD >> "$out/fetch.log" 2>&1
[[ "$(git rev-parse HEAD)" == "$PIN" && -z "$(git status --porcelain)" ]]
/usr/bin/python3 - <<'PY' | tee "$out/abi.txt"
import importlib, sys
print(sys.version)
for n in ['numpy','scipy','matplotlib','cv2','cv_bridge','rclpy','moveit.planning','xacro','moveit_configs_utils']:
 try:
  m=importlib.import_module(n); print('IMPORT_PASS',n,getattr(m,'__version__',''))
 except Exception as e: print('IMPORT_FAIL',n,type(e).__name__,str(e))
PY
for pkg in pilz_industrial_motion_planner moveit_py gz_ros2_control moveit_ros_move_group cv_bridge; do
 ros2 pkg prefix "$pkg" 2>&1 | sed "s|^|$pkg: |" || true
done | tee "$out/pkg_prefix.txt"
export CMAKE_BUILD_PARALLEL_LEVEL=2 MAKEFLAGS=-j2
for ch in Ch06 Ch07; do
 mkdir -p "$work/$ch/src"
 cp -a "$work/repo/$ch/ros2_ws/src/." "$work/$ch/src/"
 (cd "$work/$ch"; timeout -k 5s 35s rosdep check --from-paths src --ignore-src --rosdistro jazzy > "$out/rosdep_$ch.log" 2>&1) && echo "ROSDEP_$ch=PASS" || echo "ROSDEP_$ch=FAIL"
 cat "$out/rosdep_$ch.log"
 if [[ "$ch" == Ch06 ]]; then pkgs=(my_robot_description my_robot_moveit_config my_robot_control); else pkgs=(vision_basics); fi
 if (cd "$work/$ch"; timeout -k 8s 110s colcon build --symlink-install --executor sequential --packages-select "${pkgs[@]}" > "$out/build_$ch.log" 2>&1); then
   echo "BUILD_$ch=PASS"
   (set +u; source "$work/$ch/install/setup.bash"; set -u
    if [[ "$ch" == Ch06 ]]; then
      /usr/bin/python3 "$work/repo/ci/ch06_verify_installed_model.py" "$out/ch06_model.json"
      xacro "$(ros2 pkg prefix --share my_robot_description)/urdf/my_robot.ros2_control_gazebo.urdf.xacro" > "$out/ch06_gazebo.urdf"
      grep -q 'gz_ros2_control/GazeboSimSystem' "$out/ch06_gazebo.urdf" && ! grep -q 'mock_components/GenericSystem' "$out/ch06_gazebo.urdf"
    else
      ros2 pkg executables vision_basics | tee "$out/ch07_executables.txt"
      xacro "$(ros2 pkg prefix --share vision_basics)/urdf/my_robot.ros2_camera_gazebo.urdf.xacro" > "$out/ch07_camera.urdf"
      check_urdf "$out/ch07_camera.urdf" > "$out/ch07_urdf_check.txt"
    fi
   ) && echo "INSTALLED_MODEL_$ch=PASS" || echo "INSTALLED_MODEL_$ch=FAIL"
 else echo "BUILD_$ch=FAIL"; fi
 tail -20 "$out/build_$ch.log"
done
echo "ADMISSION_ONLY_NO_SIMULATION"
