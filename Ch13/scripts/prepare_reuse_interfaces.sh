#!/usr/bin/env bash
# Build only the declared local ROSIDL dependency in the same reader overlay.
# No changes to historical reuse runtime or global ROS.
set -eo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
: "${CH13_REUSE_BUILD:?set the reader guide's separate build directory first}"
build="$(realpath -m "$CH13_REUSE_BUILD")"
home="$(realpath "$HOME")"
case "$build" in "$home"/*) ;; *) echo 'build must be in the reader home' >&2; exit 2;; esac
case "$build" in "$root"|"$root"/*) echo 'build must be outside source checkout' >&2; exit 2;; esac
test -f "$root/Ch13/ros2_ws/src/integrated_robot_interfaces/package.xml"
source /opt/ros/jazzy/setup.bash
mkdir -p "$build"
cd "$build"
colcon --log-base log build --base-paths "$root/Ch13/ros2_ws/src/integrated_robot_interfaces" \
 --build-base build --install-base install --packages-select integrated_robot_interfaces
source "$build/install/setup.bash"
test "$(ros2 pkg prefix integrated_robot_interfaces)" = "$build/install/integrated_robot_interfaces"
 /usr/bin/python3 -c 'from integrated_robot_interfaces.msg import TrackedTarget; from integrated_robot_interfaces.action import PickObject; print("CH13_LOCAL_INTERFACES_PASS")'
