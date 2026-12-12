# LAB 7.6 — Gazebo 그리퍼 액션: 두 손가락 관절 열기·닫기

[장 목차](../README.md) · [전체 목차](../../README.md)

> 저장소 위치와 실습별 환경을 먼저 확인합니다. 아래의 실행 명령과 정상 결과 및 제한 사항을 함께 읽습니다.

> Ubuntu 24.04 / ROS 2 Jazzy / Gazebo Harmonic. 시뮬레이션 전용. 실제 물체 파지 및 리프트는 이번 검수에서 **NOT_RUN**이며, 컨트롤러 동작만 PASS 후보이다.

## 목표

실습의 출발점은 실제 robot 모델의 joint_finger1, joint_finger2 두 **prismatic 관절**이다. 값의 단위는 **m**이며 rad이 아니다. 두 손가락은 서로 반대 축을 따라 움직이고, 각 관절의 URDF 유효 범위는 0.000~0.025m이다.

- 열기(open): 각 관절 0.005m
- 닫기(close): 각 관절 0.020m
- Action: /gripper_group_controller/follow_joint_trajectory (control_msgs/action/FollowJointTrajectory)
- 실제 컨트롤러: gz_ros2_control/GazeboSimSystem 및 vision_basics/config/ros2_controllers.yaml에 정의된 JointTrajectoryController.
- 기존 my_robot_moveit_config/config/ros2_controllers.yaml의 parallel_gripper_action_controller 타입은 이번 실제 시뮬레이터에 사용하지 않는다. 혼용하지 말 것.

중요: **open Action SUCCEEDED → 실제 /joint_states 목표 위치 도달 → close Action SUCCEEDED → 실제 위치 도달** 순서가 맞아야 한다. 과거 원본처럼 비동기 goal만 보내고 spin 이전에 sleep 후 다음 goal을 보내면 완료가 보장되지 않는다.

## 1. 환경과 가상 모델 — 터미널 A

~~~bash
source /opt/ros/jazzy/setup.bash
cd ~/physical_ai_ros2/Ch07/ros2_ws
sudo apt-get install -y ros-jazzy-gz-ros2-control \
  ros-jazzy-joint-trajectory-controller \
  ros-jazzy-joint-state-broadcaster ros-jazzy-ros2controlcli \
  ros-jazzy-robot-state-publisher ros-jazzy-ros-gz-sim ros-jazzy-ros-gz-bridge python3-yaml
colcon build --symlink-install --packages-select vision_basics
source install/setup.bash
ros2 pkg executables vision_basics | grep gripper_controller
xacro "$(ros2 pkg prefix --share vision_basics)/urdf/my_robot.gripper_gazebo.urdf.xacro" \
  > /tmp/ch07_76_gripper.urdf
grep -n 'GazeboSimSystem\|joint_finger1\|joint_finger2' /tmp/ch07_76_gripper.urdf
~~~

독립 wrapper Xacro는 Ch07의 기존 로봇 URDF, 기존 GazeboSimSystem Xacro 및 vision_basics의 그리퍼 JointTrajectoryController 설정을 재사용한다. 이전에 주석 처리된 플러그인 호출을 원본 모델 전체에서 임의로 풀지 않는다.

## 1-1. 독자 환경에서 시뮬레이터를 실제로 시작하기 (R12)

기존 CI 실행기의 실제 시작 순서를 독자용 명령으로 분리했다. CI의 /work 경로·Docker 전용 종료 처리를 사용하지 않는다. 이번 절은 물체 없는 독립 그리퍼 시뮬레이션이다. 다른 실습을 종료한 상태에서 진행하며, 아래 A~D는 같은 Ubuntu/사용자에서 실행한다. ROS_DOMAIN_ID 76이 다른 실습과 겹치면 네 터미널 모두 동일한 미사용 번호로 변경한다.

**공통 설정 (터미널 A~D 각각, 1절 빌드가 끝난 뒤 실행)**

~~~bash
source /opt/ros/jazzy/setup.bash
cd ~/physical_ai_ros2/Ch07/ros2_ws
source install/setup.bash
export ROS_DOMAIN_ID=76
unset ROS_LOCALHOST_ONLY
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export GZ_IP=127.0.0.1
export GZ_PARTITION="book_ch07_76_$(id -u)"
~~~

