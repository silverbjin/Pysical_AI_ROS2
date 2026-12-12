# LAB 12.8 — ROS 2와 PPO 통합 실습

[장 목차](../README.md) · [전체 목차](../../README.md)

> 저장소 위치와 실습별 환경을 먼저 확인합니다. 아래의 실행 명령과 정상 결과 및 제한 사항을 함께 읽습니다.

## 목표와 계약

같은 PPO 번들의 관측·관절 순서·기본 자세·스케일·제어 주기를 MuJoCo와 Gazebo에 적용한다. 이 실습의 ROS 어댑터는 **locomotion 48차원 위치 잔차 정책**을 지원한다. goal도 48차원이지만 의미가 다르므로 거부한다. avoidance 정책에는 목표·LiDAR ROS 입력을 추가 설계해야 한다.

관측 순서는 몸체 선속도(3), 몸체 각속도(3), 몸체 중력(3), 몸체 속도 명령(3), 기본 자세 대비 관절각(12), 관절속도(12), 실제 발행된 위치 타깃의 잔차 행동(12)이다. 관절 순서는 FR, FL, RR, RL 각각 hip/thigh/calf이다. ROS JointState는 이름으로 정렬한다. ROS 쿼터니언은 xyzw, MuJoCo는 wxyz이며 중력은 Rᵀ[0,0,-1]이다. 단위는 m, s, rad, rad/s이다.

## 설치와 빌드

Ubuntu 24.04 / ROS 2 Jazzy / Gazebo Harmonic 환경에서 리포지토리 루트를 현재 폴더로 사용한다. 먼저 기존 Ch11 의존성을 설치하고 빌드한다. Windows Python으로 ROS 노드를 실행하지 않는다.

```bash
source /opt/ros/jazzy/setup.bash
python3 -m venv --system-site-packages /tmp/ch12-ros-venv
source /tmp/ch12-ros-venv/bin/activate
python -m pip install 'torch==2.5.1' --index-url https://download.pytorch.org/whl/cpu
python -m pip install -e './Ch12[ros,train,test,visual]'
(cd Ch11/ros2_ws && colcon build --symlink-install)
(cd Ch12/ros2_ws && colcon build --symlink-install)
source Ch12/scripts/ros_env.sh
export ROS_DOMAIN_ID=89
```

`ros_env.sh`가 Python 패키지와 두 ROS overlay를 연결한다. 새 터미널마다 venv 활성화와 이 스크립트 source를 반복한다. `[ros]`는 NumPy 1.26.4를 사용한다. Ubuntu의 cv2 바이너리와 NumPy 2를 섞으면 import 과정에서 ABI 오류가 발생한다. 학습과 추론도 같은 NumPy 주버전을 사용한다. 다른 주버전에서 저장한 체크포인트는 원래 환경에서 실행하거나 다시 학습한다.

### ROS 환경 사전 확인 (학습 환경과 분리)

새 Bash 터미널을 사용하고 Ch12.1~12.7 학습용 venv를 그대로 ROS에 연결하지 않는다. ROS setup 및 ros_env.sh를 source할 때 검수 래퍼에 nounset(set -u)을 먼저 적용하지 않는다. AMENT_TRACE_SETUP_FILES 미설정 오류는 래퍼 초기화 문제일 수 있으며 그 자체가 ABI/DDS 실패는 아니다. 설치에 실패하면 활성 venv 및 실제 Python 경로를 먼저 확인한다.

설치·overlay 구성 직후 필수 Python/ROS/PPO 의존성과 실제 모듈 경로를 확인한다. 아래 두 ROS console entry point는 이미지 메시지나 cv_bridge를 직접 사용하지 않는다. NumPy 1.26.4 계약은 유지한다.

