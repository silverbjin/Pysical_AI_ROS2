#!/usr/bin/env bash
# W01 read-only diagnostic: no installs, config edits, or simulator launch.
set -u
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1
probe() {
  local name="$1"; shift
  printf '\n[%s]\n' "$name"
  timeout 15s "$@" 2>&1
  local rc=$?
  printf 'probe_exit=%s\n' "$rc"
}
printf 'BOOK_W01_READONLY_PREFLIGHT_V1\n'
printf 'utc='; date -u +%FT%TZ
probe os grep -E '^(ID|VERSION_ID)=' /etc/os-release
probe kernel uname -srmo
probe cpu nproc
probe memory awk '/^MemTotal:|^MemAvailable:/ {print}' /proc/meminfo
probe disk df -Pk --output=avail,target "$HOME"
probe system_python /usr/bin/python3 --version
for name in DISPLAY WAYLAND_DISPLAY XDG_RUNTIME_DIR ROS_DOMAIN_ID RMW_IMPLEMENTATION AMENT_PREFIX_PATH CONDA_PREFIX VIRTUAL_ENV; do
  if [[ -v "$name" && -n "${!name}" ]]; then
    printf '%s=SET\n' "$name"
  else
    printf '%s=UNSET_OR_EMPTY\n' "$name"
  fi
done
for p in /mnt/wslg /tmp/.X11-unix /opt/ros/jazzy/setup.bash; do
  if [[ -e "$p" ]]; then printf 'exists=%s\n' "$p"; else printf 'missing=%s\n' "$p"; fi
done
for cmd in ros2 colcon rosdep gz glxinfo nvidia-smi rviz2 docker; do
  if command -v "$cmd" >/dev/null 2>&1; then printf 'command_%s=PRESENT\n' "$cmd"; else printf 'command_%s=NOT_ON_PATH\n' "$cmd"; fi
done
probe packages dpkg-query -W '-f=${Package} ${Version}\n' ros-jazzy-ros-base ros-jazzy-desktop ros-jazzy-ros-gz ros-jazzy-turtlesim ros-jazzy-moveit ros-jazzy-navigation2 ros-jazzy-slam-toolbox gz-harmonic python3-colcon-common-extensions python3-rosdep
if [[ -r /opt/ros/jazzy/setup.bash ]]; then
  probe jazzy_clean_shell env -u AMENT_PREFIX_PATH -u COLCON_PREFIX_PATH -u CMAKE_PREFIX_PATH -u PYTHONPATH -u LD_LIBRARY_PATH -u ROS_DISTRO -u ROS_VERSION -u ROS_PYTHON_VERSION bash --noprofile --norc -c 'source /opt/ros/jazzy/setup.bash && printf "ROS_DISTRO=%s\n" "$ROS_DISTRO" && command -v ros2 && /usr/bin/python3 -c "import rclpy; print(\"rclpy_import=OK\")"'
fi
if command -v gz >/dev/null 2>&1; then probe gazebo gz sim --versions; fi
if command -v glxinfo >/dev/null 2>&1 && [[ -n "${DISPLAY:-}" ]]; then probe renderer glxinfo -B; fi
if command -v nvidia-smi >/dev/null 2>&1; then probe gpu nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader; fi
probe python_modules /usr/bin/python3 -c 'import importlib.metadata as m; names=("numpy","mujoco","gymnasium","stable-baselines3","onnxruntime","openvino"); versions={}; exec("for n in names:\n try: versions[n]=m.version(n)\n except m.PackageNotFoundError: versions[n]=\"NOT_INSTALLED_IN_SYSTEM_PYTHON\""); print(versions)'
probe relevant_process_counts bash --noprofile --norc -c 'ps -eo comm= | awk '\''tolower($0) ~ /gazebo|^gz$|gz-sim|rviz|turtlesim|mujoco|ros2|move_group|nav2|slam_toolbox/ {a[$0]++} END {for (k in a) print k,a[k]}'\'' | sort'
probe time_sync timedatectl show -p NTPSynchronized -p NTP -p Timezone
printf '\nBOOK_W01_PROBES_FINISHED; REVIEW_REQUIRED; WSLG_GUI_NOT_RUN; FRESH_OS_NOT_RUN\n'
