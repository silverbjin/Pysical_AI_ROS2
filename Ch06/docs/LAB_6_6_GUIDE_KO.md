# LAB 6.6 — Gazebo Harmonic과 MoveIt 실제 물리 연동

**기본 실습의 DB 의존성:** MongoDB 저장소 기능은 기본 계획·제어·인지 실습에 사용하지 않는다. ROS Jazzy의 현재 공식 APT/rosdep에서 `warehouse_ros_mongo`가 제공되지 않아 이 선택 DB 키만 제외한다. 나머지 의존성 오류는 해결 후 진행한다. MoveIt demo의 기본 `db=false`를 유지하며 DB 기능은 별도 미검수/HOLD이다. `package.xml`의 선택 DB 선언과 과거 오류 기록은 보존한다.

> Ubuntu 24.04 / ROS 2 Jazzy / Gazebo Harmonic. 이 실습은 시뮬레이션 전용이다. 실제 로봇 하드웨어에서는 실행하지 않는다.
> 6.4 및 6.5의 가상 제어기 실습과 구분합니다.

## 학습 목표

1. 실제 Gazebo 로봇 엔티티가 생성되고, ros2_control 플러그인이 FakeSystem이 아닌 GazeboSimSystem으로 연결되는지 확인한다.
2. /clock, /joint_states, /controller_manager, /arm_group_controller/follow_joint_trajectory가 하나의 시뮬레이션에서 연결되는지 확인한다.
3. FollowJointTrajectory action 결과와 실제 관절 피드백 및 시각을 기준으로 동작을 판정한다.
4. **컨트롤러-물리 연동 PASS와 MoveIt 전체 통합 PASS를 분리**한다.

## 핵심 코드 동작 원리

기존 Gazebo_moveit.launch.py는 Gazebo 시작, 모델 생성, 컨트롤러 활성화를 모두 동시에 요청하여 startup race가 발생할 수 있었다. 새 버전은 실제 모델 생성 프로세스 종료 후 joint_state_broadcaster를 시작하고, 그 spawner가 종료된 후 arm_group_controller를 시작한다. 각 spawner의 대기 시간도 유한하게 둔다. 성공은 readiness 실제 상태로 확인한다.

동일한 런치에 headless 및 start_rviz 인자를 추가했다. 기존 GUI 시작값은 유지했으며, CI에서만 Gazebo 서버 모드와 RViz 비활성화를 사용한다.

## 환경 구축 — 터미널 A

~~~bash
source /opt/ros/jazzy/setup.bash
cd ~/physical_ai_ros2/Ch06/ros2_ws
rosdep install --from-paths src --ignore-src -y --rosdistro jazzy --skip-keys warehouse_ros_mongo
colcon build --symlink-install --packages-select \
  my_robot_description my_robot_moveit_config my_robot_control
source install/setup.bash

ros2 pkg prefix gz_ros2_control
ros2 pkg prefix ros_gz_sim
~~~

필요한 MoveIt 및 Gazebo 관련 패키지는 사전에 설치되어 있어야 한다. 실습 전 다른 Ch의 같은 패키지 overlay를 source하지 않은 새 터미널을 사용한다.

### GUI 시연: 터미널 A 계속 사용

~~~bash
ros2 launch my_robot_moveit_config Gazebo_moveit.launch.py use_sim_time:=true
~~~

**예상:** Gazebo 월드와 로봇, RViz 창, 생성 성공 로그가 나타난다. GPU/WSLg 화면은 CI에서 검수할 수 없으므로 현장 WSL2에서 직접 확인한다. 화면만 떴다고 컨트롤러 동작이 검증된 것은 아니다.

### GUI 없이 동일한 실제 Gazebo 서버 실행

~~~bash
ros2 launch my_robot_moveit_config Gazebo_moveit.launch.py \
  use_sim_time:=true headless:=true start_rviz:=false
~~~

이 명령은 렌더러를 제외하지만 **실제 Gazebo 물리 및 gz_ros2_control 플러그인**은 사용한다. fake ros2_control 전용 §6.4 런치가 아니다.

## 토픽·액션·모델 연결 확인 — 새 터미널 B

~~~bash
source /opt/ros/jazzy/setup.bash
cd ~/physical_ai_ros2/Ch06/ros2_ws
source install/setup.bash

