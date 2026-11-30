#!/usr/bin/env bash
set -eo pipefail
export DEBIAN_FRONTEND=noninteractive PYTHONDONTWRITEBYTECODE=1 CH16_ISOLATED_DDS=1 CI=true
apt-get update -qq
apt-get install -y --no-install-recommends python3-colcon-common-extensions python3-pytest python3-opencv python3-numpy ros-jazzy-cv-bridge ros-jazzy-ros-gz-bridge
source /opt/ros/jazzy/setup.bash
mkdir -p /tmp/ch16-g07-upstream /tmp/ch16-g07-visual /evidence/runs
cd /tmp/ch16-g07-upstream
colcon build --base-paths /repo/Ch15/ros2_ws/src --packages-select ch15_interfaces --event-handlers console_direct+
source install/setup.bash
cd /tmp/ch16-g07-visual
colcon build --base-paths /repo/Ch16/ros2_ws/src --packages-select ch16_visualization --event-handlers console_direct+
source install/setup.bash
if [[ "$1" == fixture ]]; then
  python3 -m unittest discover -s /repo/Ch16/tests -p test_g07_overlay.py -v
  python3 /repo/Ch16/tests/g07_overlay_probe.py fixture /evidence/runs/fixture 161
elif [[ "$1" == camera ]]; then
  python3 /repo/Ch16/tests/g07_overlay_probe.py camera /evidence/runs/camera 162
else exit 2; fi