### A. Robot State Publisher 실행

~~~bash
python3 - /tmp/ch07_76_gripper.urdf "$HOME/.cache/ch07_76_rsp.yaml" <<'PY'
from pathlib import Path
import sys
import yaml
xml = Path(sys.argv[1]).read_text()
path = Path(sys.argv[2])
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(yaml.safe_dump({
    "robot_state_publisher": {"ros__parameters": {
        "robot_description": xml, "use_sim_time": True
    }}
}, sort_keys=False))
PY
ros2 run robot_state_publisher robot_state_publisher \
  --ros-args --params-file "$HOME/.cache/ch07_76_rsp.yaml"
~~~

A는 실행 상태로 둔다. 1절에서 생성한 URDF와 동일한 모델을 사용한다.

### B. Gazebo 실행

~~~bash
gz sim -r -v 2 empty.sdf
~~~

GUI가 필요 없는 환경에서는 위 명령 **대신** 기존 CI와 같은 서버 전용 명령을 사용한다.

~~~bash
gz sim -s -r -v 2 empty.sdf
~~~

B는 실행 상태로 둔다. 두 명령을 동시에 실행하지 않는다. GUI는 실제 창을 직접 확인해야 하며 서버 전용 실행은 GUI 증거가 아니다.

### C. 월드 준비 확인 → 모델 생성 → /clock 브리지

~~~bash
gz service -l | grep -Fx /world/empty/create
~~~

위 서비스가 확인되지 않으면 아직 모델을 생성하지 않는다. 준비 후 다음을 실행하고 Entity creation successful 로그를 확인한다.

~~~bash
ros2 run ros_gz_sim create -world empty -name my_robot \
  -file /tmp/ch07_76_gripper.urdf -z 0.05
~~~

모델 생성에 실패하거나 이미 동명의 모델이 있으면 중단하고 해당 실습의 Gazebo를 정상 종료한 후 다시 시작한다. 성공하면 C에서 다음을 실행한 채 유지한다.

~~~bash
ros2 run ros_gz_bridge parameter_bridge \
  '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock'
~~~

### D. 컨트롤러 순차 활성화

~~~bash
ros2 run controller_manager spawner joint_state_broadcaster \
  --controller-manager /controller_manager --controller-manager-timeout 45
~~~

첫 spawner 성공 후 다음 명령을 실행한다.

~~~bash
ros2 run controller_manager spawner gripper_group_controller \
  --controller-manager /controller_manager --controller-manager-timeout 45
~~~

두 컨트롤러가 active이고 GazeboSimSystem이 확인된 뒤에만 아래 독립 진단 및 액션을 실행한다. 종료는 D 액션 정상 반환 이후 C(bridge), B(Gazebo), A(RSP)의 해당 터미널에서 Ctrl+C를 순서대로 사용한다. 타 실습의 프로세스를 일괄 종료하지 않는다. 해당 실습의 종료 오류와 잔류·다음 실습 복구는 별도 기록한다.

이 명령은 기존 CI 경로를 기반으로 작성했다. 독자용 다중 터미널 절차 전체와 GUI 수동 확인은 새 검수 Receipt 없이 PASS로 간주하지 않는다.

## 2. 실제 Gazebo 헤드리스 검수 — 공개 GitHub Actions

워크플로: 기존 자동검수
실행기: ci/ch07_76_gripper_once.sh
독립 관측기: ci/ch07_76_gripper_witness.py

기존 고정 GHCR Jazzy/Harmonic digest sha256:8288028a25df2dee0f8a4980231b0b9594bfd1048cdab9fc8ac49298e079e82f를 그대로 사용하며, 임시 Gazebo control 패키지만 설치한다. 기존 Gazebo empty.sdf에서 Ch07 로봇을 소환하고 실제 GazeboSimSystem 플러그인과 컨트롤러를 확인한다.

이 검수는 새로운 월드, 새 Docker 이미지, 실제 카메라, MoveIt 계획, 장애물 또는 물체 파지를 실행하지 않는다.

### 실습 진단 — ROS/Gazebo가 실행된 상태에서 터미널 D