```bash
python -m pip check
python - <<'PY'
import sys
import numpy as np
import rclpy
import mujoco
import gymnasium
import torch
import stable_baselines3
from quadruped_rl_ros import rl_controller, mujoco_bridge
assert np.__version__ == '1.26.4'
print(sys.executable, np.__version__)
for module in (np, rclpy, mujoco, gymnasium, torch, stable_baselines3,
               rl_controller, mujoco_bridge):
    print(module.__name__, module.__file__)
print('CH12_REQUIRED_IMPORTS_OK')
PY
```

**선택 진단 — 이미지 ABI:** Ch12.8의 핵심 관측/제어 경로는 IMU, JointState, Odometry, Twist, Marker 및 관절 위치 명령이며, cv_bridge/OpenCV는 이 두 노드 및 패키지 manifest의 직접 의존성이 아니다. 다른 장의 이미지 실습을 위해 이미지 라이브러리를 설치한 환경에서만 아래 검사를 수행한다. 미설치/미실행은 별도 기록하며 이미지 실습의 필수 검수나 실제 ROS 통신을 대체하지 않는다.

```bash
python - <<'PY'
import numpy as np
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2
print(np.__version__, cv2.__version__)
bridge = CvBridge()
original = np.arange(12, dtype=np.uint8).reshape(2, 2, 3)
msg = bridge.cv2_to_imgmsg(original, encoding='bgr8')
assert isinstance(msg, Image)
assert np.array_equal(original, bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8'))
print('IMAGE_ABI_ROUNDTRIP_OK')
PY
```

이 사전 확인은 실제 ROS Graph 전달, simulator, 안전 정지 또는 후속 실습 복구를 검증하지 않는다. 각각 아래 기존 통합 검증으로 판정한다. BookQA의 학습용 NumPy 2.5.5 환경은 별개이며, R07 ROS ABI 사전 검수는 setup 단계에서 중단되었다. R07 당시에는 위 필수 명령의 BookQA 실제 실행이 미검수였으며, 이후 R17 필수 ABI/실제 DDS 4종 범위가 검수되었다(아래 R17 기록 참조). 이미지 진단 분리는 R10 사용자 승인 정책에 따른 범위 정합성 개선이며 실제 ABI PASS가 아니다.

## 학습 번들 만들기

```bash
quadruped-train --task locomotion --output Ch12/runs/ros-smoke \
  --total-timesteps 2048 --n-envs 2 --n-steps 64 --batch-size 64 \
  --n-epochs 2 --eval-every 1024 --eval-episodes 1
```

이 짧은 실행은 연결 검증용이다. 실용적인 보행에는 별도의 충분한 학습과 평가가 필요하다. 모델 ZIP 하나가 아니라 manifest.json을 포함한 출력 폴더를 전달한다. 환경·관측 의미·스케일과 체크포인트 일치를 검사하므로 이름만 바꾼 타 과제 모델은 사용할 수 없다. VecNormalize는 이 실습에서 사용하지 않는다.

## 시뮬레이터 실행

먼저 기본 모니터링 모드에서 센서와 `/rl/controller_status`를 확인한다.

```bash
ros2 launch quadruped_rl_ros rl_simulation.launch.py \
  backend:=mujoco bundle_path:="$PWD/Ch12/runs/ros-smoke"
```

종료 후 아래 명령으로 실제 MuJoCo 제어를 실행한다. Gazebo는 `backend:=gazebo`로 바꾼다. 두 시뮬레이터를 동시에 실행하려면 ROS_DOMAIN_ID를 분리한다. 기존 Ch11 FSM launch는 함께 실행하지 않는다.

```bash
ros2 launch quadruped_rl_ros rl_simulation.launch.py \
  backend:=mujoco enabled:=true bundle_path:="$PWD/Ch12/runs/ros-smoke"
# 다른 터미널: 같은 venv/overlay/domain
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist '{linear: {x: 0.2}}'
ros2 topic echo /rl/controller_status
```

Gazebo launch는 검증에 적합한 headless server로 시작한다. 별도 GUI가 필요하면 동일한 GZ_PARTITION에서 클라이언트를 연결한다. Rviz2는 base_link 및 기존 TF, `/rl/command_marker`의 명령 화살표를 표시할 수 있다.

