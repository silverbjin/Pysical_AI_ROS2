#!/usr/bin/env bash
# Qualify only the repaired default reader dependency commands. No simulation.
set -eo pipefail
cd /work
OUT=/work/ci-results/book-w09-warehouse-reader
mkdir -p "$OUT"
export DEBIAN_FRONTEND=noninteractive
apt-get update > "$OUT/apt-update.log" 2>&1
apt-get install -y --no-install-recommends python3-rosdep ros-jazzy-moveit-configs-utils > "$OUT/apt-setup.log" 2>&1
source /opt/ros/jazzy/setup.bash
if [ ! -e /etc/ros/rosdep/sources.list.d/20-default.list ]; then rosdep init; fi
rosdep update --rosdistro jazzy > "$OUT/rosdep-update.log" 2>&1
python3 - "$OUT" <<'PY'
from pathlib import Path
import sys
out=Path(sys.argv[1])
cmd='rosdep install --from-paths src --ignore-src -y --rosdistro jazzy --skip-keys warehouse_ros_mongo'
cmd7=cmd.replace('--from-paths src','--from-paths src ../../Ch06/ros2_ws/src/my_robot_description')
paths=[Path('Ch06/docs')/f'LAB_6_{i}_GUIDE_KO.md' for i in (2,3,4,5,6)]+[Path('Ch07/docs')/f'LAB_7_{i}_GUIDE_KO.md' for i in (1,2,3,7)]
for p in paths:
    lines=[line.strip() for line in p.read_text().splitlines() if line.strip().startswith('rosdep install ')]
    assert lines and all(line==(cmd7 if str(p).startswith('Ch07/') else cmd) for line in lines),(str(p),lines)
    assert '기본 실습의 DB 의존성' in p.read_text()
assert 'demo.launch.py db:=false' in paths[1].read_text()
(out/'reader-command.sh').write_text(cmd+'\n')
(out/'reader-command-ch07.sh').write_text(cmd7+'\n')
for p in paths[5:]:
    assert 'colcon build --symlink-install' in p.read_text() and '--base-paths src ../../Ch06/ros2_ws/src/my_robot_description' in p.read_text(),p
(out/'guide-paths.txt').write_text('\n'.join(map(str,paths))+'\n')
PY
# Reuse Ch06 terminal install/check success from run 48237078250; Ch06 guide/source unchanged.
# Install Ch07's exact reader dependency set, including its one local source package.
(cd /work/Ch07/ros2_ws; bash "$OUT/reader-command-ch07.sh") 2>&1 | tee "$OUT/Ch07-install.log"
(cd /work/Ch07/ros2_ws; rosdep check --from-paths src ../../Ch06/ros2_ws/src/my_robot_description --ignore-src --rosdistro jazzy --skip-keys warehouse_ros_mongo) 2>&1 | tee "$OUT/Ch07-check.log"
(cd /work/Ch07/ros2_ws; colcon build --symlink-install --event-handlers console_direct+ --base-paths src ../../Ch06/ros2_ws/src/my_robot_description; source install/setup.bash; for p in my_robot_description my_robot_moveit_config vision_basics; do prefix="$(ros2 pkg prefix "$p")"; test "$prefix" = "/work/Ch07/ros2_ws/install/$p"; printf '%s %s\n' "$p" "$prefix"; done) 2>&1 | tee "$OUT/Ch07-build.log"
set +e
rosdep resolve warehouse_ros_mongo --rosdistro jazzy > "$OUT/warehouse-optional-resolve.txt" 2>&1
printf '%s\n' "$?" > "$OUT/warehouse-optional-resolve-exit.txt"
set -e
echo W09_R02_READER_DEPENDENCY_PASS
