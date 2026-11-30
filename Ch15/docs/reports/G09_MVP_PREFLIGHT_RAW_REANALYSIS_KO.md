# G09 — 동결 MVP 실제 30초 Preflight 원본 독립 재분석

## 판정
PREVIOUS_OWNER_PREFLIGHT_RAW_REANALYSIS_DIAGNOSTIC_FAIL. 사용자 지시에 따라 hourly 자동화 일시정지 및 현재 대화에서 즉시 작업. Remote QA 기능 동결 유지. 기존 사용자 환경에서 수집된 30초 preflight를 읽기 전용 회수·재분석했으며 신규 실환경 수집은 아님. 실제 620초 QG08 NOT_RUN, QG07 BLOCKED, QG10 HOLD, F06 FAIL, F01 NOT_RUN. main HOLD.

## 증거 범위
- 기존 collector PIN 0816a5d116063fd0816c3de50d3a00a4fe0043cb, status.json mode preflight, requested_seconds 30, 양 phase analysis_exit0 / wsl_exit0, acceptance NOT_EVALUATED. 보존된 실제 Windows/WSL2/Docker/ROS 원본 JSONL을 SentinelX 허용 읽기 경로에서 line range로 회수. 개인정보 및 원본 위치 공개 금지.
- 6 streams 3,634 rows 독립 계산. 모든 clock delta/interval bracket은 nanosecond integer (BigInt) 계산, endpoint rate=(value elapsed / bracket elapsed -1)*1e6. 인접 구간 offset bounds ±100ms 초과 확정/불확정 step을 각각 집계. 250ms monotonic gap, nonmonotonic, 5ms read bracket 별도 집계. 각 stream row count는 기존 summary/status와 일치. 10초 WSL RAW window는 첫 읽기 이후 min10s의 연속 구간으로 별도 계산; 해당 timestamp는 2^53 이내 정수이며 rate는 기존 analyzer와 같은 수준의 보수적 bracket 사용.
- F06 원본 archive 자체는 conversation/library 및 허용 workspace/uploads 검색에서 미확보(기존 f06.txt/verification sidecar만 확인). 이번 30초 preflight와 F06 원본을 동일 실행으로 취급하지 않는다. 원본 ZIP 전체 SHA256 및 모든 member byte hash 독립 검증 미수행; 회수한 decoded JSONL의 독립 수치 검증 범위만 주장한다.

## 결과 (실측 raw, 2026-11-30 이전 보존 데이터)
| Phase/layer | Rows | Duration s | MAX gap ms | RAW/MONO endpoint ppm interval | >100ms step |
|---|---:|---:|---:|---|---:|
| Idle Windows |555|34.855385|108.555|N/A|0|
| Idle WSL |600|29.947531|50.602|[-200.358,-200.321]|0|
| Load Windows |683|43.345967|203.130|N/A|0|
| Load WSL |599|29.962291|116.854|[-279.139,-279.089]|0|
| Load plain |599|29.979080|133.258|[-271.386,-271.310]|0|
| Load ROS |598|29.988921|141.868|[-262.197,-262.151]|0|

모든 stream nonmonotonic0, >250ms monotonic gap0, 인접 bracket으로 확정된 >100ms step0 및 threshold crossing uncertainty0. Load Windows wide bracket 1 (기존 5ms 기준 초과) → 완전한 quality 아님. ROS system_time rate [-3.013,2.000] ppm, steady_time [-0.256,0.359], ros_time [-0.429,0.362]. 상대 진행률이며 외부 UTC 정확도 보증 아님.

### 10초 WSL RAW/MONO 구간: 평균 상쇄 확인
| Phase | Window | Lower ppm | Upper ppm |
|---|---:|---:|---:|
| Idle |0|4322.077|4322.196|
| Idle |1|-3877.481|-3877.391|
| Load |0|-804.429|-804.210|
| Load |1|-2720.374|-2720.214|

기존 ±1000ppm provisional diagnostic threshold의 확정 초과 3/4. 기존 cross-analysis.json 두 phase DIAGNOSTIC_FAIL과 일치. Endpoint 평균이 작다는 이유로 PASS하지 않는다. 기존 저장 cross-analysis에서는 container/plain RAW 2 windows와 ROS RAW 1 window도 확정 초과로 분류; 해당 container별 10초 window 수치의 독립 재계산은 이번 범위 아님. Windows/Guest anchors RTT 약 271~481ms, 30초 상대 rate bounds가 ±수천ppm이므로 독립 Windows QPC 기준으로 정확한 장기 rate를 확정할 수 없음.

### timex와 서비스 감시
Idle 7 timex records modes0, tick_us 9942~9959, freq_ppm -19.707~+144.636, status 8193 1회(그 외 0). Load 7 timex records modes0, tick_us 9944~9958, freq_ppm -69.614~+6.709, status0. Guard preflight active/running/enabled, idle17/load19 rows all ok=true. Service가 실행 중인 기존 preflight에서 tick/freq가 변동했고 10초 RAW 상대 진행률의 방향 전환이 관측됨. 5초 간격 timex 표본으로 구간 전체 적용 tick/freq나 writer를 확정할 수 없음. 기존 R07 +90962ppm/약2.93s step과 구별되는 상태. 단순 평균, NO_STEP, active guard, Docker/ROS 정상 exit를 실제 안정성 또는 UTC PASS로 해석 금지.

## 직접적인 다음 작업 및 차단
- 독립 lab 계약 G09_R10_ISOLATED_WSL_LAB_CONTRACT_KO.md 유지. SentinelX 현재 operational host는 기존 사용자 PC 1대뿐; 별도 격리 Windows/WSL2 없음. 기존 hosted Windows import/WSL 실행 실패 증거 보존. 사용자 PC를 공개 self-hosted runner 등록하거나 새 유료 VM 생성 금지. 현 allowlist read-only; script_run disabled; 실제 service/clock 변경이나 target boot 미수행.
- 원본 F06 archive 재확보는 허용 workspace와 Library 범위에서는 불가. F06 재시도 policy, freshness/safety threshold 변경 금지. 새 Remote QA 운영 개발 금지.
- 실제 별도 lab 확보 후 기존 PIN과 계약의 실제 preflight, supervised service-only candidate/restore, 620s idle/load 및 원상복구 상태의 검증으로 넘어간다. 사용자 PC 변경 전 QG07/08/10 필수 선행 계약 및 복구 증명 충족. 외부 UTC 별도.
- Hourly task paused (user requested immediate execution). No ongoing unattended execution claimed. Actual user handoff NOT_READY. No merge.

## 참고
G09_MVP_FREEZE_F06_CLOCK_BOUNDARY_REVIEW_KO.md, G09_R10_ISOLATED_WSL_LAB_CONTRACT_KO.md, pinned clock_drift_analyzer.py / clock_cross_layer_analyzer.py.