## 토픽과 보호 동작

| 방향 | 토픽 | 의미 |
|---|---|---|
| 입력 | /imu/data_raw | 자세와 몸체 각속도 |
| 입력 | /joint_states | 이름을 가진 12관절 위치·속도 |
| 입력 | /simulation/odom | 위치와 몸체 선속도, base_link child frame |
| 입력 | /cmd_vel | 몸체 vx, vy, yaw 속도 명령 |
| MuJoCo 출력 | /rl/joint_targets | 이름·시각을 가진 JointState 위치 타깃 |
| Gazebo 출력 | /model/my_quadruped/joint/각관절/cmd_pos | Float64 위치 타깃, rad |
| 진단 | /rl/controller_status | 관측·명령·추론 시간·보호 상태 |

학습의 action_scale=0.35 rad와 nominal=[0,-0.5,1]×4를 번들 환경에서 읽는다. 위치 타깃은 제어 step당 0.1 rad와 관절 한계로 제한하고, 초기에는 측정 자세에서 nominal로 1 rad/s로 이동한다. 실제 발행 타깃으로 행동 이력을 갱신한다. 위치를 effort 토픽에 보내지 않는다. Gazebo는 기존 Ch11 위치 제어기 인터페이스에 연결하며, 초기 관절 자세도 nominal로 설정한다.

50Hz는 시뮬레이션 시간 기준이다. status의 시각과 추론 시간을 함께 확인한다. 센서 지연 0.25초, 센서간 시각 차이 0.1초, 역순·미래·NaN·누락 데이터는 새 정책 명령을 차단한다. /cmd_vel은 0.5초 뒤 영명령으로 만료된다. 시뮬레이션 시계가 멈춰도 STEADY 시계 감시기가 0.5초 뒤 hold 상태를 알린다. 추론 20ms 초과 시 해당 결과를 버린다. 출력 토픽에 다른 publisher가 있으면 제어를 차단한다. fault 복구 후 필요하면 `/rl/rearm` Trigger 서비스를 호출한다. 이 보호는 실제 하드웨어 비상 정지 장치를 대체하지 않는다.

## 실제 통합 재검증

```bash
python Ch12/scripts/verify_ros_integration.py --backend mujoco \
  --bundle Ch12/runs/ros-smoke --output Ch12/runs/check-mujoco
# 첫 실행 종료 후
python Ch12/scripts/verify_ros_integration.py --backend gazebo \
  --bundle Ch12/runs/ros-smoke --output Ch12/runs/check-gazebo
MUJOCO_GL=egl CH12_TEST_RENDER=1 python -m pytest Ch12 -q
```

검증기는 실제 ROS launch, 센서→PPO→위치 타깃→물리 엔진 루프, 명령 전달과 만료, 유한 관측, 관절 개수, 주기, 몸통 높이, 정상 종료를 검사한다. MuJoCo에서는 pause 후 벽시계 감시기와 재개까지 확인한다. 90초 내 제어가 시작되지 않으면 실패한다. 원시 로그와 result.json을 함께 확인한다. Gazebo 자체의 종료 오류(예: 기능 완료와 서버 STOP 응답 이후 vendor exit 139)는 원본 검수기의 FAIL/RED 및 종료 코드를 그대로 보존한다. 도서 WSL2 인수에서는 필수 기능·결과 저장·안전 경계와 무결성이 확인되고, 소유 프로세스 잔류 없음 및 다음 실습 재개가 입증된 경우에만 종료 자체 오류를 별도 진단으로 분리한다. 실습 중 crash, ROS 제품 노드 종료 실패, 결과 손실 또는 다음 실습 차단은 여전히 FAIL/HOLD다. ROS Graph가 비어 있는 것만으로 OS 프로세스 잔류까지 증명하지 않는다. 짧은 통과 결과를 학습된 보행 능력이나 두 물리 엔진의 동역학 일치로 해석하지 않는다.


