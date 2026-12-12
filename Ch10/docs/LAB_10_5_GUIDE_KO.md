# LAB 10.5 — 트롯 보행과 FSM 통합

[장 목차](../README.md) · [전체 목차](../../README.md)

> 저장소 위치와 실습별 환경을 먼저 확인합니다. 아래의 실행 명령과 정상 결과 및 제한 사항을 함께 읽습니다.

> **W10 독자 범위 정정 (2026-12-11):** 본문 미정의 변수와 문자열 R 판정(RL 포함), IK 실패 임의 자세 적용은 개념 예시. 실제 trot_controllerFSM, G08 프로파일 gait_period .8, step_height .07, crouch .06, x_bias .15 및 저속 .05m/s부터 확인. 원고 인쇄쪽 342–346 (집중). 기존 결과와 실패 기록 유지. 신규 runtime PASS 아님.

> 구분: Ch12 문서와 같은 절별 단계식 운영. 이 가이드는 **재현 절차와 합격 기준**이지, 이미 Gazebo 실습을 통과했다는 증명서는 아니다.

## 1. 학습 성과

FL/RR과 FR/RL의 대각선 대칭 궤적, 기립→정지→보행→감속/복구 FSM, 선속도/요속도의 발끝 변환을 연결한다. 현행 `trot_controllerFSM`은 G06-R05의 명시적 trot 프로파일에서 실제 headless Gazebo 동적 검수를 통과했다. G08에서 명시적 trot 프로파일의 Owner WSLg 검수를 완료했습니다.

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

사전 요구: Ubuntu 24.04/ROS 2 Jazzy/Gazebo Harmonic, `ros_gz_sim`·`ros_gz_bridge`·`robot_state_publisher`·`xacro`, Python NumPy 및 실습에 필요한 메시지 패키지. `colcon build`와 패키지 해석이 실패하면 **이후 제어 명령을 실행하지 않는다**. Xacro 치수, IK 모델 및 joint limit의 충돌은 [리뷰 보고서](SECTION_10_5_REPORT_KO.md)에서 먼저 확인한다.

## 3. 실제 명령 (한 줄씩 실행)

```bash
# 터미널 A: Gazebo (Ch10/ros2_ws/install/setup.bash source 후)
ros2 launch my_quadruped_bot simulation.launch.py
# 터미널 B: 하나의 제어기만 실행 (기존 stand_up 등 종료)
ros2 run my_quadruped_bot trot_controllerFSM --ros-args -p gait_period:=0.8 -p step_height:=0.07 -p locomotion_crouch:=0.06 -p locomotion_x_bias:=0.15
# 터미널 C: 짧은 저속 명령으로 초기 점검
ros2 topic echo /trot_controller/state
# STAND 확인 후 별도 터미널에서 20Hz로 4초간 전진 명령, Ctrl-C 후 만료 정지 확인
ros2 topic pub -r 20 /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.15}}"
ros2 topic info -v /model/my_quadruped/joint/fl_thigh_joint/cmd_pos
```

**주의:** 터미널마다 Jazzy 및 해당 Ch10 설치 환경을 source해야 한다. 예제에서 설명하는 노드의 publisher가 실제 존재하는지 `ros2 node info`, `ros2 topic info -v`로 검증한다. `ros2 topic pub -1` 단발 명령은 메시지 도착 후 velocity 상태가 갱신되는지 확인할 때만 사용하며 정지 watchdog이 없으면 실제 하드웨어에는 사용하지 않는다.

## 4. 측정·판정 체크리스트

1. [ ] **1단계:** 기립 중 발 위치·관절 목표가 불연속적으로 점프하지 않는지 기록한다.
2. [ ] **2단계:** FL/RR와 FR/RL 쌍의 위상을 로그와 관절 목표로 교차 확인한다.
3. [ ] **3단계:** 짧은 이동·정지 후 네 발이 지면에 붙는지, 이동량은 실제 Gazebo 모델에서 계측한다.

관측 결과에 `PASS / FAIL / NOT RUN` 상태를 구분해 남긴다. FAIL이라면 재현 명령, 예상값·실제값·로그, 변경한 파라미터의 전후를 기술한다. 10.8 이전에 IK-URDF 좌표계 불일치가 해결되지 않은 경우 속도나 힘을 임의로 증대하지 않는다.

## 5. 장애 처리 및 응용 실습

1. **실제 URDF와 IK 제원의 불일치가 통합 보행에도 전파** — 시뮬레이터의 정확한 joint FK를 기준으로 오프셋과 leg-local 타깃을 재설계.
2. **정지 명령 이후의 안전 보장 없음** — 마지막 수신 시각·명령 만료·감속·네 다리 착지 확인을 정의.
3. **crawl에서 잘못된 stance 시간** — `T_stance=duty_factor/frequency`를 사용하고 전환 시 궤적 연속성 검증.
4. **원고 실행 패키지명과 실제 패키지명 불일치** — Ch10 빌드·source 후 실제 명령으로 교체.
5. **테스트의 독립적 물리 검증 없음** — 독립 단위테스트와 Gazebo 실제 접지·몸체 pose 증거 필요.

## 6. 제출 Evidence

