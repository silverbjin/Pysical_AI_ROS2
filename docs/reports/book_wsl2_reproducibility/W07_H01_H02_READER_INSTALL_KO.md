# H01/H02 — 사용자 개입 최소화 및 Ch12 정상 독자 설치 안내

기준 8760e776203830c28eae8b6534c6aeba824bafbf. 방안 A 상담 답변은 사용자 전달 자료로 확인; 기술팀 접수 번호/차단 해제는 미확인. 원격 통합 실행기 업로드 HOLD 유지. H01 사용자 직접 정상 독자 설치와 기존 허용 읽기 전용 증거 검수의 역할 분리. 차단된 통합 스크립트는 재전송/재포장/다른 실행 경로로 우회하지 않는다. 새로운 원격 실행기나 권한 없음.

## 사용자 개입 계약
사용자 개입은 설치/GUI 등 꼭 필요한 동작만 묶어 제공한다. 배포 전 정확한 소스/의존성/구문 및 정상·실패 fixture를 검토하고 실제 WSL2 검수 미수행 범위를 명시한다. 사용자 PC에서 실행되면 기존 허용 증거 디렉터리로 로그를 회수하고 재작업은 실패 단위로 제한. 모든 110행, A01~A08, 기존 15 runtime runs, FRESH_OS_NOT_RUN 유지.

## H02 설치 전용 안내 (원격 runner 아님)
12.8 가이드의 기존 설치 경로를 따른다. 기존 Ch11 source/overlay는 이 isolated source에서 빌드하고 Ch12 ROS profile NumPy1.26.4로 분리한다. 시스템 root 작업/apt 자동 설치/학습/Viewer/정책 로딩/시뮬레이션/강제 프로세스 종료 없음. rosdep check 실패 시 중단. 해당 사용자 승인 경로의 기존 증거 디렉터리를 BOOK_WSL2_EVIDENCE_DIR 환경변수에 지정한 뒤 일반 WSL2 Ubuntu 터미널에서 아래 내용만 실행. 다른 로봇/빌드 작업이 실행 중이면 정상 종료한 이후 진행. 경로는 개인별로 다르므로 원장에는 개인별 입력값을 추가 저장하지 않는다.

아래 Bash 블록 내부 LF 바이트 SHA256: e19fd83851b98feee8b408be1e6f5dcd721f2a9c0e320d6e13507ab38f40db17. 사용자의 정상 설치 명령 모음으로만 제공한다. 실제 설치 성공을 미리 주장하지 않는다.

