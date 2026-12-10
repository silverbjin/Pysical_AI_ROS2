# 도서 WSL2 독자 재현성 검수 — R06 인계 (WSL2 검수_9 → WSL2 검수_10)

- 작성일: 2026-12-10 KST
- 개발: silverbjin/Pysical_AI_ROS2
- 독자: silverbjin/physical_ai_ros2
- 브랜치: feat/book-ch01-ch14-wsl2-reproducibility
- 검수 원장 고정 HEAD: a088f887545462f704ca3a256fc9dcf2ab924f96
- 직전 검수 HEAD: 032c696ec0a7ffd2f22335b20fea49d57ce9bcf2
- 최초 Ch14 기준 commit/tree: 1931cac92585fc155357880b584c72c76d67257c / 0d67e7f2bb3e83632a840fec36e54895f0a8c912
- BookQA 실행 source PIN: 280f456112674f3dedb5b331a3ccd5aa31d7486e
- 단계: W09_IN_PROGRESS_REQUIRED_GAPS_HOLD
- 재개: W09_BOOKQA_CH11_LOCAL_AUTH_INSTALL_CH12_ENV_TIMEOUT_CAUSAL_REVIEW_AND_REMAINING_REQUIRED_SCOPE
- 활성 CI / execution: 원장상 null / null (재개 시 실시간 재조회 필수)
- 최종 사용자 인수: false. 이 문서는 인계이며 인수 receipt가 아니다.

## 1. 목표 및 우선순위

《ROS 2로 구현하는 피지컬 AI》 Ch01~Ch14의 독자 환경 재현성 완성 및 W10 최종 사용자 인수 준비를 수행한다. SentinelX 자체 복구·신규 인프라 개발을 목표로 삼지 않는다. 기존 성공을 재사용하고 필수 실습 공백, 독자 명령, 원고·코드·가이드의 정합성, 증거 원본 및 배포 적격성을 우선한다. 사용자의 명시적 최종 승인 이후에만 전체 main 병합·독자 반영을 수행한다. Ch10은 별도 승인 범위가 이미 배포되었으므로 중복 병합하지 않는다.

## 2. 권위 문서 (위 고정 HEAD의 이 디렉터리)

- BOOK_WSL2_STAGE_STATE.json — 최우선 stage/next/active_execution 및 최신 완료 기록
- BOOK_WSL2_LAB_MATRIX.json — 110행 단위 판정
- BOOK_WSL2_EVIDENCE_REGISTRY.json — 원본, PIN 및 증거 범위
- W08_D01_D09_COMPLETION_CONTRACT.json — D01~D09 기존 완료 조건
- W10_PRELIMINARY_READINESS_RECEIPT.json — R03 §9 A01~A08 기존 인수 계약 및 최신 blocker
- W10_110_ROW_STATUS_INDEX_RECEIPT.json — 110행 상태 인덱스(완전 evidence JOIN 아님)
- W09_BOOKQA_CH06_CH07_ACTUAL_CH09_CH12_GAP_PROOF_RECEIPT.json / W09_BOOKQA_CH06_CH07_ACTUAL_CH09_CH12_GAP_PROOF_KO.md — 최신 작업 종료 증거
- W09_R05_CONTINUATION_BOOKQA_CH05_CH06_CH07_CH08_PROOF_RECEIPT.json
- W09_BOOKQA_SERVICE_DYNAMIC_TF_GAP_RECEIPT.json
- W08_D05_D06_BASIC_TERMINAL_CI_R02_TERMINAL_RECEIPT.json
- 이전 R05 및 R03 인계의 안전·검수·인수 계약 유지. 이 문서의 요약이 원장/계약을 덮어쓰지 않는다. 이전 receipt의 역사적 FAIL 및 stale narrative는 최신 UPDATE/원장과 함께 읽고 과거 기록을 삭제하지 않는다.

## 3. 현황 및 기존 성공 재사용

