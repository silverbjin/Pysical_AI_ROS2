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
paths=[Path('Ch06/docs')/f'LAB_6_{i}_GUIDE_KO.md' for i in (2,3,4,5,6)]+[Path('Ch07/docs')/f'LAB_7_{i}_GUIDE_KO.md' for i in (1,2,3,7)]
for p in paths:
    lines=[line.strip() for line in p.read_text().splitlines() if line.strip().startswith('rosdep install ')]
    assert lines and all(line==cmd for line in lines),(str(p),lines)
    assert '기본 실습의 DB 의존성' in p.read_text()
assert 'demo.launch.py db:=false' in paths[1].read_text()
(out/'reader-command.sh').write_text(cmd+'\n')
(out/'guide-paths.txt').write_text('\n'.join(map(str,paths))+'\n')
PY
for chapter in Ch06 Ch07; do
  (cd "/work/$chapter/ros2_ws"; bash "$OUT/reader-command.sh") 2>&1 | tee "$OUT/$chapter-install.log"
  (cd "/work/$chapter/ros2_ws"; rosdep check --from-paths src --ignore-src --rosdistro jazzy --skip-keys warehouse_ros_mongo) 2>&1 | tee "$OUT/$chapter-check.log"
done
set +e
rosdep resolve warehouse_ros_mongo --rosdistro jazzy > "$OUT/warehouse-optional-resolve.txt" 2>&1
printf '%s\n' "$?" > "$OUT/warehouse-optional-resolve-exit.txt"
set -e
echo W09_R02_READER_DEPENDENCY_PASS