ros2 control list_controllers -c /controller_manager
ros2 control list_hardware_components -c /controller_manager
ros2 action list -t | grep follow_joint_trajectory
ros2 topic echo /clock --once
ros2 topic echo /joint_states --once
~~~

**예상:** 두 컨트롤러가 active, hardware component가 GazeboSimSystem, FollowJointTrajectory 서버 존재, /clock과 /joint_states의 헤더 시각 증가. FakeSystem이라면 **이번 시험을 시작하지 않는다**.

## 실제 Gazebo Action 한 번의 제어 검증 — 터미널 B

이 동작은 시뮬레이션에서 단일 관절의 작은 목표값만 설정한다. MoveIt path planning을 호출하지 않으므로 **최종 MoveIt 통합 시연 PASS가 아니다**.

~~~bash
cd ~/physical_ai_ros2
CH06_66_RECEIPT="$PWD/ch06_66_gazebo_receipt.json" \
python3 ci/ch06_66_gazebo_action_probe.py

echo "exit=$?"
python3 -m json.tool "$PWD/ch06_66_gazebo_receipt.json"
~~~

**정상 시 기대 로그(실제 수치는 동작 후 확인):**

~~~text
CH06_66_SIM_CLOCK_AND_JOINT_STREAM_PASS ...
CH06_66_ACTUAL_GAZEBO_ACTION_SERVER_PASS
CH06_66_GAZEBO_GOAL_ACCEPTED
CH06_66_GAZEBO_FOLLOW_JOINT_TRAJECTORY_SUCCEEDED ...
CH06_66_GAZEBO_JOINT_MOTION_FEEDBACK_PASS ...
CH06_66_CONTROLLER_GAZEBO_SCOPE_PASS_MOVEIT_PLANNING_NOT_RUN
exit=0
~~~

한 번의 Goal accepted만으로 성공이 아니다. result status 성공과 실제 joint3가 0.20rad 이상 변화했고 마지막 목표 오차가 0.08rad 미만이며, /clock 2초 이상 진행, 액션 피드백 1개 이상을 모두 증명해야 한다.

실습 종료 시 터미널 A에서 Ctrl+C로 launch를 정상 종료하고, 터미널 B 작업을 종료한다.

## 실제 통합 검수 범위와 한계

위 단일 Action 시험은 MoveIt 계획을 호출하지 않습니다. 후속 실제 WSL2 검수에서는 공식 고정 MoveIt 소스의 격리 overlay로 OMPL 계획·GazeboSimSystem 실행과 관절 오차를 확인했습니다. 최근 대표 시험의 최대 관절 오차는 0.048842rad(기준 0.06rad), MoveItPy 및 제품 노드 종료 0이었습니다. Gazebo vendor SIGTERM 종료(-15)는 별도 RED로 남으며 정상 vendor 종료로 해석하지 않습니다. 이전 MoveGroup/RViz 비정상 종료 및 MoveItPy 초기화 실패 이력이 있으며 모든 버전·수동 화면·실물·그리퍼·파지를 검수한 것은 아닙니다. 다른 버전의 시스템 패키지를 임의 교체하지 않습니다.

## 사전 준비 — 독자용 격리 MoveIt overlay

R19 실제 WSL2에서 두 패치 적용 후 MoveItPy의 OMPL 계획, Gazebo 실제 관절 구동(최대 오차 0.041383rad ≤ 0.06), 정상 소멸자 및 MoveGroup/RViz exit0, 동일 부팅 ROS 복구를 확인했다. Gazebo vendor -2는 기록 보존. 수동 화면 및 다른 버전은 미검수다.

R20 설치 스크립트는 기존 ROS Jazzy 패키지를 교체하지 않고 두 패치를 **새 디렉터리**에 빌드한다. 정확한 R19 검증 버전만 허용한다. 버전이 다르면 중단하고 기존 공식 패키지에서 문제가 재현되는지 확인한다. 임의 다운그레이드나 시스템 패키지 덮어쓰기는 하지 않는다. ROS 2/MoveIt/Gazebo 및 빌드 의존성은 먼저 준비되어 있어야 한다. 아래는 기존 검수된 설치 경로입니다. 정확한 버전 확인을 우선합니다.