가이드 조사 110/110(번호 107, 보조 3), 본문 read 110, 522 fenced blocks 및 1327 command candidates, 비-HOLD literal audit 102 guides/165 run-launch occurrences. 이는 구조/목록 검토이며 실행 성공률이 아니다. 3교 의미 대조 29/110, 81행 미완료. 110행 구조 매핑은 완료. R3 인덱스 NOT_RUN 26, UNSET 3; 상태 분류가 혼합되어 있어 단순 PASS 합산 금지. R4 사용자 인수 미완료.
- W01~W07: 기존 환경/설치/통신·빌드·실습 검수의 scoped 증거 재사용. W07의 기존 GUI, wheel replay, MuJoCo, ROS 기능과 DDS 검수 증거를 재사용하며 지원 경로 HOLD, 모델 provenance·권리, Gazebo RED, 필수 행의 잔여는 보존.
- W08: D01 재사용, D02 시간 JOIN, D03 528입력 exact replay 및 300 paired actor attribution, D04 최소 terminal approach 기하 수정, D05 41/41 회귀, D06 CI Basic 10/10 PASS. CI run 48297834537, job 148281839300, artifact 16281882711, source e32391299dac032120ddf31e45ae29d2cbdc9e65, raw 86/86. Native R01 VISION_EXPIRED FAIL 보존. D08 R02 실제 WSL2 process-scoped software profile Basic 10/10, host raw 63/63, normal shutdown/owned residual 0 범위 한정. D07 partial proof/raw/semantic HOLD, D09 Basic guide profile validated, D07 필수 공백 HOLD. Full/Pick/Level3 성공, 전체 contact-pair 안전 검증 또는 수동 GUI 인수를 주장하지 않는다. 기존 Basic forbidden contact FAIL run 48242271555, D05 R01 prebuild FAIL 48296359063 보존. 신규 정책 학습, Gait Clock 임의 변경 및 범용 제어기 개발 금지.
- W09 R04: 실제 Gazebo clock+GUI 및 정상 RC0 이후 동일 boot RViz 관절/TF/window 복구, host raw 65/65. GUI child -2, 관찰 실패 및 수동 GUI 미검수 보존.
- BookQA: Ubuntu-24.04-BookQA / bookqa uid1000; 개발 배포판 변경 없이 격리 검수 진행. ROS Jazzy 설치 상태와 core DDS/action, TurtleSim 이동/RViz 창 및 owned recovery scoped PASS. Ch02 service R02 실제 spawn/duplicate/respawn/add/no-server scoped PASS(raw 9/9); no-server 로그 실패인데 rc0인 한계 보존. Ch04 dynamic TF 63/63 distinct, combined host rehash 7/7. Ch03 GUI/clock/2 joints/TF scoped PASS, Gazebo child -2 RED. Ch05 R04~R06 3/3 scoped PASS, R01 failure causal HOLD 및 vendor RED. Ch08 R03 PID-owned WM_DELETE_WINDOW 정상 RC0 두 번, 다음 viewer PASS, 과거 SIGINT RED와 R02 FAIL 보존.
- Ch06 actual named FakeSystem 5 joints, max error 0.005453 rad <= 0.06. 원본 RC1, 종료 2초 graph 5개 유지; 별도 6초/6회 late graph empty. 정상 destructor/pose IK/Gazebo 물리 미검수. host raw 17/17+1/1.
- Ch07 3/3 build, G00 static, 7.3 synthetic ROS images 3 exact, G01 invalid 7종 거부, G02 actual headless RGBD 40/40/40, pixel 4, 3D target 2, ready 1. R01 Windows 길이 FAIL 및 R02 outer RC32 보존; inner RC0, host raw 16/16+31/31, owned 7그룹 제거 및 late graph empty 5회. G03/G04/GUI/transport 미검수.
- Ch09 1/1 build, URDF 12 joints/18 links, SDF 12 joints/4 friction. fresh physical stance NOT_RUN.
- Ch10 별도 L4 인수 및 PR212/main/독자 배포, Issue #123 종료 기존 이력 보존. 원본 official access HOLD; 이전 3 repo runtime/QA identity 확인은 해당 PIN 범위이며 최신 직접 old tree 조회 실패를 보존.
- Ch11 rosdep apt simulation 62 new/0 upgrade/0 remove, actual install local admin auth pending.
- Ch12 job_114b202f0dfc TIMEOUT 181.05s, 후속 scope 파일/로그 없음, 해당 경로 process 없음, 원인 미확정. 신규 PASS 없음; 기존 200 step replay만 재사용.
- Ch13 docs-only delta 및 Ch14 runtime child tree 동일성의 검증된 범위 재사용; Ch14 owner archive byte size 3155152, SHA256 ff05c8c7c83808ecd24709d6c766c2abbff48ba0fd70f43d33243a40bd342568. 원본 접근/권리 HOLD.
- 3교 원고 552쪽, 기존 PDF SHA256 9a50af6f02aea5f08950b7e30f3c523a941d120c189d3c96fa430fd74ce0514c. 구조 110/110, 의미 29/110. 최신 6행 추가; 새 PDF byte rehash는 하지 않음. 출판사 원문 PDF 및 raw asset은 승인 없이 GitHub 커밋/배포 금지.

