# LAB 10.7 — ROS 2 통합 제어 노드

[장 목차](../README.md) · [전체 목차](../../README.md)

> 저장소 위치와 실습별 환경을 먼저 확인합니다. 아래의 실행 명령과 정상 결과 및 제한 사항을 함께 읽습니다.

> **W10 독자 범위 정정 (2026-12-11):** 본문 문자열 인덱싱 및 /joint_commands JointState 예시는 실제 계약 아님. quadruped_controller_ros2 50Hz, 12 Float64 cmd_pos, .5초 명령 만료 및 파라미터 검증. 명령 적분 odom은 실측 이동과 다르다. 원고 인쇄쪽 353–359. 기존 결과와 실패 기록 유지. 신규 runtime PASS 아님.

> 구분: Ch12 문서와 같은 절별 단계식 운영. 이 가이드는 **재현 절차와 합격 기준**이지, 이미 Gazebo 실습을 통과했다는 증명서는 아니다.

## 1. 학습 성과

50Hz 노드의 LPF·동적 파라미터·TF/odometry를 공부하는 절이다. 원고의 `/joint_commands`↔Gazebo 토픽 계약은 현재 YAML과 다르며, 현행 `quadruped_controller_ros2`는 공통 제어 코어를 사용하며 G04 ROS fixture에서 검수되었다. 50Hz 자체 동적 물리 성공은 미검수.

## 2. 사전 구성 및 안전 게이트

리포지토리의 `Ch10/ros2_ws`만 별도로 사용하며, 다른 장의 `install/setup.bash` 잔존 source가 있으면 깨끗한 새 셸에서 진행한다.

```bash
source /opt/ros/jazzy/setup.bash
cd Ch10/ros2_ws
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
ros2 pkg prefix my_quadruped_bot
ros2 pkg executables my_quadruped_bot
```

사전 요구: Ubuntu 24.04/ROS 2 Jazzy/Gazebo Harmonic, `ros_gz_sim`·`ros_gz_bridge`·`robot_state_publisher`·`xacro`, Python NumPy 및 실습에 필요한 메시지 패키지. `colcon build`와 패키지 해석이 실패하면 **이후 제어 명령을 실행하지 않는다**. Xacro 치수, IK 모델 및 joint limit의 충돌은 [리뷰 보고서](SECTION_10_7_REPORT_KO.md)에서 먼저 확인한다.

## 3. 실제 명령 (한 줄씩 실행)

```bash
# Gazebo 터미널
ros2 launch my_quadruped_bot simulation.launch.py
# 새 터미널, 충돌하는 제어기 없이 통신 구조만 확인
ros2 run my_quadruped_bot quadruped_controller_ros2
ros2 node info /quadruped_controller
ros2 topic info /joint_states --verbose
ros2 topic echo /odom --once
ros2 param set /quadruped_controller alpha 0.2
ros2 param set /quadruped_controller gait_type pace
```

**주의:** 터미널마다 Jazzy 및 해당 Ch10 설치 환경을 source해야 한다. 예제에서 설명하는 노드의 publisher가 실제 존재하는지 `ros2 node info`, `ros2 topic info -v`로 검증한다. `ros2 topic pub -1` 단발 명령은 메시지 도착 후 velocity 상태가 갱신되는지 확인할 때만 사용하며 정지 watchdog이 없으면 실제 하드웨어에는 사용하지 않는다.

## 4. 측정·판정 체크리스트

1. [ ] **1단계:** ROS 2 50 Hz 타이머와 수신·송신 토픽을 확인한다.
2. [ ] **2단계:** `/joint_states`의 발행자 수 및 실제 물리 상태와 목표 각의 구분을 기록한다.
3. [ ] **3단계:** 파라미터 성공 응답만이 아니라 planner/frequency와 발 궤적에 실제 반영됐는지 확인한다.
4. [ ] **4단계:** odom/TF가 측정치가 아닌 적분 예측임을 실측 pose와 비교해 설명한다.

관측 결과에 `PASS / FAIL / NOT RUN` 상태를 구분해 남긴다. FAIL이라면 재현 명령, 예상값·실제값·로그, 변경한 파라미터의 전후를 기술한다. 10.8 이전에 IK-URDF 좌표계 불일치가 해결되지 않은 경우 속도나 힘을 임의로 증대하지 않는다.

## 5. 장애 처리 및 응용 실습

1. **통합 노드가 실제 보행 명령을 생성하지 않음** — 실제 GaitPlanner/TrajectoryGenerator/IK를 호출해 조인트별 목표를 계산하도록 구현.
2. **관측 토픽을 명령 토픽으로 오용** — 명령을 ROS_TO_GZ로 매핑된 12개 Float64 위치 제어 토픽으로 분리; `/joint_states`는 측정 전용.
3. **파라미터 검증과 적용이 분리** — 전 항목 검증 성공 후 원자적으로 적용하고 gait planner 상태를 재검증.
4. **추측 항법을 센서 측정 오도메트리처럼 해석할 위험** — `odom`을 command-integrated dead reckoning으로 표시하고 실제 Gazebo world pose 대비 오차 측정; 동일 odom→base_link TF를 둘 이상 발행하지 않는다.
5. **입력 명령 만료와 제어권 보호 부재** — watchdog, 속도 제한, 단독 publisher, clock/use_sim_time 및 리소스 검사.