~~~bash
source /opt/ros/jazzy/setup.bash
cd ~/physical_ai_ros2/Ch07/ros2_ws && source install/setup.bash

ros2 control list_hardware_components -c /controller_manager
ros2 control list_controllers -c /controller_manager
ros2 action list -t | grep gripper
ros2 topic echo /joint_states --once
~~~

**예상:** GazeboSimSystem이 실제로 존재, broadcaster 및 gripper_group_controller가 active, 그리퍼 FollowJointTrajectory action server와 2개 finger joint state 존재. Mock FakeSystem이면 이번 Gazebo 실물리 컨트롤러 시험으로 인정하지 않는다.

### 실행 명령 — 터미널 D

~~~bash
source /opt/ros/jazzy/setup.bash
cd ~/physical_ai_ros2/Ch07/ros2_ws
source install/setup.bash
ros2 run vision_basics gripper_controller
~~~

실제 순서대로 전송하고 Goal accepted, result SUCCEEDED/error_code==0, /joint_states의 각 손가락 목표 오차 0.003m 이내를 모두 확인한다. close에서 실제 관절 변화 0.010m 이상을 요구한다.

정상 로그 예상(실제 성공 주장 전에는 CI 로그에서 확인):

~~~text
CH07_76_REAL_JOINT_STATE_STREAM_READY
CH07_76_OPEN_ACTION_AND_MEASURED_JOINTS_PASS ...
CH07_76_CLOSE_ACTION_AND_MEASURED_JOINTS_PASS ...
CH07_76_SEQUENCE_OPEN_RESULT_THEN_CLOSE_REAL_FEEDBACK_PASS
CH07_76_INDEPENDENT_REAL_GAZEBO_FINGER_ACTION_AND_FINAL_JOINTS_PASS
~~~

실습이 끝나면 터미널 D의 액션이 정상 반환한다. C/B/A는 1-1절의 순서대로 별도 종료한다. 공개 CI의 로그·JSON과 종료 상태는 병합 전에 반드시 확인한다.

## 증거 및 경계

- PASS 후보: 실 GazeboSimSystem, 두 prismatic JointTrajectoryController 활성화, open/close 각 Action SUCCEEDED 및 실측 JointState, 독립 최종 위치 측정, 정상 종료.
- NOT_RUN: 실제 물체에 대한 접촉, 마찰 파라미터 최적화, 물체 파지·리프트, MoveIt 그리퍼 통합, 실물 로봇, WSLg GUI 영상.
- Ch07 §7.2 실제 RGB-D renderer Issue #127: BLOCKED 유지.
- Ch11 SaveMap 서비스 Issue #130: FAIL 유지(대체 Nav2 CLI PASS).
- Ch10 Issue #123: HOLD 유지.

그리퍼 Action이 성공했다고 실제 물체를 잡았다고 보고하지 않는다.


## 2026-11-13 공개 CI 실제 인수 기록 및 재검 원칙

> **Ch07 §7.6 실제 Gazebo 그리퍼 제어: 두 CI 증거를 결합한 범위 한정 PASS**. 실제 물체 파지/접촉/리프트는 NOT_RUN.
> 상세 원인과 SHA는 [SECTION_7_6_REPORT_KO.md](SECTION_7_6_REPORT_KO.md)를 참고한다.

