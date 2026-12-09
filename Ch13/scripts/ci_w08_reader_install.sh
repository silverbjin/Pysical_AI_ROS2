#!/usr/bin/env bash
# CI-only qualification of ordinary reader installation; not a remote or WSL2 runner.
set -eo pipefail
cd /work
OUT=/work/ci-results/ch13-w08-install
mkdir -p "$OUT"
export DEBIAN_FRONTEND=noninteractive PIP_DISABLE_PIP_VERSION_CHECK=1
export HOME=/tmp/ch13-w08-reader-home
mkdir "$HOME"
export CH13_REUSE_VENV="$HOME/ch13_reuse_iit_d010212_venv"
export CH13_REUSE_BUILD="$HOME/ch13_reuse_13_8_build"
test ! -e "$CH13_REUSE_VENV"
test ! -e "$CH13_REUSE_BUILD"
test ! -e /upstream-iit-locomanipulation-d010212
python3 - "$OUT" <<'PY'
import re,sys
from pathlib import Path
out=Path(sys.argv[1])
def get(name,needle):
    text=Path('Ch13/docs',name).read_text()
    blocks=[b for b in re.findall(r'\x60{3}bash\n(.*?)\x60{3}',text,re.S) if needle in b]
    assert len(blocks)==1,(name,needle,len(blocks))
    return blocks[0]
g5='LAB_13_5_REUSE_GUIDE_KO.md'
g6='LAB_13_6_REUSE_GUIDE_KO.md'
g8='START_HERE_13_8_KO.md'
for name,block in [
    ('01-os',get(g5,'sudo apt install git curl')),
    ('02-moveit',get(g6,'sudo apt install ros-jazzy-moveit')),
    ('03-assets',get(g5,'python3 Ch13/scripts/prepare_locked_upstream.py')),
    ('04-venv',get(g5,'--index-url https://download.pytorch.org/whl/cpu')),
    ('05-build-audit',get(g8,'bash Ch13/scripts/reuse_13_8/build.sh'))]:
    (out/(name+'.sh')).write_text('set -eo pipefail\n'+block.replace('sudo apt update','apt-get update').replace('sudo apt install','apt-get install -y'))
PY
# Parse every new helper and extracted block before any expensive installation.
bash -n Ch13/scripts/prepare_reuse_interfaces.sh
for phase in 01-os 02-moveit 03-assets 04-venv 05-build-audit; do bash -n "$OUT/$phase.sh"; done
# Fail early on unavailable exact BT pins rather than download a large venv first.
apt-get update 2>&1 | tee "$OUT/apt-update.log"
python3 - "$OUT" <<'PY'
import re,subprocess,sys
from pathlib import Path
out=Path(sys.argv[1])
script=Path('Ch13/scripts/reuse_13_7/prepare_bt_deps.sh').read_text()
block=script.split('apt download ',1)[1].split('sha256sum -c',1)[0]
pins=re.findall(r'([a-z0-9-]+=[a-zA-Z0-9.+:~-]+)',block)
assert len(pins)==5,pins
bad=[]
with (out/'bt-pin-availability.log').open('w') as f:
    for pin in pins:
        p=subprocess.run(['apt-cache','show',pin],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        f.write(f'{pin} rc={p.returncode}\n{p.stdout}\n')
        if p.returncode or 'Version: '+pin.split('=',1)[1] not in p.stdout:bad.append(pin)
print('BT_PIN_UNAVAILABLE',bad) if bad else print('BT_PIN_AVAILABLE_5_OF_5')
sys.exit(bool(bad))
PY
for phase in 01-os 02-moveit 03-assets 04-venv 05-build-audit; do
  bash -n "$OUT/$phase.sh"
  bash "$OUT/$phase.sh" 2>&1 | tee "$OUT/$phase.log"
done
cp /tmp/ch13_basic_install_audit.json /tmp/bt_install_audit.json /tmp/reuse_install_audit.json /tmp/reuse_install_audit_navigation.json "$OUT/"
cp "$CH13_REUSE_BUILD/bt_deps/deb_sha256.txt" "$OUT/"
python3 Ch13/scripts/prepare_locked_upstream.py --verify-only --report "$OUT/asset-recheck.json" 2>&1 | tee "$OUT/asset-recheck.log"
"$CH13_REUSE_VENV/bin/python" -m pip freeze > "$OUT/venv-freeze.txt"
"$CH13_REUSE_VENV/bin/python" -m pip check > "$OUT/pip-check.txt"
source /opt/ros/jazzy/setup.bash
source "$CH13_REUSE_BUILD/install/setup.bash"
packages=(integrated_robot_interfaces ch13_reuse_wire ch13_navigation_reuse integrated_robot_vision ch13_manipulation_reuse ch13_piper_moveit_config ch13_manipulation_planner ch13_mission_orchestration ch13_system_validation)
for pkg in "${packages[@]}"; do
  prefix="$(ros2 pkg prefix "$pkg")"
  case "$prefix" in "$CH13_REUSE_BUILD/install/"*) ;; *) echo "Wrong prefix: $pkg $prefix"; exit 1;; esac
  printf '%s %s\n' "$pkg" "$prefix"
done | tee "$OUT/installed-prefixes.log"
/usr/bin/python3 -c 'from integrated_robot_interfaces.msg import TrackedTarget; from integrated_robot_interfaces.action import PickObject; print("CH13_LOCAL_INTERFACES_PASS")' | tee "$OUT/local-interfaces.log"
# BT deps are separately verified by exact deb hashes and actual imports.
# ament_python is a build type (not a rosdep key); prove tooling and all 8 build prefixes.
/usr/bin/python3 -c 'import setuptools, colcon_core, colcon_ros; from mujoco_ros2_control_msgs.msg import FreeJointStateArray; print("AMENT_PYTHON_TOOLS_AND_MUJOCO_MSGS_PASS")' | tee "$OUT/build-tool-and-msgs.log"
if ! command -v rosdep >/dev/null; then apt-get install -y python3-rosdep; fi
if [ ! -e /etc/ros/rosdep/sources.list.d/20-default.list ]; then rosdep init; fi
rosdep update --rosdistro jazzy > "$OUT/rosdep-update.log" 2>&1
dirs=()
for pkg in "${packages[@]}"; do dirs+=("Ch13/ros2_ws/src/$pkg"); done
set +e
rosdep check --from-paths "${dirs[@]}" --ignore-src --rosdistro jazzy --skip-keys 'ament_python py_trees py_trees_ros' > "$OUT/rosdep-check.log" 2>&1
rc=$?
set -e
printf '%s\n' "$rc" > "$OUT/rosdep-exit.txt"
cat "$OUT/rosdep-check.log"
rosdep_rc="$rc"
# Same-version ROS rebuilds are not accepted on import alone. Test the installed
# API (including rclpy snapshot publication) and historical mock/BT contracts.
bash Ch13/scripts/reuse_13_8/env.sh Ch13/scripts/reuse_13_6/run_tests.py \
 Ch13/ros2_ws/src/ch13_mission_orchestration/test/test_dependencies.py \
 Ch13/ros2_ws/src/ch13_mission_orchestration/test/test_ros_tree.py \
 Ch13/ros2_ws/src/ch13_mission_orchestration/test/test_bt.py \
 Ch13/ros2_ws/src/ch13_mission_orchestration/test/test_mock.py \
 2>&1 | tee "$OUT/bt-api-regression.log"
test "$rosdep_rc" -eq 0
echo W08_CI_READER_INSTALL_PASS
