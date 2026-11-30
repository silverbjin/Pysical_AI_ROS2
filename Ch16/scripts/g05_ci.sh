#!/usr/bin/env bash
set -eo pipefail
export DEBIAN_FRONTEND=noninteractive PYTHONDONTWRITEBYTECODE=1
export CH16_REPO_ROOT=/repo CH16_ISOLATED_DDS=1 CH16_G01_EVIDENCE_ROOT=/evidence/runs CI=true
export ROS_LOCALHOST_ONLY=1 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
mkdir -p /evidence/runs /tmp/ch16-upstream-ws /tmp/ch16-validation-ws
apt-get update
apt-get install -y --no-install-recommends python3-colcon-common-extensions python3-pytest python3-yaml ros-jazzy-rosbag2 ros-jazzy-rosbag2-storage-mcap \
  ros-jazzy-py-trees ros-jazzy-nav2-msgs ros-jazzy-tf2-ros ros-jazzy-tf2-ros-py \
  ros-jazzy-rmw-cyclonedds-cpp ros-jazzy-launch-testing ros-jazzy-launch-testing-ros ros-jazzy-ros2launch
source /opt/ros/jazzy/setup.bash
cd /tmp/ch16-upstream-ws
colcon build --base-paths /repo/Ch15/ros2_ws/src --packages-select ch15_interfaces ch15_adapters ch15_safety ch15_mission --event-handlers console_direct+
source install/setup.bash
cd /tmp/ch16-validation-ws
colcon build --base-paths /repo/Ch16/ros2_ws/src --packages-select ch16_validation ch16_fault_injection --event-handlers console_direct+
source install/setup.bash
export G03_INSTALL=/tmp/ch16-upstream-ws/install
export PYTHONPATH="/repo/Ch16/python:/repo/Ch16/scripts:${PYTHONPATH:-}"
case "${1:?relay or f01 or stress}" in
 relay)
  python3 -m unittest discover -s /repo/Ch16/tests -p test_g05_contracts.py -v
  python3 /repo/Ch16/python/import_upstream_evidence.py /evidence/inherited_fmea.json
  python3 /repo/Ch16/tests/g05_relay_probe.py /evidence/runs/relay0 140 '{"delay_ms":0,"drop_probability":0,"queue_limit":20,"seed":42,"preserve_source_stamp":true}'
  python3 /repo/Ch16/tests/g05_relay_probe.py /evidence/runs/relay1 141 '{"delay_ms":50,"drop_probability":0.1,"queue_limit":20,"seed":42,"preserve_source_stamp":true}'
  python3 /repo/Ch16/tests/g05_relay_probe.py /evidence/runs/relay2 142 '{"delay_ms":250,"drop_probability":0.3,"queue_limit":20,"seed":42,"preserve_source_stamp":true}'
  ;;
 f01) python3 /repo/Ch16/scripts/g05_f01.py /evidence/runs/F01;;
 stress) python3 /repo/Ch16/python/auto_stress_test.py --count 3 --seed 42 --out /evidence/stress;;
 *) exit 2;;
esac
