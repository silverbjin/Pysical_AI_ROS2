#!/usr/bin/env bash
set -eo pipefail
export DEBIAN_FRONTEND=noninteractive PYTHONDONTWRITEBYTECODE=1 CH16_ISOLATED_DDS=1
apt-get update -qq
apt-get install -y --no-install-recommends python3-opencv python3-numpy ros-jazzy-cv-bridge ros-jazzy-ros-gz-bridge
source /opt/ros/jazzy/setup.bash
export PYTHONPATH="/repo/Ch16/python:/repo/Ch15/ros2_ws/src/ch15_simulation:${PYTHONPATH:-}"
mkdir -p /evidence/runs
dpkg-query -W | grep -E 'gz-sim|gz-sensors|sdformat|ros-jazzy-ros-gz-bridge' > /evidence/engine-versions.txt
python3 -m unittest discover -s /repo/Ch16/tests -p test_g04_worlds.py -v
case "${1:?light or imu}" in
 light) cases=(1:130 0.5:131 0.1:132);;
 imu) cases=(1:133 10:134 100:135);;
 *) exit 2;;
esac
for item in "${cases[@]}"; do
  scale="${item%:*}";domain="${item#*:}"
  python3 /repo/Ch16/scripts/g04_runner.py "$1" "$scale" "$domain" "/evidence/runs/${1}_${scale}"
done
python3 /repo/Ch16/python/g04_audit.py "$1" /evidence