```bash
set -eo pipefail
umask 077
PIN=8760e776203830c28eae8b6534c6aeba824bafbf
BASE=${BOOK_WSL2_EVIDENCE_DIR:?Evidence directory required}
[[ $EUID -ne 0 && -d "$BASE" && -w "$BASE" ]] || { echo "BLOCKED: non-root WSL user and writable evidence directory required"; exit 2; }
[[ $(uname -r) == *WSL2* ]] || { echo "BLOCKED: WSL2 required"; exit 2; }
. /etc/os-release
[[ $ID == ubuntu && $VERSION_ID == 24.04 ]] || { echo "BLOCKED: Ubuntu 24.04 required"; exit 2; }
test -r /opt/ros/jazzy/setup.bash || { echo "BLOCKED: ROS Jazzy setup missing"; exit 2; }
EVIDENCE=$(mktemp -d "$BASE/w07-reader-install.XXXXXXXX")
WORK=$(mktemp -d "$HOME/book-w07-reader.XXXXXXXX")
trap 'rc=$?; printf "%s\n" "$rc" > "$EVIDENCE/exit_code.txt"; printf "INSTALL_RC=%s\nEVIDENCE=%s\n" "$rc" "$EVIDENCE"' EXIT
printf '%s\n' "$WORK" > "$EVIDENCE/workspace.txt"
printf '%s\n' "$PIN" > "$EVIDENCE/source_pin.txt"
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
unset VIRTUAL_ENV AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH PYTHONPATH LD_LIBRARY_PATH ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION
export PYTHONNOUSERSITE=1 PIP_DISABLE_PIP_VERSION_CHECK=1
source /opt/ros/jazzy/setup.bash
cd "$WORK"
git init -q repo
cd repo
git remote add origin https://github.com/silverbjin/Pysical_AI_ROS2.git
git sparse-checkout init --no-cone
git sparse-checkout set '/Ch11/ros2_ws/src/' '/Ch12/pyproject.toml' '/Ch12/src/' '/Ch12/tests/' '/Ch12/examples/' '/Ch12/scripts/' '/Ch12/ros2_ws/src/' '/Ch12/docs/'
git fetch --depth=1 --filter=blob:none origin "$PIN" 2>&1 | tee "$EVIDENCE/fetch.log"
git checkout --detach FETCH_HEAD 2>&1 | tee "$EVIDENCE/checkout.log"
[[ $(git rev-parse HEAD) == "$PIN" ]]
git rev-parse HEAD | tee "$EVIDENCE/actual_sha.txt"
rosdep check --from-paths Ch11/ros2_ws/src Ch12/ros2_ws/src --ignore-src --rosdistro jazzy 2>&1 | tee "$EVIDENCE/rosdep.log"
python3 -m venv --system-site-packages "$WORK/venv"
source "$WORK/venv/bin/activate"
python -m pip install 'torch==2.5.1' --index-url https://download.pytorch.org/whl/cpu 2>&1 | tee "$EVIDENCE/torch.log"
python -m pip install -e './Ch12[ros,train,test,visual]' 2>&1 | tee "$EVIDENCE/pip.log"
python -m pip freeze > "$EVIDENCE/pip-freeze.txt"
export CMAKE_BUILD_PARALLEL_LEVEL=2 MAKEFLAGS=-j2
(cd Ch11/ros2_ws && colcon build --symlink-install --executor sequential --packages-up-to my_quadruped_bot) 2>&1 | tee "$EVIDENCE/build-ch11.log"
source Ch11/ros2_ws/install/setup.bash
(cd Ch12/ros2_ws && colcon build --symlink-install --executor sequential) 2>&1 | tee "$EVIDENCE/build-ch12.log"
source Ch12/scripts/ros_env.sh
ros2 pkg prefix my_quadruped_bot | tee "$EVIDENCE/ch11-prefix.txt"
ros2 pkg prefix quadruped_rl_ros | tee "$EVIDENCE/ch12-prefix.txt"
[[ $(cat "$EVIDENCE/ch11-prefix.txt") == "$WORK/repo/Ch11/ros2_ws/install/"* ]]
[[ $(cat "$EVIDENCE/ch12-prefix.txt") == "$WORK/repo/Ch12/ros2_ws/install/"* ]]
python - <<'PY' 2>&1 | tee "$EVIDENCE/abi.log"
import sys, importlib.metadata as md
import numpy, mujoco, gymnasium, torch, cv2, rclpy, quadruped_rl
print('Python', sys.version, sys.executable)
for name in ('physical-ai-quadruped-rl', 'numpy', 'mujoco', 'gymnasium', 'torch', 'stable-baselines3', 'pytest'):
    print(name, md.version(name))
print('cv2', cv2.__version__, cv2.__file__)
print('rclpy', rclpy.__file__)
print('quadruped_rl', quadruped_rl.__file__)
assert sys.version_info[:2] == (3, 12)
assert md.version('physical-ai-quadruped-rl') == '0.8.0'
assert numpy.__version__ == '1.26.4'
assert mujoco.__version__ == '3.3.7'
assert gymnasium.__version__ == '1.2.1'
assert torch.__version__ == '2.5.1+cpu' and torch.version.cuda is None
assert md.version('stable-baselines3') == '2.7.1'
assert md.version('pytest') == '8.4.2'
print('INSTALL_ABI_CHECK_PASS')
PY
printf 'W07_READER_INSTALL_COMPLETE\n' | tee "$EVIDENCE/completed.txt"
```

## 사전 검수와 한계
Bash syntax 및 내장 Python compile PASS. 모의 fixture 7/7 PASS: 정상1, source SHA/rosdep/pip/colcon/prefix/ABI 실패6. 실제 apt/네트워크/WSL2 ABI/빌드/GUI 동작은 fixture 대상이 아니다. SentinelX 기존 증거 폴더 목록 접근 성공, 확인 시점 실행 job0. 새 원격 실행/업로드 0. 설치 완료 표식은 W07-04 독립 검수 전 증거일 뿐이다.

실행 완료/오류 시 사용자 추가 로그 복사 없이 기존 읽기 허용 경로에서 exit_code.txt, actual_sha.txt, rosdep.log, pip-freeze.txt, build-ch11.log, build-ch12.log, ch11/ch12-prefix.txt, abi.log, completed.txt 등을 확인한다. 초기 환경 guard에서 중단하면 로그 폴더 생성 전일 수 있다. H03: 실제 결과 확인. H04 이후 실제 실습 및 모델 trust 별도, 신규 학습 없음. A07 새 OS 설치와 기존 환경 신규 workspace 구분.
