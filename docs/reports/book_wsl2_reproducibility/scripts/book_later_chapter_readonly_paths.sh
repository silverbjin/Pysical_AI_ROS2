#!/usr/bin/env bash
set -eu
# Read only known book and dependency roots. No recursive home search.
for p in "$HOME/Pysical_AI_ROS2" "$HOME/physical_ai_ros2" "$HOME/Pysical_AI_book" "$HOME/upstream-iit-locomanipulation-d010212"; do
 if [[ -d "$p" ]]; then echo "DIR_PRESENT $p"; else echo "DIR_ABSENT $p"; fi
done
for root in "$HOME/Pysical_AI_ROS2" "$HOME/physical_ai_ros2" "$HOME/Pysical_AI_book"; do
 for rel in .venv Ch08/ros2_ws/.venv Ch12/.venv Ch12/.venv_ros Ch13/.venv Ch13/.venv_ros Ch14/.venv; do
  p="$root/$rel/bin/python"
  if [[ -x "$p" ]]; then echo "VENV_PRESENT $p"; else echo "VENV_ABSENT $p"; fi
 done
done
for pkg in ros-jazzy-nav2-bringup ros-jazzy-slam-toolbox ros-jazzy-robot-localization python3-venv; do
 dpkg-query -W -f='${Package} ${Version}\n' "$pkg" 2>/dev/null || echo "APT_ABSENT $pkg"
done
echo "READ_ONLY_NO_INSTALL"
