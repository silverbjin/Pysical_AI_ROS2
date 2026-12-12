# LAB 5.6 — 사인파 Hello Robot 검증 프로젝트

[장 목차](../README.md) · [전체 목차](../../README.md)

> 저장소 위치와 실습별 환경을 먼저 확인합니다. 아래의 실행 명령과 정상 결과 및 제한 사항을 함께 읽습니다.

## 공통 환경과 주의사항
- 전제: Ubuntu 24.04(WSL2 가능), ROS 2 Jazzy, Gazebo Harmonic 및 ros2_control/gz_ros2_control/ros_gz_* 관련 패키지 설치. 실제 설치/동작은 본 문서 작업 환경에서 검증하지 못했다.
- 저장소 루트가 홈 폴더에 있지 않다면 아래 경로를 본인의 체크아웃 경로로 바꾼다.
- 다른 장의 install 경로가 AMENT_PREFIX_PATH에 겹치면 엉뚱한 URDF가 선택될 수 있다. 새 터미널에서 /opt/ros/jazzy/setup.bash만 먼저 source한다.
- 로봇이 예기치 않게 움직이거나 controller inactive면 명령 노드를 중지하고 상태를 점검한다. 본 예제는 실제 로봇에 바로 적용하지 않는다.

~~~bash
cd ~/physical_ai_ros2/Ch05/ros2_ws
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --packages-select manipulation_basics
source install/setup.bash
ros2 pkg prefix manipulation_basics
ros2 pkg executables manipulation_basics
~~~

빌드 또는 패키지 조회가 실패하면 이후 단계로 넘어가지 않는다. 특히 xacro, ros_gz_sim, ros_gz_bridge, gz_ros2_control, controller_manager, joint_trajectory_controller, robot_state_publisher, rviz2가 현재 환경에서 사용 가능한지 점검한다.

## 학습 목표
서로 다른 각주파수로 만든 4관절 궤적의 단위와 시뮬레이션 시간을 이해하고, 목표 신호와 실제 상태의 차이 및 빠른 반복 발행의 위험을 관찰한다.

## 수학 계약 및 사전 위험 확인
- joint1 = 0.3 sin(1.0t) rad: 각주파수 ω=1.0 rad/s, 주기≈6.28초, 최대 속도≈0.3 rad/s.
- joint4 = 0.5 sin(4.0t) rad: ω=4.0 rad/s, 주기≈1.57초, 최대 속도=2.0 rad/s.
- 고정 자세 joint2=-0.5rad, joint3=0.8rad. **수정 전 노드**는 첫 명령에서 이 자세로 0.02초 안에 도달하도록 요구할 수 있었다. 현재 코드는 먼저 3초짜리 단일 시작 자세 전환 명령을 보내고, 실제 `/joint_states`가 시작 자세에 접근했을 때에만 사인파를 발행한다. URDF joint4 velocity limit=2.0rad/s이므로 물리 안정성을 미리 보장할 수 없다.
- 무부하 가상환경에서만 관찰하고, 불안정하면 즉시 Ctrl+C로 중단한다. 시작 3초 궤적과 실측 기준 검수는 실물 하드웨어 안전 인증이 아니다.

## 실습 1 — 시계·컨트롤러 준비
5.2절 시뮬레이터 실행 후:
~~~bash
cd ~/physical_ai_ros2/Ch05/ros2_ws
source /opt/ros/jazzy/setup.bash
source install/setup.bash
ros2 topic echo /clock --once
ros2 control list_controllers
ros2 topic info /arm_controller/joint_trajectory -v
~~~

이전에 실행한 simple_controller는 반드시 종료한다. clock이 들어오고 arm_controller가 active인 상태에서만 wave_hello를 켠다.

## 실습 2 — 올바른 시간 옵션으로 노드 실행
~~~bash
ros2 run manipulation_basics wave_hello --ros-args -p use_sim_time:=true
~~~

다른 터미널에서:
~~~bash
ros2 param get /wave_hello_node use_sim_time
ros2 topic echo /arm_controller/joint_trajectory --once
ros2 topic echo /joint_states --once
ros2 topic hz /joint_states
~~~

