# W08 격리 SE(2) 원본 재분석 종료 및 Native 선행 순서

- R01 CI 48257744252: FAIL 유지. 415초, 원본 52/52 해시 확인. 진단 스크립트가 구간 시작 이전 DISARMED 표본을 포함한 것이 판정 실패 원인이다. 실제 free-scene 엔진은 5310 step을 완료하고 정상 종료하였다.
- 보완 CI 48259548111: SUCCESS (14초), 원본 재분석만 수행. SHA256 및 ZIP CRC, 출력 3/3 해시 독립 확인. 시작 경계를 (start,end]로 정정하고 구간 내 ARM 및 fault 검사를 유지하였다. 제품 코드와 안전 기준은 변경하지 않았다.

| yaw 입력(rad/s) | 표본 | 순변위(mm) | 정착 후 순변위(mm) | 실제 yaw(rad) |
|---|---:|---:|---:|---:|
| -0.1 | 150 | 33.585 | 34.568 | -0.281778 |
| +0.1 | 150 | 37.721 | 40.932 | 0.259616 |

Velocity Smoother 설치 노드 격리 시험 179표본 vx=0. Nav2와 smoother 없는 free-scene 시험에서도 raw/safe/engine vx=0인데 병진 이동 발생. 이는 downstream 정책+물리 결합이 드리프트의 충분조건임을 관측한 것이며 원래 Level2에서 RPP 또는 기하 역할을 배제하거나 정책과 접촉의 개별 원인을 확정하지 않는다. 원래 R02 금지접촉 FAIL 유지.

다음: 기존 보행 정책/접촉 진단 자료 재사용, 부족한 경우만 exact locked input으로 정책 tick 입력/출력 12축과 물리 step 전후 자세/속도 및 접촉력의 시간 정합 계측. 동일 명령/조건에서 first divergence 비교. 안전한 최소 수정의 근거와 CI가 확보되기 전 제품 변경 및 전체 미션 반복 금지.

W09 Ch10 8/8 명령 계약 정적 결합, Ch14.9 SHA preflight 보완, G07 원본 23/23 및 필수 11/11 재결합은 유지한다. 기존 Owner archive, 원고 원본, 대표 GUI 종료/후속실습, 신규 OS 필수 공백은 남는다.

사용자 지정 순서: 검증된 원인 및 최소 수정 CI → 실제 SentinelX WSL2 검수 → W10 최종 사용자 인수 준비 → 별도 승인. SentinelX DESKTOP-4B51LPI 17:00:57 KST 연결 소실, 재조회 offline, 진행 job 0. Native 미실행 및 W10 HOLD. 신규 유료 자원 생성 0, main/reader 변경 없음.

다음 재개: `W08_BASIC_POLICY_ACTION_CONTACT_RESPONSE_DISCRIMINATION_AND_W09_REQUIRED_GAP_JOIN`.
