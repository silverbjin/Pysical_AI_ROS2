#!/usr/bin/env bash
# Ch06 R13 diagnostic only: disposable CI, no Owner PC or reader install changes.
# Source patch from MoveIt2 PR #3996 (open); BSD-3-Clause upstream.
set -Eeuo pipefail
ROOT=/work
OUT="$ROOT/ci-results/ch06-r13-shutdown-candidate"
mkdir -p "$OUT"
stage() { printf '%s\n' "$1" | tee -a "$OUT/stages.log"; }
finish() {
  local rc=$?
  trap - EXIT
  printf 'exit_code=%s\nscope=CI_CANDIDATE_ONLY\nowner_wsl2=NOT_RUN\nmoveitpy_destructor=NOT_RUN\nfinal_acceptance=false\n' "$rc" > "$OUT/terminal.txt"
  (cd "$OUT"; find . -type f ! -name SHA256SUMS ! -name console.log -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
  exit "$rc"
}
trap finish EXIT
test "$ROOT" = "$(pwd)"
# Host checkout owns Git metadata; no safe.directory exception or ownership change.
[[ "$RUN_SOURCE_SHA" =~ ^[0-9a-f]{40}$ ]]
test "$(cat "$OUT/source_sha.txt")" = "$RUN_SOURCE_SHA"
sha256sum -c "$OUT/input_sha256.txt" > "$OUT/input_rehash.txt"
export DEBIAN_FRONTEND=noninteractive
export ROS_DOMAIN_ID=67 ROS_LOCALHOST_ONLY=1 GZ_PARTITION=ch06_r13_candidate
stage EXACT_BINARY_DEPENDENCIES
timeout 180s apt-get update -qq > "$OUT/apt_update.log" 2>&1
timeout 480s apt-get install -y --no-install-recommends \
  git build-essential cmake libeigen3-dev libfmt-dev \
  ros-jazzy-moveit-ros-move-group=2.12.4-1noble.20261105.180211 \
  ros-jazzy-rclcpp=28.1.23-1noble.20261105.084818 \
  ros-jazzy-moveit-ros-planning ros-jazzy-moveit-core ros-jazzy-moveit-common \
  ros-jazzy-moveit-ros-occupancy-map-monitor ros-jazzy-moveit-msgs \
  ros-jazzy-eigen3-cmake-module ros-jazzy-generate-parameter-library \
  ros-jazzy-moveit-configs-utils ros-jazzy-moveit-planners-ompl \
  ros-jazzy-moveit-simple-controller-manager ros-jazzy-moveit-kinematics \
  ros-jazzy-controller-manager ros-jazzy-ros2controlcli \
  ros-jazzy-joint-trajectory-controller ros-jazzy-joint-state-broadcaster \
  ros-jazzy-ros2-control ros-jazzy-robot-state-publisher ros-jazzy-xacro \
  ros-jazzy-gz-ros2-control > "$OUT/apt_install.log" 2>&1
dpkg-query -W 'ros-jazzy-*' > "$OUT/versions.txt"
grep -Fx $'ros-jazzy-moveit-ros-move-group\t2.12.4-1noble.20261105.180211' "$OUT/versions.txt"
grep -Fx $'ros-jazzy-rclcpp\t28.1.23-1noble.20261105.084818' "$OUT/versions.txt"
grep -E '^ros-jazzy-moveit-(ros-planning|core)[[:space:]]+2\.12\.4-' "$OUT/versions.txt" > "$OUT/moveit_abi_versions.txt"
test "$(wc -l < "$OUT/moveit_abi_versions.txt")" -eq 2
stage PINNED_UPSTREAM_PATCH
UPSTREAM=$(mktemp -d /tmp/ch06-r13-upstream.XXXXXX)
OVERLAY=$(mktemp -d /tmp/ch06-r13-overlay.XXXXXX)
git -C "$UPSTREAM" init -q
timeout 180s git -C "$UPSTREAM" fetch --depth=1 https://github.com/moveit/moveit2.git 1ade0e9dcf50dbbbc3a984b995c786cf12736235 > "$OUT/upstream_fetch.log" 2>&1
git -C "$UPSTREAM" checkout --detach FETCH_HEAD >> "$OUT/upstream_fetch.log" 2>&1
test "$(git -C "$UPSTREAM" rev-parse HEAD)" = 1ade0e9dcf50dbbbc3a984b995c786cf12736235
git -C "$UPSTREAM" rev-parse HEAD > "$OUT/upstream_sha.txt"
test "$(git -C "$UPSTREAM" hash-object moveit_ros/move_group/src/move_group.cpp)" = 2389100756b420935a911a4b4764b196ec0a430f
test "$(git -C "$UPSTREAM" hash-object moveit_ros/planning/trajectory_execution_manager/src/trajectory_execution_manager.cpp)" = 126469542aa546046e6e305b18b56213e91d69a8
git -C "$UPSTREAM" apply --check "$ROOT/ci/patches/moveit2-2.12.4-pr3996.patch"
git -C "$UPSTREAM" apply "$ROOT/ci/patches/moveit2-2.12.4-pr3996.patch"
git -C "$UPSTREAM" diff --check
git -C "$UPSTREAM" diff > "$OUT/applied.patch"
sha256sum "$ROOT/ci/patches/moveit2-2.12.4-pr3996.patch" > "$OUT/patch_sha256.txt"
stage ISOLATED_TWO_PACKAGE_BUILD
set +u; source /opt/ros/jazzy/setup.bash; set -u
export CMAKE_BUILD_PARALLEL_LEVEL=2
cd "$OVERLAY"
timeout --signal=TERM --kill-after=20s 1500s colcon --log-base "$OUT/overlay_colcon" build \
  --base-paths "$UPSTREAM/moveit_ros/planning" "$UPSTREAM/moveit_ros/move_group" \
  --packages-select moveit_ros_planning moveit_ros_move_group \
  --allow-overriding moveit_ros_planning moveit_ros_move_group \
  --merge-install --executor sequential --cmake-args -DBUILD_TESTING=OFF -DCMAKE_BUILD_TYPE=Release \
  > "$OUT/overlay_build.log" 2>&1
set +u; source "$OVERLAY/install/setup.bash"; set -u
test "$(ros2 pkg prefix moveit_ros_move_group)" = "$OVERLAY/install"
test "$(ros2 pkg prefix moveit_ros_planning)" = "$OVERLAY/install"
stage EXISTING_CH06_BUILD
cd "$ROOT/Ch06/ros2_ws"
timeout 180s colcon --log-base "$OUT/book_colcon" build --symlink-install \
  --packages-select my_robot_description my_robot_moveit_config my_robot_control \
  > "$OUT/book_build.log" 2>&1
set +u; source install/local_setup.bash; set -u
test "$(ros2 pkg prefix moveit_ros_move_group)" = "$OVERLAY/install"
export R13_OUT="$OUT" R13_OVERLAY="$OVERLAY/install"
stage STATIONARY_CANDIDATE_CHILD_SHUTDOWN
python3 - <<'PY'
import json, os, pathlib, re, signal, subprocess, time
out=pathlib.Path(os.environ["R13_OUT"])
overlay=pathlib.Path(os.environ["R13_OVERLAY"]).resolve()
log=out/"launch.log"
def logtext():
    return re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", log.read_text(errors="replace"))
def run(args, name, timeout=10):
    p=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
    (out/name).write_text(p.stdout+"\n"+p.stderr)
    if p.returncode: raise RuntimeError(f"{name}: {p.returncode}")
    return p.stdout
def owned_members(pgid):
    members=[]
    for path in pathlib.Path("/proc").iterdir():
        if not path.name.isdecimal(): continue
        try:
            stat=(path/"stat").read_text().rsplit(")",1)[1].split()
            if int(stat[2])==pgid and stat[0]!="Z": members.append(int(path.name))
        except (OSError, ValueError, IndexError): pass
    return members
result={"scope":"CI_STATIONARY_MOVE_GROUP_CANDIDATE_ONLY","functional_motion":"NOT_RUN_PRIOR_EVIDENCE_SEPARATE","manual_gui":"NOT_RUN","owner_wsl2":"NOT_RUN","moveitpy_destructor":"NOT_RUN","product_shutdown":"FAIL_OR_NOT_RUN"}
p=None
try:
    with log.open("w") as fh:
        p=subprocess.Popen(["ros2","launch","my_robot_moveit_config","Gazebo_moveit.launch.py","use_sim_time:=true","headless:=true","start_rviz:=false"],stdout=fh,stderr=subprocess.STDOUT,start_new_session=True)
        deadline=time.monotonic()+100
        pid=None
        while time.monotonic()<deadline and p.poll() is None:
            s=logtext()
            m=re.search(r"\[move_group-\d+\]: process started with pid \[(\d+)\]",s)
            if m and "You can start planning now!" in s and "Entity creation successful" in s:
                try:
                    cs=run(["ros2","control","list_controllers","-c","/controller_manager"],"controllers.txt",5)
                    if re.search(r"arm_group_controller.*\bactive\b",cs) and re.search(r"joint_state_broadcaster.*\bactive\b",cs):
                        pid=int(m.group(1));break
                except (subprocess.TimeoutExpired,RuntimeError): pass
            time.sleep(1)
        if not pid: raise RuntimeError("actual Gazebo + MoveGroup readiness not proven")
        if os.getpgid(pid)!=p.pid: raise RuntimeError("MoveGroup outside owned process group")
        exe=pathlib.Path(os.readlink(f"/proc/{pid}/exe")).resolve()
        maps=pathlib.Path(f"/proc/{pid}/maps").read_text()
        (out/"move_group_maps.txt").write_text(maps)
        if not exe.is_relative_to(overlay): raise RuntimeError("candidate executable not loaded")
        libs=[line.split()[-1] for line in maps.splitlines() if "libmoveit_trajectory_execution_manager.so" in line]
        if not libs or not all(pathlib.Path(x).resolve().is_relative_to(overlay) for x in libs):
            raise RuntimeError("candidate trajectory_execution_manager library not loaded")
        hw=run(["ros2","control","list_hardware_components","-c","/controller_manager"],"hardware.txt")
        if "GazeboSimSystem" not in hw or "FakeSystem" in hw: raise RuntimeError("actual simulation hardware not proven")
        run(["ros2","topic","echo","/clock","--once"],"clock.txt")
        run(["ros2","topic","echo","/joint_states","--once"],"joint_states.txt")
        result.update(pid=pid,exe=str(exe),trajectory_execution_manager_maps=libs,ready=True)
        os.kill(pid,signal.SIGINT)
        deadline=time.monotonic()+15
        clean=re.compile(r"\[move_group-\d+\]: process has finished cleanly \[pid "+str(pid)+r"\]")
        while time.monotonic()<deadline:
            s=logtext()
            if clean.search(s):
                if pid not in owned_members(p.pid):
                    result["product_shutdown"]="PASS_EXPLICIT_MOVE_GROUP_EXIT_ZERO"
                    break
            if re.search(r"\[move_group-\d+\]: process has died \[pid "+str(pid)+r",",s): break
            time.sleep(.2)
        if result["product_shutdown"]!="PASS_EXPLICIT_MOVE_GROUP_EXIT_ZERO":
            raise RuntimeError("MoveGroup clean exit missing")
finally:
    if p is not None:
        pgid=p.pid
        for sig,wait in [(signal.SIGINT,10),(signal.SIGTERM,5),(signal.SIGKILL,3)]:
            if not owned_members(pgid): break
            os.killpg(pgid,sig)
            limit=time.monotonic()+wait
            while time.monotonic()<limit and owned_members(pgid):
                p.poll();time.sleep(.2)
            result.setdefault("group_signals",[]).append(sig.name)
        try: result["launch_rc"]=p.wait(timeout=2)
        except subprocess.TimeoutExpired: result["launch_rc"]=None
        result["owned_residual"]=owned_members(pgid)
        result["gazebo_vendor_teardown"]="RAW_LOG_PRESERVED_NOT_GATE_PROMOTION"
    (out/"result.json").write_text(json.dumps(result,indent=2)+"\n")
if result.get("owned_residual") or "SIGKILL" in result.get("group_signals",[]):
    raise RuntimeError("owned cleanup failed or forced kill")
if result["product_shutdown"]!="PASS_EXPLICIT_MOVE_GROUP_EXIT_ZERO":
    raise RuntimeError("candidate not admitted")
print("CH06_R13_SCOPED_CI_MOVE_GROUP_CHILD_EXIT_ZERO")
PY
stage CI_CANDIDATE_ONLY_NO_WSL2_PROMOTION
