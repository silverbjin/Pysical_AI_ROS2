#!/usr/bin/env bash
# W09-R02 diagnostic only; no launch, physical run, model or dependency suppression.
set -eo pipefail
cd /work
OUT=/work/ci-results/ch06-warehouse-probe
mkdir -p "$OUT"
export DEBIAN_FRONTEND=noninteractive
apt-get update > "$OUT/apt-update.log" 2>&1
apt-cache policy ros-jazzy-warehouse-ros-mongo > "$OUT/warehouse-apt-policy.txt"
apt-cache show ros-jazzy-warehouse-ros-mongo > "$OUT/warehouse-apt-show.txt" 2>&1 || true
apt-get install -y --no-install-recommends ros-jazzy-moveit-configs-utils python3-rosdep > "$OUT/install.log" 2>&1
source /opt/ros/jazzy/setup.bash
dpkg-query -W ros-jazzy-moveit-configs-utils > "$OUT/moveit-version.txt"
if [ ! -e /etc/ros/rosdep/sources.list.d/20-default.list ]; then rosdep init; fi
rosdep update --rosdistro jazzy > "$OUT/rosdep-update.log" 2>&1
set +e
rosdep resolve warehouse_ros_mongo --rosdistro jazzy > "$OUT/warehouse-resolve.txt" 2>&1
printf '%s\n' "$?" > "$OUT/warehouse-resolve-exit.txt"
set -e
python3 - "$OUT" <<'PY'
import ast,inspect,json,sys
from pathlib import Path
from moveit_configs_utils.launches import generate_demo_launch
out=Path(sys.argv[1])
source=inspect.getsource(generate_demo_launch)
(out/'installed-generate-demo.py').write_text(source)
tree=ast.parse(source)
def name(n): return getattr(n,'id',None)
db=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and name(n.func)=='DeclareBooleanLaunchArg' and n.args and isinstance(n.args[0],ast.Constant) and n.args[0].value=='db']
assert len(db)==1
assert any(k.arg=='default_value' and isinstance(k.value,ast.Constant) and k.value.value is False for k in db[0].keywords)
includes=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and name(n.func)=='IncludeLaunchDescription' and any(isinstance(x,ast.Constant) and x.value=='launch/warehouse_db.launch.py' for x in ast.walk(n))]
assert len(includes)==1
condition=next(k.value for k in includes[0].keywords if k.arg=='condition')
assert name(condition.func)=='IfCondition'
arg=condition.args[0]
assert name(arg.func)=='LaunchConfiguration' and isinstance(arg.args[0],ast.Constant) and arg.args[0].value=='db'
launch=Path('Ch06/ros2_ws/src/my_robot_moveit_config/launch/demo.launch.py')
assert 'generate_demo_launch(moveit_config)' in launch.read_text()
(out/'contract.json').write_text(json.dumps(dict(status='PASS',default_db=False,warehouse_conditional=True,scope='installed launch function static contract; no launch execution; rosdep availability separate'),indent=2)+'\n')
print('CH06_WAREHOUSE_OPTIONAL_DEFAULT_CONTRACT_PASS')
PY
cat "$OUT/warehouse-resolve.txt"
cat "$OUT/warehouse-apt-policy.txt"
