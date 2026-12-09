# Ch10 G00 기존 증거 감사 — 2026-12-09 KST
## 판정
G00 부분 완료. 원격 소스와 기존 메타데이터 및 수치 재구성 확인. 실제 Xacro 확장, 원본 IK 직접 실행은 NOT_RUN. 모든 8행 HOLD 유지.
## 기준 및 기존 증거
- main 023eb2a9542f72b99c58f4243d29d1cabf23b488; WSL2 71010265a3b809b1105f4717fff0a1bace5be8c2, tree 9206c4c924cb4bf8f0df9c35f99b64328705d139. 인계 SHA 정확히 일치. main 대비 diverged (WSL2 ahead 86 / behind 147, merge base 1931cac92585fc155357880b584c72c76d67257c). 기존 원장이 있는 WSL2 브랜치에서만 파생.
- Ch10 전체 tree 63c527137f5cf6d2106a251e083106afd96cecd5: 현재 main, 인계 SHA, Run 43186122136 head 2b72ea78c2fc5ca222ee60614742cfe778bebebb 모두 동일. Ch09/Ch12 tree도 main과 인계 기준 동일. 비교 API 결과만으로 다른 장의 인수를 새로 주장하지 않는다.
- Issue #123 OPEN. PR #122 MERGED (346f877574db4760f13d66b07d01a135b75969b2). CI completed/failure, 결함 탐지이며 정상 보행 인수 아님. Artifact 13928841318: 목록 빈 배열, 직접 다운로드 404. 만료 여부 단정하지 않음. 기존 기본 모델/clock/12관절 PASS는 Issue 보고 범위의 역사 기록으로 유지, 원본 독립 재검 불가.
- WSL2 원장 BOOK_WSL2_STAGE_STATE.json: W06_SCOPED_PASS_WITH_RED_W07_READY, 다음 W07_NATIVE_PACKAGE_AND_VIEWER_GAP. LAB_MATRIX Ch10 8개 HOLD_NO_RUNTIME. 기존 원장/증거 및 타 장 변경하지 않음.
- SentinelX DESKTOP-4B51LPI offline (last disconnect 2026-12-08T22:32:12.665049Z). 다른 host disabled by user. 현재 계산 환경에는 xacro/ROS2 없음, GitHub 직접 clone DNS 실패. Agent 설정, 보안, 전역 환경 변경 없음.
## 실제 소스 관찰
- robot_properties.xacro thigh/calf 0.25/0.25, hip x/y 0.25/0.10, hip visual length 0.08. leg.xacro lateral joint origin ±0.05 (visual 길이와 구분), axes +X/+Y/+Y, pitch offsets +1.2/-2.4, limits [-0.8,0.8],[-1,4],[-2.8,2.8]. 4개 다리 prefix/x_reflect/y_reflect 확인.
- IK l2/l3 0.20/0.20, q2/q3 수학적 +X 투영과 실제 +Y axis의 -X 회전, pitch origin 무시. 최대거리 clamp 후 성공 배열 반환. leg_config 미사용.
- test_ik.py: 동일 치수/부호의 FK, 좌측 100점 unseeded, 빈 errors 0, failed_points가 있어도 assert는 max_error뿐. 실제 독립 FK 아님.
- FSM nominal y=±0.19에서 Hip y=±0.15를 빼 ±0.04로 계산. 실제 hip joint 원점은 ±0.10, 올바른 local y=±0.09. ±0.05는 회전하는 thigh origin이지 body->hip 고정 원점이 아님. fallback [0,-0.6,1.2]는 다른 발 목표를 갑자기 덮어쓸 위험. stance_time=1/(2f)로 crawl duty 0.75 무시.
- quadruped_controller.py 100Hz Float64 경로: update() 반환값 사용(실제 gait_planner.update는 None), trajectory nominal 좌표·yaw 계약 재검 필요. quadruped_controller_ros2.py 50Hz: default_stance dummy, /joint_states 목표 발행, gait/step_freq 반영 주석. trot_controllerFSM을 공유 계산 코어 후보로 하되 기존 50Hz 교육 목표와 진입점 유지. trot_gait_preview는 4 thigh 사인파 관찰 전용, 전체 스윙 증거 아님. stand_up은 고정 목표 즉시 명령, single_leg_mover FR thigh 사인파. 두 노드 동시 발행 금지.
- bridge 12 Float64 ROS_TO_GZ + /clock 및 /joint_states GZ_TO_ROS. simulation.launch.py RSP use_sim_time 미명시, 9-5 launch는 true 기본. SetGait.srv 문자열 요청/성공 bool/메시지 존재; FSM 및 50Hz 구현에서 서비스 서버 확인되지 않음.
- gait_planner.py main 없음에도 setup 등록, 단일 주기 감산. generalized_gait_planner 공유 GaitConfig 객체, 전이 시 phase 점프 가능. trajectory_generator.generate 주기/duty 고정; nominal 좌표와 frame 계약 필요. package.xml 의존성 제한적.
- Ch09 leg/제원 동일 기하 계열 (별도 blob). 검수된 단일 다리/기립 계측 방식 재사용 후보, 기존 코드 및 인수 그대로. Ch12는 quadruped_rl_ros 별도 패키지, Ch10 IK 교체 대상으로 삼지 않음; 상세 기존 독립 검증 자산 재사용 검토 아직 필요.
## 수치 재구성 (새 계산, 실제 Gazebo 아님)
Python NumPy/SciPy의 4x4 transform으로 Xacro 활성 joint origin/axis를 수작업 대입하고 기존 IK 활성 문장을 전사 실행. 원본 파일 직접 실행 또는 실제 Xacro 확장으로 승격하지 않음.
```text
target hip = (0, ±0.05, -0.45)
old IK q = (0, 0, 0)
T = Rx(qhip) @ Trans(0, ±0.05, 0) @ Ry(1.2) @ Ry(qthigh)
    @ Trans(0,0,-0.25) @ Ry(-2.4) @ Ry(qcalf) @ Trans(0,0,-0.25)
actual-source zero foot = (0, ±0.05, -0.1811788772383368)
old target error = 0.2688211227616632 m (both sides)
a = acos(0.45/0.50)
witness q = (0, a-1.2, 2.4-2*a)
          = (0, -0.7489731882037376, 1.4979463764074752)
witness foot = (0, ±0.05, -0.44999999999999996)
witness error = 5.551115123125783e-17 m
stand q (0,-0.6,1.2) -> foot (0, ±0.05,-0.4126678074548391)
```
witness는 모든 source joint limit 내부. 기존 IK의 반환값은 실제 목표와 268.821mm 불일치. 0rad는 수직 신전 자세가 아님. 실제 확장 URDF로 재확인 전 G01 실행 admission 금지.
## 절별 가이드 및 보고서 8+8 조회
|절|실제 명령/자산|필수 판정 경계|
|---|---|---|
|10.1|pkg executables / topic list / node list|설치, 12 Float64, 제어 경로|
|10.2|GaitPlanner Python import|대각선/위상/duty 및 경계|
|10.3|test_trajectory.py / generate_swing|끝점/최고점/재현, 물리 주장 분리|
|10.4|test_ik.py / test_ik_interactive.py / xacro / check_urdf|독립 FK, 좌우/limits/실패|
|10.5|simulation.launch.py / trot_controllerFSM / cmd_vel|실제 기립/대각선/이동/정지|
|10.6|GAIT_LIBRARY / GeneralizedGaitPlanner / SetGait interface|4종 위상/전이, 서비스 상태 명시; 모든 동적 gait 성공은 요구 확인 전 주장 금지|
|10.7|quadruped_controller_ros2 / params / odom|50Hz, 실제 피드백, 파라미터 적용, odom 추측항법 구분|
|10.8|stand_up / trot_gait_preview / trot_controllerFSM|기립 10초, 제자리, 전진/회전, 10N·50N 외란 분석 실험|
10.8 가이드와 보고서에 외란이 4번째 체크 항목으로 명시되어 있어 **필수 실험으로 보존**한다. 50N을 견디는 성능 합격과 외란 실험을 정상 수행/낙상 포함 결과 분석하는 학습 목표는 구분한다. 힘 지속시간, 적용점, 정지 기준 및 안전 조건은 실제 모델 확인 후 실행 전 확정. 10.6은 가이드상 수치 위상/전이와 서비스 확인이 필수이며 모든 gait 실제 동적 성공은 명시되지 않음; 원고 확인 전 최종 범위 축소 없음.
## 다음
G00 실제 xacro 확장 및 원본 IK 직접 재현 → 독립 FK/정량 Gate 확정 → G01. 이전 FAIL/HOLD/RED/NOT_RUN 보존. CI 추가 dispatch 없음.
