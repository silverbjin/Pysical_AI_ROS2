#!/usr/bin/env bash
# Ch06 simulation-only, exact R19-tested upstream and patch inputs; no sudo.
set -Eeuo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
if [[ $# -lt 1 || $# -gt 2 ]]; then
  echo "Usage: bash ci/ch06_reader_moveit_overlay.sh NEW_DIRECTORY [VERIFIED_ARCHIVE]" >&2; exit 2
fi
[[ -z "${VIRTUAL_ENV:-}" && -z "${CONDA_PREFIX:-}" ]] || { echo "Use a fresh ROS shell, no venv/conda" >&2; exit 2; }
for name in AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH; do
  value=${!name:-}
  if [[ -n "$value" && "$value" != /opt/ros/jazzy ]]; then
    echo "Foreign overlay in $name; start a fresh shell" >&2; exit 2
  fi
done
[[ $(id -u) != 0 ]] || { echo "Do not run as root" >&2; exit 2; }
for cmd in git curl python3 colcon sha256sum dpkg-query; do command -v "$cmd" >/dev/null; done
[[ $(dpkg-query -W -f='${Version}' ros-jazzy-rclcpp) == 28.1.23-1noble.20261105.084818 ]]
[[ $(dpkg-query -W -f='${Version}' ros-jazzy-moveit-core) == 2.12.4-1noble.20261105.161755 ]]
[[ $(dpkg-query -W -f='${Version}' ros-jazzy-moveit-ros-planning) == 2.12.4-1noble.20261105.170938 ]]
[[ $(dpkg-query -W -f='${Version}' ros-jazzy-moveit-ros-move-group) == 2.12.4-1noble.20261105.180211 ]]
# A new directory is required; never replace a prior build.
mkdir -- "$1"
OUT=$(cd -- "$1" && pwd -P)
trap 'rc=$?; printf "%s\n" "$rc" > "$OUT/exit_code.txt"; exit "$rc"' EXIT
archive="$OUT/moveit2.tar.gz"
if [[ $# == 2 ]]; then cp -- "$2" "$archive"; else
  curl --fail --location --retry 2 --connect-timeout 20 --max-time 180 \
    'https://codeload.github.com/moveit/moveit2/tar.gz/1ade0e9dcf50dbbbc3a984b995c786cf12736235' -o "$archive"
fi
printf '%s  %s\n' 05ef2aab39a163a455741e98b2c619d44d007d13e687450ce45e95390cd885fa "$archive" | sha256sum -c -
python3 "$ROOT/ci/ch06_r16_stage_upstream.py" --archive "$archive" --output "$OUT/source"
for spec in '93b41864a24d0485d66854a20bd95d719a5ce780eca51f471a47532b65715585 moveit2-2.12.4-pr3996.patch' '089653d43c9cb4e374fa409d6136620d6e4aa5ee1eb97c87fec41938660351ba moveit2-2.12.4-r18-clock-init-candidate.patch'; do
  read -r digest file <<< "$spec"
  patch="$ROOT/ci/patches/$file"
  printf '%s  %s\n' "$digest" "$patch" | sha256sum -c -
  git -C "$OUT/source" apply --check "$patch"
  git -C "$OUT/source" apply "$patch"
done
set +u
source /opt/ros/jazzy/setup.bash
set -u
cd "$OUT"
export CMAKE_BUILD_PARALLEL_LEVEL=2
# One clean overlay with both patches, not a system package replacement.
colcon --log-base "$OUT/log" build --base-paths "$OUT/source/moveit_ros/planning" "$OUT/source/moveit_ros/move_group" \
  --packages-select moveit_ros_planning moveit_ros_move_group --merge-install --executor sequential \
  --build-base "$OUT/build" --install-base "$OUT/install" --allow-overriding moveit_ros_planning moveit_ros_move_group \
  --cmake-args -DBUILD_TESTING=OFF -DCMAKE_BUILD_TYPE=Release > "$OUT/build.log" 2>&1
set +u
source "$OUT/install/local_setup.bash"
set -u
test "$(ros2 pkg prefix moveit_ros_planning)" = "$OUT/install"
test "$(ros2 pkg prefix moveit_ros_move_group)" = "$OUT/install"
sha256sum "$OUT/install/lib/libmoveit_trajectory_execution_manager.so" "$OUT/install/lib/moveit_ros_move_group/move_group" "$OUT/build.log" > "$OUT/build.sha256"
cat "$OUT/build.sha256"
echo "CH06_READER_OVERLAY_BUILD_PASS_ONLY"
