#!/usr/bin/env bash
set -eo pipefail
export DEBIAN_FRONTEND=noninteractive PYTHONDONTWRITEBYTECODE=1
export CH16_REPO_ROOT=/repo CH16_ISOLATED_DDS=1 CH16_G01_EVIDENCE_ROOT=/evidence/runs CI=true
export ROS_LOCALHOST_ONLY=1 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
mkdir -p /evidence/runs /tmp/ch16-upstream-ws /tmp/ch16-validation-ws
apt-get update
apt-get install -y --no-install-recommends python3-colcon-common-extensions python3-pytest python3-psutil ros-jazzy-rosbag2 ros-jazzy-rosbag2-storage-mcap \
  ros-jazzy-py-trees ros-jazzy-nav2-msgs ros-jazzy-tf2-ros ros-jazzy-tf2-ros-py \
  ros-jazzy-rmw-cyclonedds-cpp ros-jazzy-launch-testing ros-jazzy-launch-testing-ros ros-jazzy-ros2launch
source /opt/ros/jazzy/setup.bash
cd /tmp/ch16-upstream-ws
colcon build --base-paths /repo/Ch15/ros2_ws/src --packages-select ch15_interfaces ch15_adapters ch15_safety ch15_mission --event-handlers console_direct+
source install/setup.bash
cd /tmp/ch16-validation-ws
colcon build --base-paths /repo/Ch16/ros2_ws/src --packages-select ch16_validation ch16_metrics --event-handlers console_direct+
source install/setup.bash
export CH15_SOURCE_SHA=adce72ae049598324c49b94bbb8327b1895226c8
colcon test --base-paths /repo/Ch16/ros2_ws/src --packages-select ch16_metrics --return-code-on-test-failure --event-handlers console_direct+
colcon test-result --all --verbose
python3 /repo/Ch16/scripts/g02_runner.py --case normal --domain 115 --run-dir "/evidence/runs/$(python3 -c 'import uuid;print(uuid.uuid4().hex)')"