---

## 원고 연계 실습 보강 (2026-10-21 리뷰)

**이번 절의 학습 목표:** ROS 2 안전 게이트·MuJoCo/Gazebo 추론 연결. 알고리즘 구현 성공과 '실제 보행/회피/실기 적합' 판정을 나누어 기록한다. 아래 명령은 모두 저장소 루트에서 실행한다(기존 본문에 독립된 작업 경로 안내가 있는 경우 그 지시를 따른다).

### 따라하기/재현용 최소 경로

```bash
source /opt/ros/jazzy/setup.bash
# 기존 LAB_12_8_GUIDE_KO.md 설치/colcon/ros_env.sh 절차 완료 후
python -m pytest Ch12/tests/test_ros_core.py -q
ros2 launch quadruped_rl_ros rl_simulation.launch.py backend:=mujoco bundle_path:="$PWD/Ch12/runs/ros-smoke"
# 별도 터미널에서 ros2 topic echo /rl/controller_status 로 dry_run 확인
```

### 관찰 → 원리 설명 → 응용 실험

처음은 enabled 기본값으로 status `dry_run`과 입력 토픽 신선도를 점검한다. 앞의 가이드대로 생성한 `ros-smoke` 번들이 없는 경우 명령이 실패하는 것이 정상이며 12.8 설치·학습 단계를 먼저 수행한다. 그 다음 시뮬레이터에서만 `enabled:=true`를 지정해 `arming→active`, `/cmd_vel` 0.5초 만료, IMU/joint/odom 역순/지연 차단, 중복 publisher 차단을 체크리스트로 작성한다. `ros2 topic hz`의 벽시계 측정과 sim time 제어 간격을 같은 뜻으로 보고하지 않는다.

### 독자 제출물과 합격 기준

- 실행 환경(Python, MuJoCo, Gymnasium, SB3, ROS 해당 시), Git SHA, seed, 사용 명령, 로그/JSON/화면 또는 CSV를 제출한다.
- **합격선:** 기본 dry_run에서 정책 타깃 미발행, 12관절 이름 및 48차원 규격, 준비 후 시뮬레이터 enabled=true의 active/hold/만료 상태를 구별한다. Gazebo 비교 실행은 ROS overlay 분리와 별도 도메인을 사용한다.
- 실습을 수행하지 못했거나 해당 장치/GUI/ROS를 사용할 수 없다면 **미실행**으로 기록하며 기존 `evidence/`의 통과 기록을 자신의 결과로 사용하지 않는다.
- 코드 2차 리뷰는 [SECTION_12_8_REPORT_KO.md](SECTION_12_8_REPORT_KO.md)를 참조한다.


## R17 실제 BookQA ROS 가상환경 설치 장애 처리 (2026-12-11)

학습 전용 환경(NumPy 2.5.5)과 ROS 전용 환경을 분리한다. 실제 Ubuntu 24.04.5/Jazzy `--system-site-packages` venv에서 `torch==2.5.1+cpu`, SB3 2.7.1, MuJoCo 3.3.7, Gymnasium 1.2.1 설치 후 `pip check`가 상속된 PyNaCl의 CFFI 누락(`pynacl 1.5.0 requires cffi, which is not installed`)만 보고했다. **이 정확한 오류가 발생하는 경우에만** 활성화된 ROS 전용 venv에서 다음과 같이 보완한다. 시스템 Python 및 다른 장 venv는 수정하지 않는다.

```bash
python -m pip install cffi
python -m pip check
```

실제 결과 No broken requirements found, NumPy 1.26.4, 필수 8개 모듈 import 및 quadruped_rl_ros colcon build PASS. 독립된 ROS domain에서 IMU·JointState·Odometry·Twist 4종 실제 DDS 전송/수신을 확인했다. JointState.position은 array 형식일 수 있으므로 검수에서 `list(msg.position)`과 기대값을 비교한다. 원래 array와 list를 직접 비교한 fixture의 실패도 이력에 보존한다. ROS Graph 복구 PASS. 이 결과는 ABI 및 메시지 송수신 범위이며 모델 학습, 실제 두 엔진의 PPO 폐루프 제어, 이미지 ABI 및 실물 안전 합격으로 승격하지 않는다. 기존 증거는 별도 범위로 재사용한다.


