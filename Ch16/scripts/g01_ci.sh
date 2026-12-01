#!/usr/bin/env bash
set -eo pipefail
export DEBIAN_FRONTEND=noninteractive PYTHONDONTWRITEBYTECODE=1
export CH16_REPO_ROOT=/repo CH16_ISOLATED_DDS=1 CH16_G01_EVIDENCE_ROOT=/evidence/runs CI=true
export ROS_LOCALHOST_ONLY=1 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
mkdir -p /evidence/runs /tmp/ch16-upstream-ws /tmp/ch16-validation-ws
apt-get update
apt-get install -y --no-install-recommends python3-colcon-common-extensions python3-pytest \
  ros-jazzy-py-trees ros-jazzy-nav2-msgs ros-jazzy-tf2-ros ros-jazzy-tf2-ros-py \
  ros-jazzy-rmw-cyclonedds-cpp ros-jazzy-launch-testing ros-jazzy-launch-testing-ros ros-jazzy-ros2launch
source /opt/ros/jazzy/setup.bash
cd /tmp/ch16-upstream-ws
colcon build --base-paths /repo/Ch15/ros2_ws/src --packages-select ch15_interfaces ch15_adapters ch15_safety ch15_mission --event-handlers console_direct+
source install/setup.bash
cd /tmp/ch16-validation-ws
colcon build --base-paths /repo/Ch16/ros2_ws/src --packages-select ch16_validation --event-handlers console_direct+
source install/setup.bash
ros2 launch ch15_mission mission.launch.py --show-args
ros2 launch ch16_validation integrated_mission_v2.launch.py --show-args
colcon list --base-paths /repo/Ch16/ros2_ws/src --names-only | tee /evidence/colcon-packages.txt
grep -Fxq ch16_validation /evidence/colcon-packages.txt
colcon test --base-paths /repo/Ch16/ros2_ws/src --packages-select ch16_validation --event-handlers console_direct+ --return-code-on-test-failure --pytest-args -x
colcon test-result --all --verbose
python3 - <<'PY'
import json
from pathlib import Path
from collections import Counter
r=Path('/evidence/runs')
rows=[json.loads(p.read_text()) for p in r.glob('*/result.json')]
assert len(rows)==5 and all(x['verdict']=='PASS' for x in rows)
assert Counter(x['scenario_id'] for x in rows)=={'normal':3,'blocked':1,'cancel':1}
assert all((r/x['run_id']/'cleanup.ok').is_file() for x in rows)
print('G01_ACTUAL_COLD_START_PASS normal=3/3 blocked=1/1 cancel=1/1 registered=5/5')
PY
