# LAB 10.8 — Gazebo 보행·안정성 통합 검증

[장 목차](../README.md) · [전체 목차](../../README.md)

> 저장소 위치와 실습별 환경을 먼저 확인합니다. 아래의 실행 명령과 정상 결과 및 제한 사항을 함께 읽습니다.

> **W10 독자 범위 정정 (2026-12-11):** bridge 12 Float64 계약과 G08 프로파일 사용. 무명령 STAND와 제자리 보행 구분. .5m/s 고속·10/50N 외란 성공 보장하지 않으며 기존 FAIL/HOLD/NOT_RUN 유지. 원고 인쇄쪽 359–361. 기존 결과와 실패 기록 유지. 신규 runtime PASS 아님.

> 구분: Ch12 문서와 같은 절별 단계식 운영. 이 가이드는 **재현 절차와 합격 기준**이지, 이미 Gazebo 실습을 통과했다는 증명서는 아니다.

## 1. 학습 성과

원고 10.8의 네 가지 단계(기립, 제자리 스텝, 속도/회전, 10N·50N 외란)를 '실패를 분석하는 실험'으로 운영한다. 안정적 보행 성공을 가정하지 말고 실제 pose·각도·토픽·명령자 수로 판정해야 한다.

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

사전 요구: Ubuntu 24.04/ROS 2 Jazzy/Gazebo Harmonic, `ros_gz_sim`·`ros_gz_bridge`·`robot_state_publisher`·`xacro`, Python NumPy 및 실습에 필요한 메시지 패키지. `colcon build`와 패키지 해석이 실패하면 **이후 제어 명령을 실행하지 않는다**. Xacro 치수, IK 모델 및 joint limit의 충돌은 [리뷰 보고서](SECTION_10_8_REPORT_KO.md)에서 먼저 확인한다.

## 3. 실제 명령 (한 줄씩 실행)

```bash
# 터미널 A, Ch10 설치를 source한 뒤
ros2 launch my_quadruped_bot simulation.launch.py
# 터미널 B: 기립만 확인할 때; 다른 제어기는 끈다
ros2 run my_quadruped_bot stand_up
# 터미널 C: 독립 토픽/브리지 확인
ros2 topic list -t
ros2 topic info -v /model/my_quadruped/joint/fr_thigh_joint/cmd_pos
ros2 topic echo /clock --once
gz topic -l | grep my_quadruped
# STAND 종료 후 별도 시나리오에만 다음을 실행:
# ros2 run my_quadruped_bot trot_gait_preview --ros-args -p gait_period:=0.8 -p step_height:=0.07 -p locomotion_crouch:=0.06 -p locomotion_x_bias:=0.15
# ros2 run my_quadruped_bot trot_controllerFSM --ros-args -p gait_period:=0.8 -p step_height:=0.07 -p locomotion_crouch:=0.06 -p locomotion_x_bias:=0.15
```

**주의:** 터미널마다 Jazzy 및 해당 Ch10 설치 환경을 source해야 한다. 예제에서 설명하는 노드의 publisher가 실제 존재하는지 `ros2 node info`, `ros2 topic info -v`로 검증한다. `ros2 topic pub -1` 단발 명령은 메시지 도착 후 velocity 상태가 갱신되는지 확인할 때만 사용하며 정지 watchdog이 없으면 실제 하드웨어에는 사용하지 않는다.

## 4. 측정·판정 체크리스트

1. [ ] **1단계:** 기립 10초 동안 roll·pitch·높이·관절명령 및 낙상 여부를 기록한다.
2. [ ] **2단계:** 제자리 스텝은 실제 발 높이·접지 이벤트·대각선 동기화로 평가한다.
3. [ ] **3단계:** 저속 전진/회전은 commanded vs ground-truth displacement/yaw 및 미끄럼을 비교한다.
4. [ ] **4단계:** 외란은 적용 힘(N), 방향, 지속시간, 모델 위치, 복귀 시간, 낙상 여부를 증거로 남긴다.

관측 결과에 `PASS / FAIL / NOT RUN` 상태를 구분해 남긴다. FAIL이라면 재현 명령, 예상값·실제값·로그, 변경한 파라미터의 전후를 기술한다. 10.8 이전에 IK-URDF 좌표계 불일치가 해결되지 않은 경우 속도나 힘을 임의로 증대하지 않는다.

