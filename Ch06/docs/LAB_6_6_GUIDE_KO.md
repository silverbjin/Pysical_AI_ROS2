# Ch06 §6.6 — Gazebo Harmonic × ros2_control × MoveIt 통합 전 단계 검수

**기본 실습의 DB 의존성:** MongoDB 저장소 기능은 기본 계획·제어·인지 실습에 사용하지 않는다. ROS Jazzy의 현재 공식 APT/rosdep에서 `warehouse_ros_mongo`가 제공되지 않아 이 선택 DB 키만 제외한다. 나머지 의존성 오류는 해결 후 진행한다. MoveIt demo의 기본 `db=false`를 유지하며 DB 기능은 별도 미검수/HOLD이다. `package.xml`의 선택 DB 선언과 과거 오류 기록은 보존한다.

> Ubuntu 24.04 / ROS 2 Jazzy / Gazebo Harmonic. 이 실습은 시뮬레이션 전용이다. 실제 로봇 하드웨어에서는 실행하지 않는다.
> 앞서 검수한 §6.4 및 §6.5는 보존하며 재검하지 않는다.

## 학습 목표

1. 실제 Gazebo 로봇 엔티티가 생성되고, ros2_control 플러그인이 FakeSystem이 아닌 GazeboSimSystem으로 연결되는지 확인한다.
2. /clock, /joint_states, /controller_manager, /arm_group_controller/follow_joint_trajectory가 하나의 시뮬레이션에서 연결되는지 확인한다.
3. FollowJointTrajectory action 결과와 실제 관절 피드백 및 시각을 기준으로 동작을 판정한다.
4. **컨트롤러-물리 연동 PASS와 MoveIt 전체 통합 PASS를 분리**한다.

## 기존 결함과 이번 최소 교정

기존 Gazebo_moveit.launch.py는 Gazebo 시작, 모델 생성, 컨트롤러 활성화를 모두 동시에 요청하여 startup race가 발생할 수 있었다. 새 버전은 실제 모델 생성 프로세스 종료 후 joint_state_broadcaster를 시작하고, 그 spawner가 종료된 후 arm_group_controller를 시작한다. 각 spawner의 대기 시간도 유한하게 둔다. 성공은 readiness 실제 상태로 확인한다.

동일한 런치에 headless 및 start_rviz 인자를 추가했다. 기존 GUI 시작값은 유지했으며, CI에서만 Gazebo 서버 모드와 RViz 비활성화를 사용한다.

## 환경 구축 — 터미널 A

~~~bash
source /opt/ros/jazzy/setup.bash
cd ~/Pysical_AI_ROS2/Ch06/ros2_ws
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
cd ~/Pysical_AI_ROS2/Ch06/ros2_ws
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
cd ~/Pysical_AI_ROS2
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

## CI 판정 경계

- 공개 CI: .github/workflows/book-ch06-gazebo-66.yml
- 실행기: ci/ch06_66_gazebo_once.sh
- Source SHA, GHCR 고정 digest, 설치 버전, 생성된 URDF, Launch 원본 로그, 실제 Gazebo hardware, /clock, /joint_states, Action result, 독립 JSON 검증과 shutdown를 증거로 남긴다.
- 이번 성공 가능 범위: **Gazebo 실제 controller/action/관절 피드백 연결**.
- 아직 NOT_RUN: MoveIt 계획을 실제 Gazebo로 전달하는 end-to-end 계획, 그리퍼 동작, GUI 시각 인수, 물체 파지, 실물 로봇, Ch10.
- 이미 검수한 Ch06 §6.4·§6.5는 새로운 CI에서 다시 실행하지 않는다.

[이전 정적 검토](SECTION_6_6_REPORT_KO.md)의 결함 근거는 보존한다. 실제 CI에서 성공한 부분과 아직 검증되지 않은 부분을 분리하여 보고한다.

## R11 원고 및 기존 통합 CI 정합성 (2026-12-10)

