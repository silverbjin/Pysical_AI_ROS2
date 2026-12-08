# W00 기존 증거 감사 — 중간 체크포인트

2026-12-09 KST. 원격 읽기 및 문서 작성만. 신규 시뮬레이션, CI, 학습, 제품 수정 없음.

## 실제 확인
- Ch01~13 98 번호절+3 보조=101개, Ch14 9개, 총 110개 가이드(107 번호절). 기준 SHA의 14개 docs 디렉터리 직접 확인. 기존 원장 53 SCOPED_PASS / 35 EVIDENCE_REVIEW_REQUIRED / 8 HOLD / 1 FAIL / 1 BLOCKED. 기존 원장 불변.
- PR206/207/172 병합 확인. #118/#123/#130/#171 OPEN. 기존 브랜치 검색에서 동일 목적 브랜치 미발견; 독립 브랜치 생성. PR207 변경은 workflow sparse 2개 파일 참조 및 ci 보고서뿐. 현재 baseline 이후 변경이라 전체 main 병합 금지.
- 기존 CI 등록 26개 run 실제 metadata 조회: success 25 / failure 1. Ch07 7.6 run 43354355284 failure는 원장에 실제 개폐와 별도 종료 성공 43358805356 결합으로 기록; 합산 run PASS 아님. 43172324152, 43131816598, 43354355284 artifact 목록 현재 비어 있음. 원본 만료/삭제 여부 단정 금지, 새 raw 재검증 미수행. 나머지 artifact 조회 및 SHA/환경/소스 영향 JOIN 미완료.
- Ch11 GZ_PARTITION 기존 원문: 30.022 sim sec, 높이 0.247993~0.249050m, 기울기 최대 1.265도, 40 tests PASS. 현재 SHA 재현으로 자동 승격 금지.
- Ch12 기존 JSON: 147 tests PASS, 64 step PPO pipeline success rate 0.0; MuJoCo 401, Gazebo 334 active samples, sim time 50Hz. Gazebo raw joint-name count 13과 정책 관절12 계약 구분 필요. 장기 보행 제외.
- Ch13 기존 JSON PARTIAL, R5 94 asset 및 114 source/script, BT selected case PASS (single-worker self-review), 13.8 basic 두 모드 PASS 보고. 전체 파지·운반·배치 아님. 94 asset 새 clone 검수 우선, 원본 freeze/현재 파일 대조 필요.
- Ch14 G09 정제 receipt/보고서 읽음: PIN 6c458e345236b124c9aa60f65788f35cfed74e62, 6 packages, 13/13, 400/400/400, 398/398/397, archive 82/82 historical independent hash. PIN→baseline compare ahead8 behind0, 31 changed files: docs/README/CI/evidence only, no runtime package/script changes observed. CI artifacts 15115816641,15116306486,15116137030,15116041923 metadata available. Owner raw tar not retrieved this audit. CPU headless scope only, no repeat. Final per-path impact/rights/GUI contract audit pending.

## SentinelX 사전 조회 (W01 일부만)
Free 1/1 operational, Windows host online, WSL2 Ubuntu 24.04.5 LTS running, kernel 6.18.40.1, WSL 3.0.1.0, WSLg 1.0.79, systemd, Docker client/server 29.9.3, timedatectl synchronized/NTP active at query. Default distribution 22.04; always specify 24.04. Windows identity/path details deliberately omitted. Allowlist 31 commands, script_run disabled, WSL evidence path not permitted by current policy, exec max 600s. No new settings or execution privileges altered. ROS/GPU/GUI/ABI/resources and process collision not yet checked. Need narrow dedicated read-only preflight and SHA-pinned runner permission (no blanket unrestricted mode). FRESH_OS_NOT_RUN.

## Next
W00 remains OPEN: full guide command/expected/stop audit, existing artifact/source comparison, criteria/required vs optional finalization, existing runner discovery. Matrix lists 110 actual guides with separate historical/current statuses. W01 partial, remote runtime blocked until narrow execution/evidence capability supplied. No new PASS or R4. No source/main/reader changes; no paid jobs initiated.