## 5. 장애 처리 및 응용 실습

1. **원고 예시 bridge 메시지 계약과 저장소가 다름** — 문서 실행은 저장소 YAML의 실제 12개 위치 제어 경로를 기준으로 한다.
2. **기립·보행 성능 합격 증거 없음** — 4개 시나리오의 사전/사후 상태·샘플 수·수치·로그·스크린샷·환경 버전을 확보.
3. **동일 로봇 명령 토픽의 다중 발행과 TF 충돌 위험** — 단일 컨트롤러·단일 TF 권한으로 시나리오를 수행.
4. **모델 제원·PID·접지 조건 검증 전 외란 실험 위험** — 최소 속도·기립부터 시작하고 10/50N은 GUI 환경에서 실제 재현 가능한 힘 단위/적용 지속 시간 확인 후 순차 적용.
5. **시뮬레이션 시간 구성 차이** — `/clock`, use_sim_time 및 header timestamps 일관성 확인.

## 6. 제출 Evidence

- [ ] `git rev-parse HEAD`, `ros2 doctor --report`, `gz sim --version` 등 환경 정보
- [ ] `ros2 node list`·`ros2 topic list -t`·필요한 `ros2 topic info -v`
- [ ] 시나리오별 시작 시각/실행 시간/명령/입력 값/관측 그래프 또는 로그
- [ ] 외란·회전 등의 주장에는 ground truth body pose·자세·관절상태 동반
- [ ] 실패 사례와 미실행 항목은 삭제하지 말고 분리 표기
- [ ] 현행 코드만으로 안정적 보행이 입증되지 않았다는 한계 서술

연결 문서: [SECTION_10_8_REPORT_KO.md](SECTION_10_8_REPORT_KO.md)

## 회복 브랜치 적용 사항 (CI 검수 결과)
- 기립 G05: 실제 자유 동적 모델에서 10.03 simulated s, 0.430deg 최대 tilt, 0.376mm drift, 4발 접촉. 단일 다리 격리 결과도 G05 보고서 참조.
- 제자리 스텝: 새 Gazebo 세션에서 `trot_gait_preview`만 실행한다. 기립 이후 제한된 3초 preview 및 복귀. 기존 stand_up과 동시에 실행하지 않는다. G06-R05 actual diagonal/lift 및 전진/회전/zero/expiry 결과는 아래 증거를 참조한다.
- 10N/50N 외란은 별도 리셋된 세션에서 0.2 simulated s 측방향 힘 실험. 생존/복구를 가정하지 않고 적용 힘·자세·낙상·안전 중단을 기록한다. CI 외란은 두 독립 세션에서 완료했다. 10N에서는 최대 tilt 0.686°/측방 16.24mm, 50N에서는 29.523°/301.85mm로 자세 기준 초과 후 안전 중단·리셋. 50N 복구 성공은 주장하지 않는다.
- G08 사용자 PC에서 필수 기술 범위를 검수하고 L4 범위 한정 인수 완료. 과거 FAIL·HOLD·RED 및 다른 보행 패턴 NOT_RUN을 보존한다.

> G07 CI 증거에 G08 Owner WSL2 GUI 및 L4 범위 한정 사용자 인수가 추가되었습니다. 최종 판정은 [개발 원장](recovery/CH10_STAGE_STATE.json)을 따르며, 기존 리뷰 보고서는 역사 기록으로 보존합니다.

## G06-R05 검증된 대표 trot 프로파일 (Headless CI)
`gait_period=0.8s`(1.25Hz), `step_height=0.07m`, `locomotion_crouch=0.06m`, `locomotion_x_bias=0.15m/s`. 이 네 설정을 함께 명시해야 실제 검수 프로파일과 일치한다. 기존 기본값은 미조정 상태이므로 bare entrypoint를 동적 보행 성공 근거로 사용하지 않는다. X bias는 해당 시뮬레이터에서 관측된 후퇴 편차를 보상하는 궤적 내부 보정이며 /cmd_vel 및 명령 적분 odom에는 더하지 않는다. 다른 보행 패턴·역방향·실물 성능은 미검수.

