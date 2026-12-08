# W00 scope freeze and admission decision

기준 1931cac92585fc155357880b584c72c76d67257c. 84개 W03~W09 번호 실습과 지원 가이드3개에 실행 범위/검수 기준/그룹을 연결했다. W02 15개 기존 초안 유지, Ch10 8개 HOLD. 전체 110개 목록/본문/명령 후보 감사 계승. 기준 변경 없음. 기존 PASS/HOLD/FAIL 별도 유지. 아래 숫자는 원래 가이드/기존 검수 계약과 최소 관측 기준이며 실제 신규 PASS 아님. 문서 내부의 구체 기준 우선, 기존 실측값을 신규 성능 하한으로 바꾸지 않는다. 사용자 요청에 따라 신규 학습, 전체 파지, 동적 슬립, 새 자동화 금지.

## 최소 실행 그룹
| 단계 | 장 | 실습 범위 | 계획 (실측 전 추정) |
|---|---|---|---|
|W03|Ch03-05|model/TF, shared Gazebo 2DOF, 4joint trajectory; reuse exact PTY/wave|3-4 candidate sessions; no simultaneous GUI|
|W04|Ch06-07|isolated MoveIt config/actual physical and RGB-D + gripper; scoped evidence reuse|2-4 candidate sessions; separate mock and real|
|W05|Ch08-09|MuJoCo existing model/Viewer then 4leg Gazebo|2 candidate sessions; no training or slip|
|W06|Ch11|sensor EKF SLAM RViz and official map saver same session if safe|1-2 candidate sessions|
|W07|Ch12|one viewer plus separate MuJoCo/Gazebo policy bridge only uncovered|2-3 candidate sessions|
|W08|Ch13|94 asset/install/freeze, one basic Level2 mission|install separate bounded chunks, then one basic session|
|W09|Ch14|reuse CPU Headless Owner, no GPU/GUI mandatory; changed only regression|0 unless affected|
각 실행 1200초 이하, 설치/빌드가 긴 경우 분리, 동일 호스트 직렬. 자원/다운로드 추정은 W01 df/lock 확인 후. 기존 성공 실험은 raw/source/environment/required scope가 일치할 때 생략. R0의 실제 모든 경로/의존성/명령 해석 0 오류와 R1~R4는 아직 통과 아님. 동적 생성 명령 및 외부 dependency는 각 실행 전 확인, 불일치 발견 시 최소 문서 수정만.

## 파일별 영향
- Ch01: Only simple_controller shutdown; W02 heartbeat/owned termination, no full demo rerun. robot_ws/src/my_robot_controller/my_robot_controller/simple_controller.py
- Ch05: Only wave_hello; earlier simple_controller unaffected; final wave evidence already exact chapter tree. ros2_ws/src/manipulation_basics/manipulation_basics/wave_hello_node.py
- Ch08: rl_env/evaluate/train/safety guard; frozen model reuse, no retrain; retain 0/10. ros2_ws/evaluate_robot.py, ros2_ws/rl_env.py, ros2_ws/train_reach.py, ros2_ws/policy_safety_filter.py
- Ch06: cartesian_path/Pilz config/Gazebo launch; use later Pilz and Gazebo scoped source, separate mock/real. ros2_ws/src/my_robot_control/my_robot_control/cartesian_path.py, ros2_ws/src/my_robot_moveit_config/launch/Gazebo_moveit.launch.py, ros2_ws/src/my_robot_moveit_config/config/pilz_industrial_motion_planner_planning.yaml
- Ch07: Camera Xacro/package/setup, detector/coord/gripper and G01 admission; only component changed checks, no full mission. ros2_ws/src/my_robot_moveit_config/config/moveit_controllers.yaml, ros2_ws/src/vision_basics/setup.py, ros2_ws/src/vision_basics/vision_basics/mission_controller.py, ros2_ws/src/vision_basics/urdf/my_robot.pick_gazebo.urdf.xacro, ros2_ws/src/vision_basics/vision_basics/mission_target_gate.py, ros2_ws/src/vision_basics/package.xml, ros2_ws/src/vision_basics/urdf/my_robot.ros2_camera_gazebo.xacro, ros2_ws/src/vision_basics/vision_basics/gripper_controller.py, ros2_ws/src/vision_basics/vision_basics/object_detector.py, ros2_ws/src/vision_basics/urdf/my_robot.gripper_gazebo.urdf.xacro, ros2_ws/src/vision_basics/vision_basics/coord_transformer.py
- Ch09: simulation.launch/stand_up/package manifest; reuse final contact/TF evidence, shared launch/install only. ros2_ws/src/my_quadruped_bot/launch/simulation.launch.py, ros2_ws/src/my_quadruped_bot/my_quadruped_bot/stand_up.py, ros2_ws/src/my_quadruped_bot/package.xml
- Ch13: v53 manifest added (old blob null), no older runtime tree change; verify 94 assets/current freeze/install, basic only. dependencies/section_13_8_system_v53.json
14 unique changed subtree pairs, exact recursive blob comparison no truncation. Shared root 26 runs; CI recursive diff for 25; the Ch13 run 43131816598 had no ci subtree at its historical source, recorded as absent. Dockerfile changed in early 43172324152/43151284864 only (not same container digest assertion). ci/docker fixture/witness and manifest changes isolated from book native sources; historical CI runner/source preserved; don't transplant CI wrappers to Owner. Ch13 v53 manifest was added (old=null), not overwritten, SHA b07720d704bd17c9277be5919c64d615565a620a. Historical v53 not rewrite, use new freeze. External assets rights unchanged.

