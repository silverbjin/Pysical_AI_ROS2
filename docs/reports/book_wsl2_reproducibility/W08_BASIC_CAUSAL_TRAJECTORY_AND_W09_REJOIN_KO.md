# W08 Basic 인과 궤적 및 W09 증거 재결합 (2026-12-09)

## 검수 결과
- 기준 HEAD 451f11aa51bceb3680d2a78b927e0625ca06a764; R02 48242271555, artifact 16255830741, SHA256 5fdeece272df0030168fe83b7303bbf478cfabb7014dd6dfc2febf0dfbbb5113; ZIP CRC 및 내부 84/84 재검증. 설치 R07 PASS 재사용. 신규 미션/CI 실행 없음.
- 3272개 release 이후 engine sample 및 MCAP 47032개 메시지 조사. 54.36s XY 3.978mm, yaw 0.233635rad, vx=0. 55.92s XY 15.222mm로 15mm 경계 이탈, yaw 0.068428rad. 55.96s 전진 재발생; 56s yaw 0.059515rad 충족 시 XY 16.476mm. 59~87.28s 1415 연속 표본 vx=0/wz≠0, 실제 이동 245.698mm. 95.54s XY 368.646mm. 원인 메커니즘은 회전 중 실제 병진 → 위치 경계 이탈 → 전진 재발생 및 수렴 상실. 표본 사이 연속 명령 보장은 아니다.
- Pinned launch는 stateful=false (goal checker 및 RPP), XY 0.015m, yaw 0.06rad, 전진 전용, smoother min vx 0/max wz 0.1, collision enabled. MCAP navigation status와 engine 표본이 일관되나 원본 nav_cmd/smoothed_cmd 중간 토픽 부재, safe_cmd payload 미해석. controller/policy/dynamics/transport 중 유일 원인 확정 불가.
- 측정 footprint와 시나리오 장애물의 2D SAT: table_leg_0 429 samples, table_leg_1 1374 samples. Padding 미포함 단순 기하 broad phase이며 물리 충돌 또는 실제 costmap 재현 아님. 기존 RR_calf/reuse_table_leg_1 양의 거리 후보(0.948mm)도 원본 접촉 확정 아님.
- 기존 Level2 v53 성공(55.43s, XY 10.701mm, yaw .032896rad) 유지. 406/407 source 일치, Nav2 관련 RPP checker source 동일; 환경 차이 인과 미확정. 원본 archive 재회수 안 됨.

## W09 병행
- R01 Ch10 SentinelX 기존 foundation/repair foundation/dynamic/force 4/4 terminal notification 결과 재회수(exit 0, non-truncated). 기존 L4 승인 범위와 50N posture abort 유지. 이전 manifest digest 기록만 유지, 원본 아카이브 재검증으로 승격하지 않는다.
- R02 Ch06/07 dependency CI PASS 재사용; 실제 native 및 fresh OS HOLD. R03 교정 PDF 원본 바이트 미확보. R04 native GUI 종료/다음 실습/잔여 프로세스 검수 미실행. R05 110/110 경로 인덱스, 522 fences/1327 candidates 기존 결과 유지, 전체 의미/실행 JOIN 아님. Ch14 기존 4개 CI 원본 JOIN 유지, Owner 원본 HOLD.
- SentinelX Free host online, agent 0.23.60, running jobs 0, allowed commands 32, trusted fetch hosts 0; 허용 경로 외 원본 및 신규 작업 실행 미승인. 우회 없음.

## 다음 검수
1. 기존 historical diagnostic assets 우선 조사. 격리된 회전 응답에서 목표/실제 twist, yaw 및 XY drift, cmd source/smoother/policy 입력과 실제 pose를 동일 시계로 대조할 수 있는 검수 계약 수립.
2. 원인 입증에 필요한 최소 계측만 CI에서 검증. 동일 미션 재시도·임의 gain 변경·tolerance 완화·experimental SE2 전환 금지. 원인별 최소 수정과 대조 증거가 확보된 후만 Level2 Basic 재검수.
3. W09 필수 공백 병행. A01~A08 판정 변경 없음. 최종 사용자 인수/배포 없음. 다음: W08_BASIC_ISOLATED_SE2_RESPONSE_DISCRIMINATION_AND_W09_REQUIRED_GAP_JOIN.