실제 저장소는 get_clock()을 사용하지만 use_sim_time을 내부에서 켜지 않는다. 따라서 위 CLI 파라미터가 중요하다. ROS 시간 0 근처의 초기화, 시뮬레이션 pause/재시작, 시계 점프에서도 재현성이 확보되는지 추가 확인해야 한다.

## 실습 3 — 그래프로 원리 검증
~~~bash
ros2 run rqt_plot rqt_plot
~~~

먼저 /joint_states의 name 배열에서 joint1과 joint4의 실제 인덱스를 찾는다. 두 관절 position을 각각 추가하고 적어도 13초 동안 관찰한다. 주기 약 6.28초와 1.57초가 나타나는지 확인한다. 원하는 목표 진폭과 실제 측정 진폭이 일치하는지는 별도의 오차 문제다. 현재 코드는 20ms마다 단일 점 trajectory를 교체하므로 메시지 수신률·추종·지터를 측정하지 않고 '완벽한 사인 곡선'이라 판정하지 않는다.

## 실습 4 — 개선 과제(코드 수정 후 별도 검증)
1. 안전한 시작 포즈로 2~3초 이동한 후에 파형을 시작한다.
2. joint4의 진폭/각주파수를 낮춰 최대 속도에 여유를 둔다.
3. 타임스탬프 기반 multi-point trajectory와 현재 20ms 재전송 방식을 비교한다.
4. 각 관절 추종 오차, 발행/수신 주기, 종료 후 마지막 위치 유지 여부를 기록한다.

## 오류 진단
- 두 노드가 같은 토픽 발행: simple_controller를 중지하고 재시도.
- 그래프가 튀거나 멈춤: /clock의 연속성, sim_time, controller 상태, 목표가 너무 급한지 확인.
- RViz 동작만 확인됨: Gazebo 물리 joint_states 및 실제 오차까지 검증해야 성공 판정 가능.

## 제출할 증거와 학습 확인
- 실행에 사용한 ROS/Gazebo 버전, 체크아웃 커밋, 빌드 성공/실패 및 종료코드, 사용 명령을 기록한다.
- 예상 출력은 체크 조건이지 본 문서 작성자가 실제 관측했다는 뜻이 아니다. 오류 시 로그를 그대로 남기고 우회·추측으로 PASS 처리하지 않는다.
- 5.6절 대응 리뷰: [SECTION_5_6_REPORT_KO.md](SECTION_5_6_REPORT_KO.md). 원고/구현 차이와 제한을 함께 읽는다.

---

## 2026-11 실제 Gazebo 움직임 검수: 원본 wave_hello 전용

기존 Ch05 `simple_controller` 실측 관절 이동 및 추종 증거는 보존하고 재실행하지 않는다. 이번 공개 GitHub Actions는 **원본 `ros2 run manipulation_basics wave_hello --ros-args -p use_sim_time:=true`를 실행**하여 관절 명령과 실제 Gazebo `/joint_states`를 동시에 관찰한다.

- 고정 이미지: `ghcr.io/silverbjin/pysical-ai-book-gazebo@sha256:8288028a25df2dee0f8a4980231b0b9594bfd1048cdab9fc8ac49298e079e82f`. 재빌드 없이 기존 `ci/docker/next_scope.sh`의 Ch05 실제 Controller Manager/arm_controller 준비 경로를 재사용한다.
- 실행기: `BOOK_WAVE=1 bash ci/docker/next_scope.sh Ch05`. 독립 ROS 구독기: `ci/docker/verify_ch05_wave.py`; 전용 GitHub Actions: 기존 자동검수.
- 12초 동안 네 관절의 명령·실측을 수집한다. 발행 메시지가 최소 160건, 관절 실측 최소 60건, 발행 median 주기가 0.008~0.075초여야 한다. joint1 명령 진폭 span≥0.45rad, joint4≥0.70rad, 실제 관절 movement span이 각 ≥0.15rad이어야 한다.
- 모든 실제 명령의 `time_from_start`는 정상 파형 구간은 기존의 20ms이고, 시작 자세는 단 한 번 3초 horizon 명령을 내보낸 뒤 실측 허용오차 0.15rad 내 도달할 때만 파형을 시작하도록 개선했다. 이 사실을 물리 안전성 PASS로 해석하지 않는다.
- 정상 증거는 원본 `wave_receipt.json`, DDS 실제 메시지 수와 관절 이동량, 소스 SHA, GHCR digest, Actions run ID와 원본 Artifact, 종료 상태를 포함한다. 관측 성공을 실물 하드웨어의 안전한 제어, 안정적인 50Hz 추종, 충분한 시작 램프나 장시간 연속 동작 PASS로 승격하지 않는다.
- 기대 로그: `CH05_56_REAL_GAZEBO_WAVE_COMMAND_AND_JOINT_MOVEMENT_SCOPED_PASS`. 실행하지 못했거나 값이 부족하면 FAIL/BLOCKED를 그대로 둔다. Ch10 Issue #123은 계속 HOLD.

