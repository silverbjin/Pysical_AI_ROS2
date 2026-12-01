#!/usr/bin/env bash
set -Eeuo pipefail
export DEBIAN_FRONTEND=noninteractive PYTHONDONTWRITEBYTECODE=1 CH16_REPO_ROOT=/repo CH16_ISOLATED_DDS=1
export ROS_LOCALHOST_ONLY=1 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CH15_SOURCE_SHA=adce72ae049598324c49b94bbb8327b1895226c8
export CH16_G01_EVIDENCE_ROOT=/evidence/runs
mode="$1";scenario="$2";runs="$3";seed="$4"
# Container-only permissions; return private evidence to the calling UID, never host paths.
finish() {
  rc=$?
  trap - EXIT
  find /evidence -xdev -type d -exec chmod 700 {} +
  find /evidence -xdev -type f -exec chmod 600 {} +
  find /evidence -xdev \( -type d -o -type f \) -exec chown "$CH16_UID:$CH16_GID" {} +
  exit "$rc"
}
trap finish EXIT
echo CH16_STAGE=DEPENDENCIES
apt-get update -qq
mapfile -t pinned < /repo/Ch16/dependencies/owner_cpu_apt.lock
[[ ${#pinned[@]} == 19 ]]
apt-get install -y --no-install-recommends "${pinned[@]}"
for pair in "${pinned[@]}"; do
  [[ "$pair" =~ ^[a-z0-9.+-]+=[a-zA-Z0-9.:+~_-]+$ ]]
  [[ "$(dpkg-query -W -f='${Version}' "${pair%%=*}")" == "${pair#*=}" ]]
done
echo CH16_CPU_APT_DIRECT_LOCK_PASS=19/19
dpkg-query -W -f='${Package}\t${Version}\n' | sort > /evidence/dependencies.tsv
# ROS generated setup scripts reference optional variables. Keep errexit/pipefail
# active; disable nounset only while sourcing, restore immediately.
source_ros() {
  set +u
  source "$1"
  set -u
}
source_ros /opt/ros/jazzy/setup.bash
python3 -c 'import sys; assert sys.version_info[:2]==(3,12)'
gz sim --versions > /evidence/gazebo-version.txt
mkdir -p /tmp/ch16-upstream /tmp/ch16-ws /evidence/runs
echo CH16_STAGE=BUILD
cd /tmp/ch16-upstream
colcon build --base-paths /repo/Ch15/ros2_ws/src --packages-select ch15_interfaces ch15_adapters ch15_safety ch15_mission --event-handlers console_direct+
source_ros install/setup.bash
export G03_INSTALL=/tmp/ch16-upstream/install
cd /tmp/ch16-ws
colcon build --base-paths /repo/Ch16/ros2_ws/src --packages-select ch16_validation ch16_metrics ch16_fault_injection ch16_visualization --event-handlers console_direct+
source_ros install/setup.bash
export PYTHONPATH="/repo/Ch16/python:/repo/Ch16/scripts:/repo/Ch15/ros2_ws/src/ch15_simulation:${PYTHONPATH:-}"
python3 - <<'PY'
import json
from ament_index_python.packages import get_package_prefix
names=['ch16_validation','ch16_metrics','ch16_fault_injection','ch16_visualization']
p={n:get_package_prefix(n) for n in names}
assert all(v.startswith('/tmp/ch16-ws/install/') for v in p.values())
json.dump(dict(packages=p,build_exit=0),open('/evidence/build.json','x'),indent=2)
PY
echo CH16_STAGE=UNIT
# Previous L1 launch tests are inherited, not rerun just to count tests.
python3 -m pytest -q /repo/Ch16/ros2_ws/src/ch16_metrics/test/test_csv_sink.py -p no:cacheprovider
for name in test_g02_negative_contract test_g03_kpi test_g04_worlds test_g05_contracts test_g06_status_doc test_g07_overlay test_g09_viewer; do
  python3 -m unittest discover -s /repo/Ch16/tests -p "$name.py" -v
done
ros2 launch ch16_validation integrated_mission_v2.launch.py --show-args
echo CH16_STAGE=RUN
python3 -c 'import cv2; print("OPENCV_VERSION="+cv2.__version__)'
python3 /repo/Ch16/scripts/owner_dispatch.py "$mode" "$scenario" "$runs" "$seed"