## 후속 W00 가이드 명령 색인 체크포인트
전체 110개 원격 가이드 본문 fetch 및 blob SHA/제목/명령 블록 위치 색인 완료. 8개 장별/그룹별 JSON의 110개 고유 경로를 LAB_MATRIX와 1:1 JOIN. Ch01~04 초기 색인은 백틱 울타리 v1이며, Ch05~14는 백틱+물결표 v2. v1 누락 가능성과 인라인 명령, 실제 기대/종료의 의미 검토가 남아 있다. 코드 블록 개수 0은 실습 부재 또는 오류라는 뜻이 아니다. Ch05/06에서 물결표 울타리 누락 발견 후 재색인(코드 변경/시뮬레이션 없음). Ch10는 문서 인벤토리만, 동적 실행/코드 수정 금지 유지. R0의 경로·명령 정합/원본 증거 영향 비교/세부 정량 Gate 미완료. W00_IN_PROGRESS 유지. 새 실습 PASS 0, CI/물리 실행 0.

## 재사용 실행기 및 PR207 추가 확인
CI 디렉터리 74개, workflow 64개, Ch11 scripts 10개, Ch12 15개, Ch13 41개, Ch14 61개 엔트리를 조회. 선택 실행기 7/7개 원문 blob 조회와 키워드 기반 기능 후보 색인(실행하지 않음): W00_EXISTING_RUNNER_CANDIDATES.json. 세부 부작용, cleanup, dependency, 실제 GUI 및 source pin 계약은 실행 전에 검토한다. 기존 실행기를 우선 사용하며 범용 원격 인프라 개발 금지.
정정: PR207은 별도 병합 이력이 있으나 Ch14 기준 workflow에 이미 __init__.py와 mission_target_gate.py 두 sparse 경로가 존재하고 보고서 blob도 동일하다. workflow 전체 blob은 서로 다르다. 따라서 해당 sparse 수정 재적용/cherry-pick 불필요. 최신 main 통합 금지. 기존 검수는 신규 실행하지 않았다.

## W00 후속 감사 결과 (원본 CI·명령·권한)
[교육용 상세 보고](W00_RAW_EVIDENCE_AND_POLICY_REVIEW_KO.md), [가이드 의미 및 W02 계약](W00_GUIDE_SEMANTIC_FINDINGS_AND_W02_CONTRACT_KO.md). 27 Artifact 목록·26 head/chapter Tree·102 가이드 literal 명령165건, 두 CI 원본 digest 및 scope 재계산 완료. 실제 사용자 권한 승인과 Agent 정책의 차이로 W01 remote execution 미수행. W00 세부 계약 검수 미완료; 기술적 HOLD/FAIL 및 기존 source 범위 유지.

## W00 후속 범위 확정
[실습 범위 및 실행기 admission](W00_SCOPE_AND_RUNNER_ADMISSION_KO.md). 84 번호 실습+3 지원 가이드의 범위, 14 unique subtree exact diff, 26 shared CI 입력 diff, 7 기존 후보+3 관련 실행기 검토 완료. 실제 정책 미적용과 R0 잔여 보존. 신규 실행 0.

## 원장 정합 확인
26개 CI root 비교 중 25개는 ci 하위 Tree 재귀 비교, Ch13 Run 43131816598의 과거 ci Tree는 존재하지 않아 신규 추가로 분류(26번째 재귀 실행으로 계산하지 않음). W02 15개와 W03~09 84개, Ch10 HOLD 8개, 지원 가이드3개 = 110개 plan 행 검증 완료. 기존 scope 필드는 이전 값 별도 보존 후 새 plan.scope와 일치시킴. §4.3 yaw 오차 0.015rad 이내 및 nonzero stamp 35개 이상 기존 가이드 기준 추가 명시. 동적 경로 및 외부 의존성/설치/실행 검수 미완료. 새 runtime PASS 없음.