원고 200~201쪽의 `demo_gazebo.launch.py` 및 `ros2 run my_robot_control hello_moveit`를 그대로 사용하지 않는다. 실제 launch는 위의 `Gazebo_moveit.launch.py`이며 `hello_node`는 6.4의 mock 전용 진입점이다. 실제 Gazebo 연결은 기존 [통합 CI #43347410213](https://github.com/silverbjin/Pysical_AI_ROS2/actions/runs/43347410213)의 `ci/ch06_66_moveit_gazebo_once.sh` 및 `ci/ch06_66_moveit_gazebo_probe.py`를 사용한 별도 검증 경로이다. 이 실행 로그에서 실제 MoveItPy OMPL 계획·GazeboSimSystem 액션 실행·5관절 피드백, 최대 오차 0.041380rad(기준 0.06rad 이하), 독립 receipt PASS를 확인했다. CI 전체 성공과 vendor SIGTERM 종료를 구분하고 MoveItPy destructor 미검수, GUI·실물·그리퍼 NOT_RUN을 유지한다. 기존 상단의 NOT_RUN 문구는 컨트롤러 전용 단계의 역사이며 이 후속 통합 CI의 성공과 구분한다. 동일 증거 범위의 계획/제어 반복 실행은 하지 않되 WSLg의 필수 GUI 및 해당 환경 복구 공백은 별도 검수한다. 실물 로봇 및 mock 전용 옵션의 Gazebo 혼용 금지.

## R12 BookQA MoveGroup 종료 제한 (2026-12-10)

R11 실제 GUI stationary readiness는 통과했으나 MoveGroup -11 및 Gazebo -15가 관측되었다. R12 `job_74d2c23595f0`는 같은 설치 launch blob을 확인한 뒤 RViz 없는 headless Gazebo에서 arm controller 활성화까지 기동하고 MoveGroup에만 SIGINT를 먼저 보냈다. MoveGroup -11이 재현되었고 Gazebo는 이후 -2, launch RC0, 소유 그룹 잔류 0이었다. 이 진단은 정상 종료 PASS가 아니다. RViz 및 동시 그룹 종료는 재현의 필수 조건이 아니며 로컬 원인 확정용 stack trace는 아직 없다. [MoveIt2 #3680](https://github.com/moveit/moveit2/issues/3680)의 별도 upstream 보고 및 2.12.4 소스의 Executor/플러그인 소멸 순서는 후보 원인이다. 검증되지 않은 라이브러리 preload·종료 오류 은폐·기능 제거를 적용하지 않는다. 기존 계획/실제 관절 동작 범위와 별도로 제품 노드 종료 FAIL 및 수동 GUI 미검수를 유지한다.


## R17 실제 BookQA WSL2 패치 후보 검수 (2026-12-11)

공식 MoveIt2 고정 아카이브(1ade0e9dcf50dbbbc3a984b995c786cf12736235)의 189개 파일·2개 Git tree를 검증하고 기존 R13 패치를 격리 overlay에 적용했다. 시스템 APT 패키지를 교체하지 않았으며 planning/move_group 두 패키지 빌드 RC0. 실제 패치 executable/library maps, GazeboSimSystem, Gazebo/RViz 창 및 MoveGroup 직접 /move_action의 OMPL named-ready 실행을 검수했다. R17 R02는 385개 JointState 샘플, joint3 0→1.560111rad, 최대 오차 0.010689rad(기존 0.06rad 기준), action status4/MoveIt SUCCESS1, MoveGroup child exit0, owned residual0, ROS Graph/Gazebo transport 복구를 확인했다. 결과는 **패치 후보의 실제 직접 MoveGroup 액션·정상 종료 범위 PASS**이며 전체 GUI 인수 또는 독자 기본 설치 변경이 아니다.

R17 R01의 MoveItPy 클라이언트 초기화는 `qos_overrides./clock.subscription.durability` InvalidParameterValueException, RC -6으로 실패했다. R02에서는 독립적인 공식 MoveGroup 액션을 사용했으므로 MoveItPy 경로를 수리했다는 뜻이 아니다. 또한 R02 명시적 MoveGroup 종료 후 RViz -11, Gazebo vendor -2 원본 RED가 남았다. 수동 화면 관찰 및 RViz 종료 순서 회귀는 미검수다. 원고와 독자 기본 설치는 기존 승인 범위만 사용하고 검증되지 않은 시스템 패키지 교체·실물 제어를 금지한다. 기존 R12/R14 실패는 보존한다.

## R19/R20 독자용 격리 MoveIt overlay (후보)

R19 실제 WSL2에서 두 패치 적용 후 MoveItPy의 OMPL 계획, Gazebo 실제 관절 구동(최대 오차 0.041383rad ≤ 0.06), 정상 소멸자 및 MoveGroup/RViz exit0, 동일 부팅 ROS 복구를 확인했다. Gazebo vendor -2는 기록 보존. 수동 화면 및 다른 버전은 미검수다.

R20 설치 스크립트는 기존 ROS Jazzy 패키지를 교체하지 않고 두 패치를 **새 디렉터리**에 빌드한다. 정확한 R19 검증 버전만 허용한다. 버전이 다르면 중단하고 기존 공식 패키지에서 문제가 재현되는지 확인한다. 임의 다운그레이드나 시스템 패키지 덮어쓰기는 하지 않는다. ROS 2/MoveIt/Gazebo 및 빌드 의존성은 먼저 준비되어 있어야 한다. 아래는 후보 설치 경로이며 새로운 독자 설치 검수 결과는 R20 원장을 참조한다.

~~~bash
# 새 Ubuntu 터미널, 다른 장/venv overlay 없음
cd ~/Pysical_AI_ROS2  # 실제 clone 경로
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
cd ~/Pysical_AI_ROS2  # 실제 clone 경로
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