## runner source review
|path|blob|decision|review|
|---|---|---|---|
|ci/ch03_39_real_pty_once.sh|cdadd6d876fee4e30584bd0a85876f5b068ef952|REUSE_EVIDENCE_ONLY|/work, fixed DDS39, PTY ROS only, no Gazebo; do not rerun|
|ci/ch03_39_gazebo_physical_once.sh|3df6bfad72e3bd9c8727f5b50d35a93c50bddd32|REUSE_WITNESS_NOT_CI_WRAPPER|/work and fixed DDS39, GZ partition, setsid groups/TERM/KILL rc75; historical headless, GUI gap use original launch|
|ci/ch06_66_moveit_gazebo_once.sh|2759c7abea968d94a5dc5b451ca3edbc9e5611f7|DO_NOT_RUN_NATIVE_AS_IS|apt-get update/install, /work, DDS67, headless, launch PID only cleanup; reuse scope/witness and original launch, no native global install automatically|
|Ch11/scripts/verify_wsl2_gazebo.sh|dd7010317d28154b784ffc8db8d731897ee85781|CONDITIONAL_PARTIAL_REUSE|build and test all, ros2 daemon stop before graph check; setsid launch, GZ partition, 140s probe, TERM/wait; use unique unused domain, clean checkout/out; verify GUI and bounded group exit, official saver separate; avoid duplicate full tests|
|Ch12/scripts/verify_viewer_shutdown.py|583bb39f21c6f4ea492e413319981efa78597682|REUSE_EXISTING_RESULT_OR_ONE_REPRESENTATIVE|15 viewer trials (5 normal/10 SIGINT), per-child select30/communicate20 and kill fallback, output file unlink; only new output path, not repeat 15 if covered|
|Ch13/scripts/verify_all.py|4044b7713a45211377aa828347ea16896d71feec|EXCLUDE_FULL_RUN|overwrites evidence under source; full build/tests, MuJoCo and Gazebo physical grasp, fixed domains, no overall timeout; out of scope|
|Ch13/scripts/reuse_13_8/run_mission.py|b413cdcc425673980806db022004873c6d63c7a1|CONDITIONAL_BASIC_ONLY|default full is unsafe for scope; explicit --exercise basic --scenario level2_obstacles, new freeze/stage/output, before/after inspect, shared lock, no concurrent engine; bound actual session without relaxing safety deadlines|
|Ch14/scripts/doctor.sh|6abfba994d1bee4b54fc4b30be22559dc7f1f20a|READ_ONLY_IF_NEEDED|24.04 x86_64 Python3.12, Linux fs, Docker server; no L3 proof|
|Ch14/scripts/bootstrap.sh|280c8fa2f4cc72df59f6b87fc92387f3d4b8558d|DO_NOT_REPEAT_OWNER|new sparse checkout exact SHA, fetch timeout180 and cmp script then verify_ch14; download/build side effects|
|Ch14/scripts/verify_ch14.sh|dd4170dc468b52342d23decd3ddca9e3f1291a40|REUSE_OWNER_ONLY|explicit --headless, --source-sha, owned container cleanup, per-path timeout1200+cleanup grace; no new combined run|
No runner admitted merely on successful source review; exact host capabilities and dependency/source/owned process gate first. No new infrastructure. 

## W01 actual policy recheck
Host operational Free one slot. Agent exec allowlist unchanged and script_run disabled. Exact sha256sum denied command_not_allowed; config outside rw path. No agent policy mutation or bypass. Allowed read-only calls: WSL version3.0.1.0, WSLg1.0.79, Windows build19045.6456, Ubuntu24.04.5, kernel6.18.40.1-microsoft-standard-WSL2; time sync yes/NTP active at observation. WSL initially Stopped, authorized distro read probes start distro; no global setting change. Renderer/GPU/ABI/DDS/resources and actual WSLg window remain NOT_RUN. Uploaded preflight SHA256 a0d4429eb5d868ac3ec662c5848055e68f50b9e95e53292706640c28bb63ddec. Operator must apply narrow allowlist entries from previous report, then verify hash and run. No user requested reapproval, only technical application. Artifact owner archival blocked by fetch policy retained. FRESH_OS_NOT_RUN.

## Decision
Scope and source impact/runner decisions completed in W00. W00 full R0 and execution admission remain open: all dynamic/other path references and installed external dependencies not yet checked; known guide inconsistencies pending correction. W01 partial BLOCKED_AGENT_POLICY; no new runtime or CI, no paid resource. Next: finish narrow admission and W01 when actual policy applied; no additional research or repeated static inventory.

## 원장 정합 확인
26개 CI root 비교 중 25개는 ci 하위 Tree 재귀 비교, Ch13 Run 43131816598의 과거 ci Tree는 존재하지 않아 신규 추가로 분류(26번째 재귀 실행으로 계산하지 않음). W02 15개와 W03~09 84개, Ch10 HOLD 8개, 지원 가이드3개 = 110개 plan 행 검증 완료. 기존 scope 필드는 이전 값 별도 보존 후 새 plan.scope와 일치시킴. §4.3 yaw 오차 0.015rad 이내 및 nonzero stamp 35개 이상 기존 가이드 기준 추가 명시. 동적 경로 및 외부 의존성/설치/실행 검수 미완료. 새 runtime PASS 없음.
