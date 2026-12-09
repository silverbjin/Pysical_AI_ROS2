# W08 D01/D02 정책·접촉 계측 후보 및 완료 계약

- 기준 2a2616b22c3a9e934554ce03bf875f28bebc3ca2; 기존 R01 격리 원본 52/52 및 archive-only CI 48259548111 재사용. 기존 R02 Basic FAIL, R01 diagnostic FAIL 보존. 역사 R2 원본에는 engine/ROS observation, last stop 등이 있지만 actor 300/12와 모든 physics contact의 동일 시간축 원본은 목록에 없음.
- 고정 upstream d010212의 실제 loop는 500Hz, policy 50Hz. policy inference 전에 참조값을 읽고 adapter step 직전에 명령을 갱신하므로 현재 step command와 실제 actor input은 동일 시각이라는 가정 금지. 최신 60차원 observation의 index9:12가 reference; 5개 history의 실제 300값, raw12, desired12 및 history action 기록.
- original session.run/compute_control/mj_step 반환값 변경 없음; trace 전용 wrapper, solver raw contact force 및 pre/post integration state, control/actuator/constraint force 기록. 추가 physics 호출 없음. 기존 안전 guard, 정착, 종료 유지. 실제 CI에서 trace completeness, 2ms/20ms stamp join, zero/양음 response 검수. 측정 오버헤드/재현성 영향 검토 필요. D03 causal proof 아님.
- D01 재사용 범위 확정, D02 candidate. D03 원인 입증 → D04 최소 수정 → D05 기존 기준 회귀 및 15mm 진단 권장 목표(정식 gate 아님) → D06 Basic 10/10 및 navigate/find/finish → D07 필수 증거 공백 → D08 actual WSL2 → D09 W10 A01~A07 및 별도 A08. 신규 학습·안전 완화·불필요한 반복 금지. 최소 수정 불가능 입증 시 구조 한계 보고.
- SentinelX ONLINE 18:22:31 KST, jobs 0; script_run disabled, trusted fetch host 0. 기존 원본 읽기 경로 제한 유지. Native admission 별도, W10 전이 금지.