## R18 기존 실제 PPO 증거와 신규 ABI 증거의 적용 범위
기존 W07/CI 48224183124의 active MuJoCo 401/Gazebo 387, sim 50Hz 및 명령 만료 PASS, Gazebo vendor139/OS 잔류 독립 미검수를 R14 receipt에서 재사용한다. Ch12 runtime 소스 동일성은 확인되었지만 Ch11 sensor/odometry 의존성 변경이 있어 R17 ABI 및 DDS 4/4와 조합해 신규 BookQA 전체 PPO closed loop PASS로 승격하지 않는다. 기존 검증된 신뢰 best_model 및 manifest/hash와 `verify_reader_ros.sh`가 입수될 때 필요한 실제 결선만 검수한다. Ch14 G07 final_model.zip은 대체물이 아니다. 선택 image ABI나 신규 재학습은 필수 ABI 재검수에 추가하지 않는다.


## R20 BookQA 실제 정책 제어 검수 (2026-12-11)

기존 신뢰된 locomotion bundle의 manifest 및 best_model.zip SHA256 일치와 ZIP CRC 확인 후, 현재 Ch11 의존성 및 Ch12 전용 NumPy 1.26.4 환경을 사용했다. `job_cb9b0e74c785`: Gazebo 실제 정책 활성 387회, sim 기준 49.9935Hz, 관측 48/행동 12, 최대 추론 4.044ms, overrun 0, 명령 만료 및 STOP 응답 PASS, Gazebo/제품 노드 exit 0, owned residual 0. 이전 MuJoCo 실제 증거는 재사용했다. 이 검수는 짧은 시뮬레이션 정책 연동에 한정하며 학습 수렴, 실물 성능 또는 독자 공개 배포 권리를 보증하지 않는다. 배포 허가 및 합법적인 모델 취득 경로는 별도 확인 사항이다. 기존 실패 기록은 보존한다.


## W10 R21 — 독자 자체 생성 경로 (기존 모델 불필요)

새 출력 디렉터리에서 CPU seed42로 기존 smoke 명령을 실행한다. 기존 결과 디렉터리를 덮어쓰지 않는다.

```bash
quadruped-train --task locomotion --output Ch12/runs/ros-smoke-r21 --total-timesteps 2048 --n-envs 2 --n-steps 64 --batch-size 64 --n-epochs 2 --eval-every 1024 --eval-episodes 1 --device cpu --seed 42
```

실제 BookQA `job_69625562ffa5` RC0 63.12s: 신규 bundle 생성 후 기존 verify_ros_integration.py의 MuJoCo·Gazebo 경로 모두 PASS. 관측 48/행동 12, sim 50Hz, active401/281, inference max1.389/12.385ms, 만료 PASS, clean launch0 및 graph empty. 별도 OS 잔류 감사 신규 수행 아님. 충분한 학습 보행 성능이 아닌 smoke 기능 증거이며 Ch14 G07의 정확 원본을 대체하지 않는다. 과거 원본 모델 배포 의존성은 Ch12 독자 기본 경로에서 제외한다. 코드·외부 자산 권리 검토는 별개다.

## 종료 및 복구

해당 절에서 안내한 종료 절차를 우선합니다. 실습에서 직접 실행한 프로세스만 종료하고, 다른 장 또는 실물 로봇과 연결하지 않습니다. 별도 가상환경을 활성화했다면 종료 후 해제합니다.

## 다음 학습

[이전 실습](LAB_12_7_GUIDE_KO.md) · [다음 장](../../Ch13/README.md) · [장 목차](../README.md)