## 4. 실행 로드맵 (R06 제안 순서; 기존 W09-R01~R06 계약의 이름/범위 변경 아님)

R06-P01 — 시작 시 GitHub branch HEAD, main/reader HEAD, 계약·원장, 활성 CI와 SentinelX job 상태를 읽는다. 인계 이후 진행된 작업은 JOIN하며 중복 실행하지 않는다. 최신 authoritative next가 진전되었으면 그 지점을 따른다. BookQA actual source PIN과 필요한 소스 변경 영향 검토.
R06-P02 — Ch11 BookQA 의존성: 기존 62/0/0 apt simulation과 공식 패키지 계획 재사용. 현재 설치 상태 및 simulation 변경 확인. 지원되는 로컬 관리자 인증 경로로 필요한 패키지만 설치(기존 환경/배포판 보존), installed state/build/rosdep/필수 SLAM·Nav2 독자 명령 및 기존 기준에 따른 기능·안전·종료 검수. 인증이 필요하면 정확한 최소 사용자 작업만 요청하고 P03~P07을 병행한다. 인증/정책 우회 금지.
R06-P03 — Ch12 timeout causal review: job_114b202f0dfc terminal metadata, execution budget, 마지막 정상 로그, venv/pip/ABI, 모델 provenance, 환경 준비와 runtime 분리 여부 및 owned residual을 확인. 새 로그가 없다면 원인 미확정 유지. 기존 200-step replay 및 W07 결과의 exact scope 비교, 부족한 필수 구간만 제한된 고정 PIN 실행. 시간 초과가 제품 기능 실패인지 준비 단계 실패인지 증거로 구분.
R06-P04 — Ch06 pose IK/Gazebo 및 종료, Ch07 G03/G04 GUI/transport, Ch09 fresh physical stance, Ch11/12 필수 기능, Ch02/04 GUI scope 등 각 행의 기존 통과 증거와 source identity를 먼저 JOIN. 명시적 기존 필수 계약에 필요한 gap만 실제 실행. Ch05 R01 인과 미확정 사항이 필수 기능 재현성에 미치는 영향 검토; 이미 통과한 R04~R06 반복 금지. Ch13 D07/D09와 Ch14 필수 범위도 병행 JOIN.
R06-P05 — 원본 증거: Ch10/Ch14 및 필요한 기타 원본에 대해 공식 read-only root가 현재 허용되는지 재조회. 이전 file_ops root 0/path_not_allowed, offhost raw export false. 허용된 공식 경로에서 원본 ZIP/manifest/size/SHA/CRC/inner hashes와 PIN/환경/기능 범위를 독립 확인. host rehash를 독립 offhost export와 혼동 금지. 원본 미확보 시 HOLD 명시, 필요한 최소 사용자 파일 제공/공식 root 설정 요청. 권리 없는 모델/원고/raw 공개 금지.
R06-P06 — 3교 대조: 기존 29행 재사용, 남은 81행은 110 row matrix 기준으로 원고 페이지·코드·실제 독자 명령·예상 결과를 대조한다. Ch10/13/14 범위 차이와 Ch07/7.7, Ch08/8.4, Ch11/11.7 등 기존 mismatch를 우선. 원고 PDF 재접근 필요시 공식 제공 자료 사용, 원고 bytes와 검토 인덱스 구분. errata는 페이지/행/원인/수정안/재검수 필요성 기록, 의미 변경/출판 수정은 승인 필요.
R06-P07 — W09-R04 GUI/recovery 및 A07: 기존 동일 boot Gazebo→RViz 및 BookQA core 증거 재사용. 남은 mandatory GUI/정상 종료/owned graph·transport·process·window recovery/다음 실습 및 수동 증거 검수. 현재 BookQA 분리 배포판이 존재하나 fresh OS 최종 조건은 미충족. 기존 승인된 좁은 Gazebo vendor post-function teardown gate revision(25행)만 적용: 기능·안전 성공, owned residual 제거, 후속 실습 정상의 증거 조건 확인; vendor RED 보존. 필수 기능 FAIL/정상 종료 계약 위반/안전 FAIL을 일괄 면제하지 않는다.
R06-P08 — W09-R05/R06 및 W10: 110행 final evidence matrix JOIN; 번호/보조 구분, 각 행 R0~R4 실제 evidence, source/tree/asset PIN, 원고·독자 명령, residual·recovery, history, rights, acceptance scope. W10 후보 SHA 고정, 개발 main/reader diff 및 배포 manifest 검토; 원장 및 증거 인덱스 일관성 확인, A01~A07 실제 충족 여부를 심사하고 A08 최종 승인 요청. 승인 전 전체 main 병합/reader 반영 금지.