### 실제 CI에서 발견한 시작 자세 과도응답과 최소 수정

- 최초 공개 CI 기존 검수 기록의 원본 Artifact #14014268057에서 원본 50Hz 사인파 명령 398건, Gazebo 실측 관절 상태 1,153건을 확인했다. joint1·joint4는 실제 움직였으나, 고정 목표 joint2·joint3의 초기 실측 span이 약 **1.3965rad·2.0937rad**로 커서 시작 단계의 물리적 안정성은 승인하지 않았다.
- **최소 수정:** wave_hello_node는 실제 `/joint_states`를 먼저 기다린다. 처음에 `(0,-0.5,0.8,0)`rad 목표로 `time_from_start=3s`의 한 개 trajectory를 보낸 뒤, 관절 네 개의 실측 오차가 각각 0.15rad 안에 들어올 때 원래의 50Hz 파형을 시작한다. 6초 안에 이 조건을 충족하지 못하면 사인파 명령을 시작하지 않는다. 사인파 자체의 각주파수·진폭은 변경하지 않았다.
- 후속 공개 CI는 초기 3초 ramp 한 건, 그 뒤의 실제 사인파 명령, Gazebo 실측 joint2/3 과도응답 범위, joint1/4 실측 움직임 및 중복 Goal이 없는지를 확인한다. 결과가 실패하면 기준을 완화하지 말고 실제 첫 실패 경계를 기록한다.
- 실물 로봇의 토크·가속도·온도 안전은 여전히 NOT_RUN이며, Ch10 HOLD 유지.


## 출판사 3교 정오표 — R16
**필수 정오표(원고 168–170쪽):** 코드의 ω는 각주파수(rad/s), 실제 발행 목표 주기는 0.02초(50 Hz)이고 0.01초가 아니다. 현재 wave_hello_node.py는 wall time.time()으로 위상을 계산하지 않고 ROS clock을 사용하며 joint4 위상차 -0.5는 구현에 없다. 원고의 축약 코드로 덮어쓰지 않고 기존 3초 시작 램프와 실제 관절 피드백 오차 0.15rad 이내, 명령 subscriber 매칭 후 파형 시작 계약을 보존한다. 신선한 피드백이 없는 동안에는 초기 시작을 보류하며, 6초는 ROS 시간 기준 램프 이후 자세 오차 판정 경계이지 전체 실행 wall-clock timeout이 아니다. 실제 파형 모드의 지속적 안전 watchdog은 입증되지 않았다. `use_sim_time:=true`를 명시하고 기존 simple_controller를 종료한 뒤 실행한다. rqt_plot 인덱스는 실제 name 배열로 확인하며 사인파 추종·부드러움·물리 안전은 관측 없이 보장하지 않는다.

## 종료 및 복구

해당 절에서 안내한 종료 절차를 우선합니다. 실습에서 직접 실행한 프로세스만 종료하고, 다른 장 또는 실물 로봇과 연결하지 않습니다. 별도 가상환경을 활성화했다면 종료 후 해제합니다.

## 다음 학습

[이전 실습](LAB_5_5_GUIDE_KO.md) · [다음 장](../../Ch06/README.md) · [장 목차](../README.md)
