# W07 S00~S03 원격 차단 대응 및 기존 자산 재사용 (2026-12-09)

## S00/S01 — 사실과 한계
기준 23d66b5fae81811780435cf0bf34b15802763cff. 사용자가 공식 지원 문의를 제출했다고 보고했다. 답변/요청 ID/정확한 차단 시각 미확인. 기존 receipt ddab185826fc25d4f5e9ac808fb486da448ba1b0의 후보 스크립트 SHA256 기록은 보존하나 이번 감사에서 정확한 거부 payload를 독립 재회수하거나 SHA를 재계산하지 못했다. 기존 구문검사 PASS는 이전 기록이지 이번 재실행 결과 아님. 차단 원인 불명. 권한 확대/동일 요청 재전송/다른 경로 우회 없음. SentinelX online 확인, 원격 실행 없음.

## S02 — 실제 기존 자산 감사
W01~W06 고정 커밋에서 6개 스크립트 본문과 blob 조회. W03 17,428 characters 및 W05 11,378 characters 기존 실행 이력 존재; 복잡도/크기만으로 차단 원인 단정 불가. W04 설치·ABI 검수와 실제 물리 검수 분리 사례, W05 전용 venv/Viewer, W06 고정 SHA/격리/Receipt 계약을 재사용한다. 기존 실행기 자체를 재실행하지 않는다. Ch12 기존 17개 파일의 경로와 blob, 역할을 계약에 기록. 기존 verifier는 모든 기준을 충족한다고 가정하지 않는다. Viewer READY는 실제 창 관측과 다르고 ROS 통합 검증기는 enabled=true 실행으로 dry_run 미발행을 증명하지 않는다. Gazebo pause와 13 raw joint names→12 policy mapping 별도 검증.

## C — 불필요한 학습과 반복 제거
12.4 기본 CLI task=locomotion. 기존 goal 64 transition/0.226891 parameter delta/0% success는 goal 학습·저장·재생 역사 증거일 뿐. manifest package0.5.0에 NumPy 버전이 없다. 기존 12.8 locomotion result blob ede6960610c11bd4c19b9fcd20763ad873b6d9e6: 2048 transition, delta1.3754912614822388, task locomotion, package0.8.0/NumPy1.26.4. 12.4 default task pipeline과 12.8 공유 재사용 후보로 등록하되 원래 guide 512/2048 명령의 설정·실행을 대체 PASS하지 않는다. 두 모델의 hash/manifest witness는 보존, provenance 및 실제 로딩은 HOLD. 평가 기록/원본 logs 추가 JOIN 필요. test_ppo.py에는 실제 학습, test_robust_env.py::test_real_ppo_update는 model.learn(32) 포함. 무필터 pytest 및 학습 검수기 반복은 금지. 기존 source/guide 및 110행 기준은 변경하지 않는다.

## S03 — 책임별 기술 계약 (데이터만, 원격 실행기 없음)
- W07-01: HISTORICAL_ACTUAL_PREFLIGHT_PASS; 선행 없음
- W07-02: FILE_WITNESS_PASS_TRUST_PENDING; 선행 없음
- W07-03: MANIFEST_MATCH_PASS; 선행 없음
- W07-04: NOT_RUN; 선행 W07-01
- W07-05: NOT_RUN; 선행 W07-04
- W07-06: NOT_RUN; 선행 W07-04, W07-05
- W07-07: HISTORICAL_TRAINING_CANDIDATE_NO_NEW_TRAINING; 선행 없음
- W07-08: NOT_RUN; 선행 W07-02, W07-03, W07-04
- W07-09: NOT_RUN; 선행 W07-04, W07-08
- W07-10: NOT_RUN; 선행 W07-04, W07-05, W07-06, W07-08, W07-09

기술 계약을 JSON으로 고정하고 10개 정적 fixture 검사(정상1/부정9)를 수행: 10/10 PASS. 실제 설치/ABI/Viewer/추론/ROS 테스트로 승격 금지. 실제 신규 WSL2 runtime0, CI0, training0, paid0. 호스트 실행권한 또는 안전 검사 상태가 해제되었다는 주장은 없다. S03 기술 설계 완료, 지원되는 실행 절차 확인 전 S04 HOLD. 지원 답변에 따라 실행 계약의 최종 허용 여부 확인. S05 및 W08 이후 정식 실행 미완료.

## Ch10 최신 독립 원장
097ef99f60b6bd3103433e4c38fb4d83fb7237f9: G06_DYNAMIC_CROUCH_CANDIDATE_CI_PENDING, WAIT_G06_CROUCH_CI_TERMINAL_JOIN. G06 3번째 profile attempt 48194618840 FAIL_TWO_DIAGONAL_CYCLES, active 2.312s, switch1, XY drift0.183645m, max tilt7.34485deg, mission NOT_RUN. 후속 CI 48195449408 원장상 진행 중. G05 scoped PASS와 모든 8행 HOLD 유지. 중복 실행 없음.

## 제한
본 작업은 B/C 설계·감사·정적 fixture 수준 적용이다. 차단을 해결하거나 스크립트를 원격 전송/실행한 것이 아니다. 기존 성공 증거를 실제 신규 독자 실행으로 승격하지 않는다. A01~A08 및 FRESH_OS_NOT_RUN 유지. main/reader repository 변경 없음.