## 5. W10 기존 인수 게이트 (완화 금지)

| Gate | 최신 원장 상태 | 해소 방향 요약(권위 계약 우선) |
| --- | --- | --- |
| A01 | HOLD | 필수 실제 기능·안전 범위 공백 해소 |
| A02 | HOLD | 원고/가이드/코드 110행 의미 정합성, 수정 승인 |
| A03 | HOLD | 공식 원본 접근 및 independent raw JOIN |
| A04 | HOLD | GUI, 종료, owned residual, 다음 실습 회복 및 미검수 관찰 |
| A05 | PRESERVED_NOT_FINAL_AUDIT | FAIL/HOLD/RED/NOT_RUN 이력 보존 및 최종 감사 |
| A06 | HOLD_FINAL_SCOPE_AND_RIGHTS | 필수/선택 범위, 모델 권리, 배포 manifest |
| A07 | NOT_RUN_HOLD | 승인된 격리 OS 기반 필수 대표 설치·실행·GUI 인수 증거 |
| A08 | NOT_RUN | A01~A07 정리 후 명시적 사용자 승인 |

A07은 과거 named distro 부재 기록과 현재 BookQA 실제 존재/부분 성과를 혼동하지 않는다. 현재 미충족 상태이며 승인/환경의 실제 조건을 최신 권위 원장으로 재확인한다. R3 인덱스의 과거 26 NOT_RUN는 최신 추가 증거를 자동 반영한 전수 재판정이 아니다. 미충족 gate를 임의 면제하지 않는다. 범위 한정 완료는 해당 실제 성공만 뜻하며 전체 도서 인수가 아니다.

## 6. 실행 정책 및 중단 복구