~~~bash
# 새 Ubuntu 터미널, 다른 장/venv overlay 없음
cd ~/physical_ai_ros2  # 실제 clone 경로
bash ci/ch06_reader_moveit_overlay.sh "$HOME/ch06-moveit-overlay"
source /opt/ros/jazzy/setup.bash
source "$HOME/ch06-moveit-overlay/install/local_setup.bash"
cd Ch06/ros2_ws
rosdep install --from-paths src --ignore-src -y --rosdistro jazzy --skip-keys warehouse_ros_mongo
colcon build --symlink-install --packages-select my_robot_description my_robot_moveit_config my_robot_control
source install/local_setup.bash
ros2 pkg prefix moveit_ros_planning
ros2 pkg prefix moveit_ros_move_group
ros2 launch my_robot_moveit_config Gazebo_moveit.launch.py use_sim_time:=true
~~~

추가 터미널도 동일한 순서로 ROS → 후보 overlay → Ch06 overlay를 source한다. GUI의 RViz를 먼저 닫고 MoveGroup/launch를 종료한다. 강제 전역 kill이나 실물 로봇에서는 적용하지 않는다. 일반 소스 설치를 복구하려면 새 터미널에서 후보 overlay를 source하지 않는다. 기존 설치를 삭제하지 않는다.

### 실제 계획·동작 및 정상 종료 — 후보 overlay가 검증된 경우

시뮬레이션 전용의 별도 ROS domain과 Gazebo partition을 터미널 A/B에서 **동일하게** 설정한다. 다른 ROS/실물 로봇 그래프와 연결하지 않는다. A에서 위 launch를 실행하기 전에 다음 환경을 설정하고, B도 같은 값을 사용한다.

~~~bash
export ROS_DOMAIN_ID=69 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST GZ_PARTITION=ch06_reader_lab
~~~

B에서 앞의 GazeboSimSystem/active controllers/clock/joint_states 확인을 완료한 뒤, 새 증거 폴더에서 실제 MoveItPy 계획을 실행한다. 이전 direct controller probe는 별도 단계이며 동시에 실행하지 않는다.

~~~bash
cd ~/physical_ai_ros2  # 실제 clone 경로
OUT=$(mktemp -d "$HOME/ch06-reader-motion.XXXXXX")
CH06_66_GAZEBO_VERIFIED=1 CH06_66_NORMAL_EXIT=1 \
  CH06_66_EXPECTED_OVERLAY="$HOME/ch06-moveit-overlay/install" \
  CH06_66_MOVEIT_RECEIPT="$OUT/motion.json" \
  python3 ci/ch06_66_moveit_gazebo_probe.py
rc=$?
printf 'exit=%s\n' "$rc"
python3 -m json.tool "$OUT/motion.json"
~~~

정상 종료 코드 0과 실제 execution SUCCEEDED, 최대 오차 0.06rad 이하를 모두 확인한다. JSON의 PENDING_PROCESS_EXIT_VERIFICATION은 **프로세스 종료 전 저장한 상태**이며 종료 코드를 별도로 확인해야 한다. 이전 CI의 execv 종료 경로와 구별한다. RViz 먼저 닫고 launch를 Ctrl+C로 종료하여 실제 그래프가 비어 있는지 확인한다.

R20 단일 overlay 빌드 RC0 및 R02 실제 검수 RC0. 첫 R01 `/clock` 자동 타입 검색 실패는 보존한다. 시뮬레이터 기동 후 실제 수신을 확인할 때 `ros2 topic echo /clock rosgraph_msgs/msg/Clock --qos-reliability best_effort --once` 및 `ros2 topic echo /joint_states sensor_msgs/msg/JointState --qos-reliability best_effort --once`를 사용한다. R02 최대 오차 0.041766rad, MoveItPy/MoveGroup/RViz exit0, graph 및 소유 잔류 없음. Gazebo vendor -2 보존. 이미 확보한 공식 아카이브 재사용 및 기존 설치 의존성 환경의 범위 한정 검수다.

[이전 실습](LAB_6_5_GUIDE_KO.md) · [다음 실습](LAB_6_7_GUIDE_KO.md) · [6장 목차](../README.md)