- [ ] `git rev-parse HEAD`, `ros2 doctor --report`, `gz sim --version` 등 환경 정보
- [ ] `ros2 node list`·`ros2 topic list -t`·필요한 `ros2 topic info -v`
- [ ] 시나리오별 시작 시각/실행 시간/명령/입력 값/관측 그래프 또는 로그
- [ ] 외란·회전 등의 주장에는 ground truth body pose·자세·관절상태 동반
- [ ] 실패 사례와 미실행 항목은 삭제하지 말고 분리 표기
- [ ] 현행 코드만으로 안정적 보행이 입증되지 않았다는 한계 서술

연결 문서: [SECTION_10_5_REPORT_KO.md](SECTION_10_5_REPORT_KO.md)

## 회복 브랜치 적용 사항 (CI 검수 결과)
- 공통 FSM은 measured joint 12개 확인 → 6초 기립 ramp → STAND → LOCOMOTION → RECOVERY → STAND. 실제 물리 기립 G05 통과. 동적 G06은 별도 게이트.
- `ros2 topic echo /trot_controller/state`로 상태/active gait/amplitude/command freshness 확인. 0.5초 명령 만료가 있으므로 단발 pub은 이동량 시험이 아니다. STAND 확인 후 별도 터미널에서 `ros2 topic pub -r 20 /cmd_vel geometry_msgs/msg/Twist '{linear: {x: 0.05}}'`를 짧게 사용하고 Ctrl-C 후 만료/실측 정지를 확인한다. 안전 자세를 잃으면 Gazebo 정지.
- 모델·제어기 하나씩, 시뮬레이션 전용. 정지 수치와 실제 접지/pose는 아래 R05 증거를 참조한다.

> G07 CI 증거에 G08 Owner WSL2 GUI 및 L4 범위 한정 사용자 인수가 추가되었습니다. 최종 판정은 [개발 원장](recovery/CH10_STAGE_STATE.json)을 따르며, 기존 리뷰 보고서는 역사 기록으로 보존합니다.

## G06-R05 검증된 대표 trot 프로파일 (Headless CI)
`gait_period=0.8s`(1.25Hz), `step_height=0.07m`, `locomotion_crouch=0.06m`, `locomotion_x_bias=0.15m/s`. 이 네 설정을 함께 명시해야 실제 검수 프로파일과 일치한다. 기존 기본값은 미조정 상태이므로 bare entrypoint를 동적 보행 성공 근거로 사용하지 않는다. X bias는 해당 시뮬레이터에서 관측된 후퇴 편차를 보상하는 궤적 내부 보정이며 /cmd_vel 및 명령 적분 odom에는 더하지 않는다. 다른 보행 패턴·역방향·실물 성능은 미검수.

R05 실제 CI: 대각선 교대 5회, 후방 최소 거상 25.22mm, 4 sim s 전진 162.50mm, 회전 0.4421rad, 정지 최대 0.00724m/s, 만료 0.00963m/s, 최대 tilt 6.10deg, 정지/만료 tail 각 발 접촉 1973개. 제자리 이동 편차 43.3mm, 완전한 정지 자세 보장 아님. [R05 증거](recovery/CH10_G06_R05_CI_JOIN_KO.md). G08 Owner WSLg 및 10.8 외란 결과는 최종 검수 보고서를 참조합니다.

> CI 범위별 증거는 [절별 검수 행렬](recovery/CH10_G07_LAB_EVIDENCE_MATRIX.json)을 참고하십시오. Owner WSL2 GUI 및 Ch10 L4 범위 한정 인수 완료. 최초 독자 OS 설치·전체 수동 GUI·도서 W10은 별도 미완료. 기존 HOLD는 역사 이력입니다.

## WSL2에서 관절 피드백과 시뮬레이션 시간 읽기
`/clock`과 `/joint_states`는 독립 DDS 경로로 전달된다. 두 메시지의 도착 순서가 곧 생성 순서는 아니다. 공유 제어기의 `~/state`에서 `feedback_detail`, `feedback_order_fallbacks`, `feedback_order_deferrals`, `block`, `preview_cancel_reason`를 함께 관찰한다. `causal_fallback`은 최대 20ms 앞선 최신 stamp 대신 100ms 이내의 과거 유효 관절 프레임을 사용한 경우이며, `future_deferred_no_publish`는 해당 과거 프레임도 없어 최대 50ms 동안 새 명령 발행을 보류한 경우이다. 미래 프레임을 직접 사용하지 않는다. 큰 시각 불연속, 유효하지 않은 프레임 또는 실제 500ms 피드백 만료는 기존 fail-closed 절차를 유지한다. 예고 없이 preview가 취소되면 새 명령을 추가하기 전에 상태·controller log·clock/joint stamp와 실제 Gazebo 자세를 기록한다. CI의 합성 피드백 회귀 및 실제 headless 보행 통과는 [개선 검수](recovery/G08_FEEDBACK_ORDER_CI_JOIN_KO.md)와 [물리 회귀](recovery/G08_REPAIR_PHYSICAL_CI_JOIN_KO.md)에 기록되었다. 실제 WSL2 재검수 상태는 [개발 원장](recovery/CH10_STAGE_STATE.json)을 따른다.

## 종료 및 복구

해당 절에서 안내한 종료 절차를 우선합니다. 실습에서 직접 실행한 프로세스만 종료하고, 다른 장 또는 실물 로봇과 연결하지 않습니다. 별도 가상환경을 활성화했다면 종료 후 해제합니다.

## 다음 학습

[이전 실습](LAB_10_4_GUIDE_KO.md) · [다음 실습](LAB_10_6_GUIDE_KO.md) · [장 목차](../README.md)
