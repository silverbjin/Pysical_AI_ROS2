# G08 Owner Foundation 실제 검수

- PIN: `2a40d1565a40c86abd770d871922201f0c6dba76`
- Job: `job_64c848913cbc`, rc=0, 103.79s.
- 실제 WSL2 GUI, 원래 launch, 설치 50Hz entrypoint, TF/odom 단일 권한, 정지 SetGait 4종 및 파라미터: 12 checks, clock 9247 / joint 9238 / 12 joint command each 343.
- Matplotlib 실제 신규 창 3개 확인 (IK, interactive, trajectory). GUI 조작 전수 검수로 확대 해석하지 않음.
- Single excursion 0.395020rad, tracking 0.019048rad, FK 5.49849e-7m, raw 5926 lines.
- Stand 10.03 sim s, min height 0.406571m, max tilt 1.459983deg, XY drift 0.040537m, raw 14686 lines; 네 발 contact 각각 4485/4486/4480/4480.
- 전체 SHA256SUMS 실제 호스트에서 검증 완료, manifest digest `151c2e1cce768e9c40ff7c9ef16dd7adfe42acea900fd6723b99a2d1de7db460`. 원본 위치 및 receipt/raw digest 원장 보존.
- 원래 GUI launch 종료 RED 보존: server stop ACK true 이후 SIGINT 시 Gazebo vendor Ruby cmdsim8.rb killProcess Errno::ESRCH, child exit -2. 상위 launch rc0, 나머지 child clean, active_after/graph_after 모두 0 bytes, single/stand 별도 종료 RED 없음. 기능 실패와 종료 진단을 분리하며 RED 삭제 또는 무결함 주장 금지.
- Foundation 범위 PASS_WITH_SHUTDOWN_DIAGNOSTIC_RED. 동적 및 외란 실제 GUI 후속 검수 필요; L4 미승인.