- 실제 OPEN/CLOSE Goal과 관절 피드백을 확인한 기존 검수 기록에서는 기능이 성공했지만, 종료 스크립트 무한 반복으로 전체 Job이 FAIL이었다. **절대로 해당 Job을 CI 전체 PASS로 표현하지 않는다.**
- 하위 Bash 함수의 루프 변수 \`i\`가 호출자 \`cleanup()\`의 \`i\`를 덮어쓰는 동적 스코프 오류를 \`local attempt\`로 수정했다.
- 이후 기존 검수 기록는 세 소유 프로세스 그룹을 SIGTERM으로 각각 한 번씩 회수했으며 \`result.json\`에서 \`rc=0\`, \`TEARDOWN_SCOPE_PASS\`, \`action_retest=NOT_RUN\`을 확인했다.
- 두 버전의 \`gripper_controller.py\`는 동일한 blob SHA \`1c104193f29940ba565cc3a32cd35c5bf4e51f38\`이다. 성공한 OPEN/CLOSE는 재실행하지 않았다.
- **CI 모드:** 향후 그리퍼 소스/로봇 wrapper/검수기가 변경된 PR에서 전체 OPEN/CLOSE를 실행한다. 종료만 다시 분석할 경우 GitHub Actions의 \`Book Ch07 7.6 real Gazebo two-finger motion\`에서 **Run workflow → scope=teardown_only**를 선택한다. \`full\`은 실제 두 Goal 실행이다. 두 모드는 겹치는 증거를 생성하지 않는다.
- 실습에서 실제 물체가 잡혔는지 확인하려면 손가락 관절 수치 외에 물체 pose, 접촉 및 리프트 증거가 필요하다. 이번 절의 범위 한정 PASS로 물리 파지를 승인하지 않는다.

## R11 원고 대조 및 기존 기능 증거 재조회 (2026-12-10)

원고 234~236쪽의 단일 `gripper_joint`, `/gripper_controller/follow_joint_trajectory`, 0.08m 열기/0.0m 닫기 및 spin 전 sleep 예시는 현 모델에 적용하지 않는다. 위 두 prismatic 관절, 실제 action 이름, 각 0.005m/0.020m 및 결과 대기 순서를 따른다. 마찰을 과도하게 높이거나 물체를 관통하도록 닫는 예를 일반적인 안전 파지 방법으로 사용하지 않는다. 현재 실습은 위치 제어이며 힘 제한 동작·실제 물체 파지·리프트는 검수하지 않았다.

기존 기능 Job #43354355284 로그에서 OPEN 최대 오차 0.000250m, CLOSE 최대 오차 0.000499m, CLOSE 변화량 0.014726m, 독립 최종 위치 약 0.01999927m(양쪽)를 확인했다. 이 Job 전체는 종료 오류로 FAIL이다. 종료 전용 Job #43358805356의 세 소유 그룹 SIGTERM 회수 RC0은 별도 결과이며 액션 재실행은 NOT_RUN이다. 동일 그리퍼 소스 blob은 기존 기록과 일치한다. 기존 headless 검증 범위를 재사용하고 BookQA 독자 환경·GUI 등 아직 필요한 공백은 별도 유지한다. 실제 시뮬레이터를 기동하는 재현 절차는 기존 `ci/ch07_76_gripper_once.sh`의 RSP→Gazebo empty world→spawn→clock bridge→JSB→gripper spawner 순서이며 이 CI 실행기는 /work 컨테이너 전용이다. 단순히 1절 빌드 이후 액션만 보내서는 안 된다.

## R12 BookQA 실제 독자 환경 기능 검수 (2026-12-10)

기존 설치 overlay의 모델·제어기·그리퍼 소스 5개 blob을 확인하고 기존 CI와 같은 headless RSP→Gazebo→spawn→clock→JSB→gripper 순서로 실제 검수했다. SentinelX job_c5744450a8d1 RC0, 51.63초. OPEN 최대 오차 0.000182m, CLOSE 최대 오차 0.000552m, CLOSE 변화량 0.014612m, 독립 최종 JointState 두 손가락 모두 약 0.020m. 세 소유 그룹은 SIGINT만으로 RC0, 늦은 ROS graph 3/3 empty, Gazebo topic empty. host manifest 24/24 재해시. **헤드리스 기능·종료 범위 한정 PASS**이며 다중 터미널 전체 수동 실행, 신규 GUI·물체 파지·힘 제어·리프트·독립 offhost 원본은 미검수다. 기존 CI FAIL/종료 전용 PASS 이력은 유지한다. 위 12개 Bash fence bash -n 및 삽입 Python AST 통과.

## 종료 및 복구

해당 절에서 안내한 종료 절차를 우선합니다. 실습에서 직접 실행한 프로세스만 종료하고, 다른 장 또는 실물 로봇과 연결하지 않습니다. 별도 가상환경을 활성화했다면 종료 후 해제합니다.

## 다음 학습

[이전 실습](LAB_7_5_GUIDE_KO.md) · [다음 실습](LAB_7_7_GUIDE_KO.md) · [장 목차](../README.md)