## 6. 제출 Evidence

- [ ] `git rev-parse HEAD`, `ros2 doctor --report`, `gz sim --version` 등 환경 정보
- [ ] `ros2 node list`·`ros2 topic list -t`·필요한 `ros2 topic info -v`
- [ ] 시나리오별 시작 시각/실행 시간/명령/입력 값/관측 그래프 또는 로그
- [ ] 외란·회전 등의 주장에는 ground truth body pose·자세·관절상태 동반
- [ ] 실패 사례와 미실행 항목은 삭제하지 말고 분리 표기
- [ ] 현행 코드만으로 안정적 보행이 입증되지 않았다는 한계 서술

연결 문서: [SECTION_10_7_REPORT_KO.md](SECTION_10_7_REPORT_KO.md)

## 회복 브랜치 적용 사항 (CI 검수 결과)
- 50Hz 진입점은 실제 12개 Float64 명령을 생성하며 /joint_states에 명령을 발행하지 않는다. `alpha`(0~1, 0 제외), `step_freq`(0.5~3Hz), `gait_type` 및 `step_height`(0~0.08m) 검증/적용. `ros2 topic echo /quadruped_controller/state`로 적용 상태 확인.
- TF는 odom → base_footprint → base_link. 첫 링크는 명령 적분 추정, 나머지는 RSP와 실제 관절 상태; ground truth와 다르다. `ros2 run tf2_ros tf2_echo odom base_footprint`로 연결 확인. 단일 제어권 유지.
- G04 50Hz synthetic feedback 실제 ROS transport 검수 통과. G06 실제 동적 보행 및 G08 GUI 독자환경 검수와 구분한다.

> G07 CI 증거에 G08 Owner WSL2 GUI 및 L4 범위 한정 사용자 인수가 추가되었습니다. 최종 판정은 [개발 원장](recovery/CH10_STAGE_STATE.json)을 따르며, 기존 리뷰 보고서는 역사 기록으로 보존합니다.

> R05 물리 미션은 100Hz FSM 엔트리포인트로 수행했습니다. 50Hz 교육 진입점은 G04 ROS fixture 및 기존 G08 실제 GUI 정지/기립·TF·서비스 범위의 증거가 있습니다. 변경된 공유 어댑터에 대한 재검수 상태는 개발 원장을 확인하며, 50Hz 자체 동적 운동 성능은 미검수입니다. 신규 `locomotion_crouch`(0~0.08m), `locomotion_x_bias`(0~0.15m/s)는 궤적 전용 보정입니다.

> CI 범위별 증거는 [절별 검수 행렬](recovery/CH10_G07_LAB_EVIDENCE_MATRIX.json)을 참고하십시오. Owner WSL2 GUI 및 Ch10 L4 범위 한정 인수 완료. 최초 독자 OS 설치·전체 수동 GUI·도서 W10은 별도 미완료. 기존 HOLD는 역사 이력입니다.

## WSL2에서 관절 피드백과 시뮬레이션 시간 읽기
`/clock`과 `/joint_states`는 독립 DDS 경로로 전달된다. 두 메시지의 도착 순서가 곧 생성 순서는 아니다. 공유 제어기의 `~/state`에서 `feedback_detail`, `feedback_order_fallbacks`, `feedback_order_deferrals`, `block`, `preview_cancel_reason`를 함께 관찰한다. `causal_fallback`은 최대 20ms 앞선 최신 stamp 대신 100ms 이내의 과거 유효 관절 프레임을 사용한 경우이며, `future_deferred_no_publish`는 해당 과거 프레임도 없어 최대 50ms 동안 새 명령 발행을 보류한 경우이다. 미래 프레임을 직접 사용하지 않는다. 큰 시각 불연속, 유효하지 않은 프레임 또는 실제 500ms 피드백 만료는 기존 fail-closed 절차를 유지한다. 예고 없이 preview가 취소되면 새 명령을 추가하기 전에 상태·controller log·clock/joint stamp와 실제 Gazebo 자세를 기록한다. CI의 합성 피드백 회귀 및 실제 headless 보행 통과는 [개선 검수](recovery/G08_FEEDBACK_ORDER_CI_JOIN_KO.md)와 [물리 회귀](recovery/G08_REPAIR_PHYSICAL_CI_JOIN_KO.md)에 기록되었다. 실제 WSL2 재검수 상태는 [개발 원장](recovery/CH10_STAGE_STATE.json)을 따른다.

## 종료 및 복구

해당 절에서 안내한 종료 절차를 우선합니다. 실습에서 직접 실행한 프로세스만 종료하고, 다른 장 또는 실물 로봇과 연결하지 않습니다. 별도 가상환경을 활성화했다면 종료 후 해제합니다.

## 다음 학습

[이전 실습](LAB_10_6_GUIDE_KO.md) · [다음 실습](LAB_10_8_GUIDE_KO.md) · [장 목차](../README.md)