R05 실제 CI: 대각선 교대 5회, 후방 최소 거상 25.22mm, 4 sim s 전진 162.50mm, 회전 0.4421rad, 정지 최대 0.00724m/s, 만료 0.00963m/s, 최대 tilt 6.10deg, 정지/만료 tail 각 발 접촉 1973개. 제자리 이동 편차 43.3mm, 완전한 정지 자세 보장 아님. [R05 증거](recovery/CH10_G06_R05_CI_JOIN_KO.md). G08 Owner WSLg 검수 완료(범위 한정). 외란 CI 증거는 [G06 외란 보고서](recovery/CH10_G06_FORCE_CI_JOIN_KO.md) 참조.

대표 동적 검수의 입력은 0.15m/s 전진 4 sim s → zero Twist 4 sim s → +0.2rad/s yaw 4 sim s → 명령 발행 중단 4 sim s. CLI 수동 실습은 wall time과 sim time을 혼동하지 말고 /clock을 관찰한다. 최종 원본 재현은 검수 실행기에서 시뮬레이션 시간을 기준으로 자동 기록한다.

실제 10N/50N 검수는 기존 `ApplyLinkWrench`의 persistent/clear, world control의 pause 및 200×1ms step을 사용하는 `Ch10/qa/recovery/run_g06_disturbance.sh`와 관측기로 수행한다. G08 고정 SHA native 실행기의 `force` 모드에서 각각 별도 Gazebo 세션으로 실행한다. 힘 센서 실측이 아닌 native 입력·스텝·실제 자세 반응 증거이다. 50N은 안전 중단 시 정상적으로 종료하고 리셋하며, 실제 하드웨어에 적용하지 않는다.

> CI 범위별 증거는 [절별 검수 행렬](recovery/CH10_G07_LAB_EVIDENCE_MATRIX.json)을 참고하십시오. Owner WSL2 GUI 및 Ch10 L4 범위 한정 인수 완료. 최초 독자 OS 설치·전체 수동 GUI·도서 W10은 별도 미완료. 기존 HOLD는 역사 이력입니다.

## WSL2에서 관절 피드백과 시뮬레이션 시간 읽기
`/clock`과 `/joint_states`는 독립 DDS 경로로 전달된다. 두 메시지의 도착 순서가 곧 생성 순서는 아니다. 공유 제어기의 `~/state`에서 `feedback_detail`, `feedback_order_fallbacks`, `feedback_order_deferrals`, `block`, `preview_cancel_reason`를 함께 관찰한다. `causal_fallback`은 최대 20ms 앞선 최신 stamp 대신 100ms 이내의 과거 유효 관절 프레임을 사용한 경우이며, `future_deferred_no_publish`는 해당 과거 프레임도 없어 최대 50ms 동안 새 명령 발행을 보류한 경우이다. 미래 프레임을 직접 사용하지 않는다. 큰 시각 불연속, 유효하지 않은 프레임 또는 실제 500ms 피드백 만료는 기존 fail-closed 절차를 유지한다. 예고 없이 preview가 취소되면 새 명령을 추가하기 전에 상태·controller log·clock/joint stamp와 실제 Gazebo 자세를 기록한다. CI의 합성 피드백 회귀 및 실제 headless 보행 통과는 [개선 검수](recovery/G08_FEEDBACK_ORDER_CI_JOIN_KO.md)와 [물리 회귀](recovery/G08_REPAIR_PHYSICAL_CI_JOIN_KO.md)에 기록되었다. 실제 WSL2 재검수 상태는 [개발 원장](recovery/CH10_STAGE_STATE.json)을 따른다.

## 종료 및 복구

해당 절에서 안내한 종료 절차를 우선합니다. 실습에서 직접 실행한 프로세스만 종료하고, 다른 장 또는 실물 로봇과 연결하지 않습니다. 별도 가상환경을 활성화했다면 종료 후 해제합니다.

## 다음 학습

[이전 실습](LAB_10_7_GUIDE_KO.md) · [다음 장](../../Ch11/README.md) · [장 목차](../README.md)