- 사용자 승인 범위: 공식 SentinelX 실제 WSL2 검수, 고정 SHA 독립 작업환경/필요 의존성 설치, Ch10/14 read-only 회수, Ch13 Basic 기능/안전/종료, Gazebo/RViz/후속 실습, 격리 Ubuntu 24.04 WSL2. 기존 권한·계약 내에서만. 기존 개발환경 삭제, 전역 무차별 kill, 신규 유료 리소스, 보안 정책 우회, 기존 안전 기준 완화, 명시적 최종 인수 전 전체 병합 금지.
- SentinelX는 실제 WSL2 검수 도구이지 개발 목표가 아니다. 현재 지원되는 route, allowlist, timeout, root, uid, boot, source PIN, lock 및 owned process 경계를 읽기 전용 확인. 과거의 특정 승인 또는 32 allowlist는 다른 payload에 대한 포괄 승인 아님. 실패한 admission을 우회 재시도하지 않는다.
- CI-first: 새 수정은 문법/정적 fixture 및 CI에서 충분히 검수하고 실제 필수 증거만 로컬 검수. 기존 raw/CI 성공의 source 영향이 없으면 재실행하지 않는다. 60분 이내 CI는 가능한 작업을 병행하며 결과를 확인한다. 현재 세션이 지속될 수 없는 경우 활성 job/run과 next를 원장에 저장하며 비동기 완료/자동 재개를 허위 약속하지 않는다.
- 실행 전 PIN·SHA256·명령/의존성 검증, 실행별 고유 evidence path, timeout/owned groups, 종료 receipt·원본 hash 독립 JOIN. Job 종료 상태만으로 PASS 처리하지 않는다. active job 존재 시 중복 dispatch 금지. 원장 stale claim은 실제 종료와 원본을 대조한 뒤만 정리.
- 신규 사용자 개입은 인증/실제 관찰/권한/원본 제공/최종 승인 등 필요한 경우로 한정한다. 로컬 스크립트 제공 시 충분한 CI/구문/실행 정책 검토 후 복사-붙여넣기 블록과 정확한 대상/예상 결과를 제시한다. 기존 서명 오류·YAML invalid escape 기록을 보존하고 검증 없는 스크립트를 배포하지 않는다.
- 매 단위 결과를 한국어 기술 보고 및 JSON receipt로 커밋. stage, next, active, source SHA, run/job ID, raw digests, scope, FAIL/HOLD/RED/NOT_RUN 및 수정 영향 기록. 원장 진전 없이 반복 상태 조회/인프라 확장 금지.

## 7. 새 대화창 시작 프롬프트

당신은 20년 경력 ROS 2/Physical AI 아키텍트이자 WSL2, Gazebo Harmonic, MuJoCo, Nav2, MoveIt, DDS 및 검증 자동화 전문가이다. silverbjin/Pysical_AI_ROS2의 feat/book-ch01-ch14-wsl2-reproducibility 브랜치에서 이 R06 인계문서와 권위 원장을 읽고 WSL2 검수_9 작업을 이어간다. 검수 기준 a088f887545462f704ca3a256fc9dcf2ab924f96, 정확한 재개점 W09_BOOKQA_CH11_LOCAL_AUTH_INSTALL_CH12_ENV_TIMEOUT_CAUSAL_REVIEW_AND_REMAINING_REQUIRED_SCOPE. 시작 시 실제 최신 HEAD, active CI/SentinelX, 기존 receipt를 재조회하여 이미 완료된 작업은 반복하지 않는다. 기존 D01~D09 및 W10 A01~A08 계약을 유지하고 R06-P01~P08 순서(독립 작업 병행)로 필수 공백을 해소하며 사용자 인수 준비까지 진행한다. SentinelX 자체 개발은 동결하고 도서 실습 완성을 우선한다. Ch11 관리자 인증이 필요하면 최소 요청만 하고 독립 작업을 계속한다. 기존 scoped 성공, 모든 실패/제한 이력과 권리 HOLD를 보존하고 main/reader 반영은 명시적 최종 인수 승인 이후에만 한다. 결과, blocker, 근거, next를 GitHub 권위 원장과 commit에 남긴다.

## 8. 인계 작성 범위와 제한

이 문서는 고정 HEAD의 GitHub 원장과 최신 보고서를 읽어 작성한 문서-only 인계이다. 새 CI/WSL2/SentinelX 실행, 원본 다운로드, 원고 직접 재대조, 인수·제품 변경을 수행하지 않았다. 원장상의 active null은 실시간 Agent 상태의 독립 확인이 아니다. R06-P01~P08은 효율적인 후속 작업 순서 제안이며 기존 게이트를 변경하지 않는다. 인계 커밋의 SHA는 작성 이후 별도로 확인한다.
