# 도서 WSL2 독자 재현성 검수 — R13 인계 및 W10 최종 사용자 인수

작성일: 2026-12-10 KST
인계 출처: WSL2 검수_12 / R12 최신 GitHub 권위 원장 및 실제 실행 receipt.
문서 성격: 재개 명세. 신규 검수 결과, Gate 승격 또는 사용자 승인 receipt가 아니다.

## 1. 역할 및 목표

20년 경력 ROS 2 개발자, Physical AI 시스템 아키텍트, WSL2·Gazebo Harmonic·MuJoCo·Nav2·MoveIt·DDS 전문가, 기술 도서 저자 및 검증 자동화 전문가로서 《ROS 2로 구현하는 피지컬 AI》 Ch01~Ch14 독자 필수 실습을 완성하고 W10 최종 사용자 인수 준비까지 연속 진행한다.

검수 시스템의 완성이 아니라 독자 실습의 완성에 집중한다. 기존 성공 증거를 최대한 재사용하며 실제 필수 실습 차단 원인만 최소 수정한다. 기존 FAIL/HOLD/RED/NOT_RUN 이력과 승인 범위를 유지한다. 명시적 사용자 인수 승인 및 필요한 배포 승인 전 main 병합과 독자 저장소 반영 금지.

## 2. 고정 인계 기준

- 개발 저장소: silverbjin/Pysical_AI_ROS2
- 독자 저장소: silverbjin/physical_ai_ros2
- 작업 브랜치: feat/book-ch01-ch14-wsl2-reproducibility
- 최신 조회 HEAD: `b32b421d21a43280c98fb88f7c150397ba005c6e` (2026-12-10 20:53:22 KST)
- 이전 R12 인계 문서 커밋: `f781fd76044a9e3592f2d5fbd424efbd18b1c2af`
- R12 실제 Ch06/07 실행 결과 commit: `fa908d034f2dc562fe93f895f8a43be31b52450e`
- R12 가이드/정오표 doc PIN: `fa981dce414fb2072d28bcfe1d8877de4e1780d1`
- Ch07 7.6 시작 명령 가이드 commit: `e29f11f7ec66449c818c9a2a4ff3ea911ebc2b9f`
- 실제 BookQA Ch06/07 Source PIN: `280f456112674f3dedb5b331a3ccd5aa31d7486e`
- Ch11 R10 운동 PIN: `5e4898b69149f10dba26b9ce5a50bf72286418c6`
- Ch11 IMU 수정 및 R11 PIN: `885abb655a984ddd82a65712fbf33fb3eb567682`
- 최초 baseline: `1931cac92585fc155357880b584c72c76d67257c`, tree `0d67e7f2bb3e83632a840fec36e54895f0a8c912`
- 단계: W09_IN_PROGRESS_REQUIRED_GAPS_HOLD
- 정확한 재개 지점: `R12_CH06_VERIFIED_SHUTDOWN_FIX_CH11_GUI_PHYSICAL_SAFETY_CH12_ABI_CH13_CH14_PROOF_52_JOIN`
- active_execution=null (최신 원장), active_ci=null (preliminary readiness 원장; 실시간 목록 미조회). 실제 실행/CI 충돌 여부 재확인.
- SentinelX: DESKTOP-4B51LPI, Agent 0.23.60, 온라인, operational=true, script_run capability 있음, 무료 슬롯 사용. R12 receipt에서 allowed_commands=0, file_ops_roots=0, 공식 script_run 경로 사용 확인. 연결 및 capability가 개별 작업 권한·파일 접근 적격성의 증명은 아니다.
- 검수 환경: Ubuntu-24.04-BookQA WSL2, nonroot bookqa(uid 1000), ROS 2 Jazzy, WSLg. 기존 Owner 환경 보존.

인계 문서 커밋으로 HEAD는 전진할 수 있다. 재개 시 위 PIN의 계승 관계와 최신 branch/main/reader HEAD를 확인한다. 실행 Source PIN, 가이드 PIN, 보고서 HEAD를 구분한다. 이전 승인된 Ch10 병합은 예외이며 되돌리거나 반복하지 않는다.

## 3. 권위 문서

경로: `docs/reports/book_wsl2_reproducibility/`

- BOOK_WSL2_STAGE_STATE.json
- BOOK_WSL2_LAB_MATRIX.json
- BOOK_WSL2_EVIDENCE_REGISTRY.json
- W10_110_ROW_STATUS_INDEX_RECEIPT.json
- W10_PRELIMINARY_READINESS_RECEIPT.json
- W10_R12_CH06_SHUTDOWN_CH07_GRIPPER_PROOF_RECEIPT.json
- W10_R12_CH07_HISTORICAL_COMPONENT_CH11_SAFETY_PROOF_RECEIPT.json
- W10_R11_GUI_SAFETY_PROOF_AND_CH06_REUSE_RECEIPT.json
- W10_R11_CH11_INTEGRATED_RECONNECT_ACTUAL_RECEIPT.json
- W10_R10_GATE_POLICY_ADJUSTMENT_RECEIPT.json
- W10_R10_ACTUAL_MOTION_RECOVERY_AND_ERRATA_RECEIPT.json
- W08_D08_NATIVE_BASIC_R02_SOFTWARE_TERMINAL_RECEIPT.json
- BOOK_WSL2_REPRODUCIBILITY_HANDOVER_20261210_R12_KO.md (이전 회차 세부 인계 및 누적 성과)

최신 R12 receipts와 stage/index의 신규 필드를 이전 preliminary snapshot 및 stale pending보다 우선한다. 다만 서로 다른 evidence scope를 합산해 PASS로 승격하지 않는다. 원장 불일치·과거 main_modified/reader_repo_modified 플래그는 Ch10 기존 인수 범위와 현재 작업의 변경 여부를 구분하여 감사한다.

## 4. R12 실적 및 남은 문제

### 4.1 Ch06 MoveGroup 종료 문제 — 제품 FAIL 유지
- R11 GUI job job_ea4cd810b546: build RC0, stationary readiness 및 Gazebo/RViz 창 scoped PASS, strict RC1, MoveGroup -11, Gazebo -15, late graph 5/5 empty, host rehash 3/3.
- R12 headless 진단 job job_74d2c23595f0: 19.35s, 진단 wrapper RC0, MoveGroup에만 SIGINT 후 다른 process group을 종료하기 전에 MoveGroup -11 재현. Gazebo -2, 최종 owned residual 없음, host log rehash PASS. GUI NOT_RUN_HEADLESS, offhost 원본 HOLD.
- 따라서 RViz 및 동시 group 종료가 없어도 재현된다. 진단 성공이 정상 제품 종료 성공은 아니다.
- 설치 MoveIt 2.12.4-1noble.20261105.180211, rclcpp 28.1.23-1noble.20261105.084818. upstream MoveIt2 #3680은 lifetime 가설 비교 후보이며 로컬 stack trace 미확보, 검증된 patch 없음. RRTConnect 설정과 persistent PRM 사례의 차이 고려.
- 동일 진단 반복 금지. 공식 승인 경로에서 제한된 backtrace 또는 해당 버전과 일치하는 검증된 upstream fix를 확인한 후 필수 실습의 최소 수정 여부 결정. 원인 미입증 시 HOLD 유지. 실행 중 기능, 관절/출력, 제품 정상 종료, graph/process/window, 후속 실습 회복 검증. Gazebo vendor 예외를 MoveGroup에 확대 적용 금지.

### 4.2 Ch07 그리퍼 실제 성과 및 G03/G04 재사용
- job_c5744450a8d1, 51.63s, RC0. 실제 BookQA GazeboSimSystem 및 활성 gripper_group_controller/joint_state_broadcaster.
- 7.6 열기 0.005m 목표 최대 오차 0.000182m, 닫기 0.020m 목표 최대 오차 0.000552m, 최종 두 joint 약 0.020m. bridge/Gazebo/rsp 모두 SIGINT RC0, owned empty, late graph 3/3 empty, Gazebo topic empty, host manifest 24/24.
- 7.6 가이드 시작 순서 보완 bash 12/12 및 Python AST PASS; 독자의 수동 전체 명령 실행/GUI, 실제 물체 파지 NOT_RUN, offhost HOLD.
- 역사 CI job 로그 5개 재조회 (새 CI/ZIP 재다운로드 아님):

| 범위 | Run ID | Job ID | 판정 |
|---|---|---|---|
| G03A frozen target IK/OMPL | 43549732286 | 132309157304 | plan-only scoped PASS, zero motion |
| G03B 단일 simulated arm | 43551454175 | 132314613441 | scoped 실행 PASS, gripper/object 제외 |
| G04A RGBD 24mm rod | 43552334447 | 132317376332 | perception scoped PASS, motor goal 없음 |
| E2 RGBD→MoveIt | 43914056590 | 133463919735 | plan-only scoped PASS, draft PR204 미병합 |
| G04B/E3 | 43993232265 | 133738838517 | hard geometry rejection, 실제 goal 미승인 |

G03B historical 851 joint samples, 최대 joint error 0.02204963rad, wrist FK error 0.01724702m. G04B wrist-rod collision 이력 보존, FULL PICK BLOCKED. 단독 gripper 성공과 각 component 성공을 통합 파지 성공으로 결합 금지. 원고 필수 범위와 current tree/command/env/원본을 대조하여 공백만 해결. 무근거 geometry 변경 또는 PR204 병합 금지.

### 4.3 Ch11 안전정지와 GUI — scoped 재사용, 최종 HOLD
- R10 job_fa8ad0ae62d7: 459 samples. explicit zero settled 1.972s, max speed 0.00041771123m/s, drift 0.00010699799m; expiry settled 2.006s, max speed 0.00041936543m/s, drift 0.000096486m. transition 2.958s. 즉시 또는 0.5초 이내 물리 정지는 NOT_VERIFIED. strict RC1/Gazebo -15 보존.
- R11 job_6373a17f1787: IMU72/RPY71/scan4/odom21/map1, map 197×197 known 1580, 제품 11 child 정상 종료. vendor RED 및 strict RC1 유지.
- recovery job_d5c14d3a9f33 RC1 보존; job_cf7eb23aa66c RC0 same boot, demo x=0.062365858245m, expiry velocity 0, graph/transport/owned empty, 이전 PID 없음.
- GUI job_f298e2108721: Gazebo/RViz 실제 X11 창, host rehash 5/5, 제품 정상 종료, 잔류 제거. Gazebo -15, GLSL diagnostic, manual visual NOT_RUN.
- 11.1 가이드/정오표: command integration 교육용 odometry(고정 slip .9, timer .033s, timeout >.2s, 자체 TF 없음)와 실제 물리 관측 분리. R06 odom119 재사용하되 물리 안전 입증으로 확대 금지.
- 원고/기존 물리 기준과 실측 경계를 확인, 부족한 안전 측정 및 필요한 실제 GUI 확인만 수행. 물리 기준 임의 완화 및 vendor waiver 자동 승인 금지.

### 4.4 Ch12·Ch13·Ch14·Ch10

| 항목 | 계승 | 필수 공백 |
|---|---|---|
| Ch12 | 최소 editable install/pip check, MuJoCo 16 tests, random 1000/24 falls, stand 1000/0 falls; 후속 nonROS stand job_5a7834037a4a RC0 host 6/6 | BookQA ROS ABI, 필수 ROS 실행, 180s historical TIMEOUT 원인 미확정, 모델 출처/권리; 기존 tool safety block 우회/재시도 금지 |
| Ch13 | Linux CI 48297834537 Basic 10/10, 86/86 raw; 실제 WSL2 job_9023675db96b Basic software profile 10/10 host 63/63; source PIN e32391299dac032120ddf31e45ae29d2cbdc9e65 | D07/D09, reader profile 및 안전/권리 JOIN; D01~D09 계약 유지; Full/Pick/Level3 금지 |
| Ch14 | 기존 Linux 및 Owner evidence metadata, 부분 source identity | Owner 원본 공식 read-only 접근/독립 검수/권리. 기존 archive SHA256 ff05c8c7c83808ecd24709d6c766c2abbff48ba0fd70f43d33243a40bd342568, bytes 3155152는 회수 완료의 증거 아님 |
| Ch10 | G00~G08 기존 L4 범위 한정 인수, PR212 병합, Issue #123 종료 | 승인 범위 원본·권리 및 8개 가이드 JOIN; 재개발 금지 |

Ch01~05, Ch08~09의 기존 scoped 성과와 RED/FAIL/선택 미검수는 R12 이전 인계 §4 및 해당 receipt를 계승한다. 이미 성공한 검수를 반복하지 않는다.

### 4.5 원고/가이드 검토
- 전체 110개 unique row (번호 107, 보조 3), 구조 확인 110/110.
- R11 55 → R12 57 → 최신 58 targeted semantic review, 잔여 52. 58/110은 약 52.7%의 targeted 검토 행 비율이며 전체 런타임 PASS율이나 포괄 의미 감사 완료율이 아니다.
- 원고 PDF 기존 SHA256 9a50af6f02aea5f08950b7e30f3c523a941d120c189d3c96fa430fd74ce0514c, 552쪽. 후속 indexed 검토에서 원본 PDF 신규 byte rehash 없음.
- R12 Ch07/7.4 (PDF 244–251): vision_basics, PointStamped header 및 pixel validity, decode 실패 시 false 보장 아님, HSV 조명 불변/최대 contour 최근접/Best Effort 전달 보장 오해 수정.
- Ch07/7.5 (PDF 252–258): PointStamped /camera/target_3d_base, 0.5m fallback 없음, 원 stamp TF, age .8s/sync .08s/depth .15–6m 및 optical frame, 표면 target과 물체 중심 구분. Bool unstamped, 안전 인증 아님.
- Ch11/11.1 (PDF 390–394): 교육 odometry와 물리 측정 구분.
- 남은 52개 원고 원문/가이드/소스/명령/출력/증거 JOIN. 앞선 58개도 targeted 한계 내에서 최종 필수 범위 누락 확인. 접근 불가 원본은 HOLD; 미열람 PASS 금지.

## 5. 수정 개발 로드맵 (R13 신규 작업명은 인계용 권고)

| 작업 | 목표 | 완료 조건 |
|---|---|---|
| R13-00 | 최신 HEAD·원장·실행 확인 | 최신 next/active claim, SHA 및 권한·격리 검토, stale 상태 구분 |
| R13-01 | Ch06 필수 종료 원인 및 최소 수정 | 로컬 backtrace 또는 검증된 upstream fix; 필수 기능과 정상 종료/복구 실증 또는 명시적 HOLD |
| R13-02 | Ch11 안전·GUI 및 Ch07 잔여 필수 | scoped 재사용, 안전/수동 GUI 공백 및 필수 통합 여부 판단, FULL PICK BLOCKED 보존 |
| R13-03 | Ch12 ROS ABI 및 필수 ROS 기능 | 공식 task-specific admission에서만 ABI·실행 증거 확보, 차단 시 독립 작업 계속 |
| R13-04 | Ch13 D07/D09, Ch14/Ch10 원본 및 권리 | 계약별 JOIN, 승인된 read-only 원본·출처 및 배포 권리, Basic 및 기존 승인 범위 유지 |
| R13-05 | 원고 52개 및 필수 정오표 | 110 unique 행, E1/필수 E2/핵심 E3 해소, E4 편집 분리 |
| R13-06 | W09 최종 통합 | matrix/registry/index/receipt 110행 대조, 필수 공백·독립 원본·stale pending 정리(이력 보존) |
| W10 | A01~A07 최종 감사 및 A08 사용자 승인 | 최종 source PIN, 보고서, 배포 manifest 및 제한 사항; 승인 전 main/reader 반영 금지 |

R13-01 우선, 원고와 기존 로그/원본/정오표 감사 병행. 공식 경로가 막혀도 다른 독립 작업 진행. CI 진행 중 소스/가이드/기존 증거 확인. 60분 이내 CI는 현재 세션에서 가능한 terminal까지 회수하되 시스템 세션 한계 및 공식 접근 제한을 지킨다. 동일 WSL2 호스트 시뮬레이션/GPU는 직렬화. 실행 요청만으로 완료 처리하지 않고 terminal receipt를 확인한다. 장기 대기나 백그라운드 개발이 가능한 것으로 가정하지 않는다.

## 6. 유지할 R10 Gate 조정 정책

Gazebo vendor 종료 오류만 좁게 예외 검토 가능하다. 필수 기능·출력 무결성·물리 안전정지·제품 노드 정상 종료·owned process/graph empty·동일 환경 후속 실습 성공이 모두 입증되어야 한다. raw RED 보존, 무증거 waiver 금지. Ch06 MoveGroup SIGSEGV를 Gazebo vendor 종료 예외로 일괄 처리하지 않는다.
증거 유형: PASS_INDEPENDENT_RAW_VERIFIED / REUSE_PRIOR_ACCEPTED_EVIDENCE / HOST_HASH_VERIFIED_ONLY / HOLD_OFFHOST_ORIGINAL_UNAVAILABLE. 기존 승인 범위는 source/env/criteria/provenance 동일성 검토 후 재사용. host SHA만으로 독립 offhost 검증을 주장하지 않는다.
원고: E1 해결, 필수 실행 E2 해결, 핵심 교육 E3 해결, E4 출판 편집 분리. 미열람 PASS 금지.
SentinelX는 검수 수단만 사용. 기존 사용자 승인 범위 내 공식 route, source PIN, host/session, 실행 범위/시간, 결과 저장, 프로세스 격리·보안 정책 확인. 안전 차단/접근 거절 우회 금지. 신규 유료 자원, 무단 설정 변경, 기존 환경 삭제, 신규 오케스트레이터, 광범위 teardown 연구, 장시간 PPO 재학습, Full/Pick/Level3, GPU/TensorRT 확장 금지. 불필요한 과거 원인 연구 동결.

## 7. W10 A01~A08 최종 인수 기준

| Gate | 현재 원장 | 인수에 필요한 판정 |
|---|---|---|
| A01 기능·안전 | HOLD | 모든 필수 기능과 안전 기준의 실제 또는 유효 재사용 증거 |
| A02 원고·가이드·소스 정합성 | HOLD | 110행 의미 검토 및 필수 errata 해결 |
| A03 독립 원본 증거 | HOLD | 허용된 원본/이전 승인 증거/host-only 및 미회수 상태 정확히 구분, 정책 충족 |
| A04 GUI·종료·후속 | HOLD | 필요한 GUI·물리정지·제품 종료·잔류 제거·후속 실습 복구와 vendor 예외 근거 |
| A05 이력 감사 | PRESERVED_NOT_FINAL_AUDIT | 전체 FAIL/HOLD/RED/NOT_RUN 및 조치·제한·범위 최종 감사 |
| A06 최종 범위·배포 권리 | HOLD_FINAL_SCOPE_AND_RIGHTS | 필수/선택 구분, 모델 및 자산 라이선스/배포 권리와 공개 manifest |
| A07 격리 독자 환경 | NOT_RUN_HOLD | BookQA 부분 실제 증거를 통합하고 필수 독자 재현성 공백 해소 |
| A08 명시적 사용자 승인 | NOT_RUN | A01~A07 근거와 남은 제한을 제시하고 명시적 승인 획득 |

A08 이전 main 병합과 독자용 저장소 반영 금지. Ch10의 기존 범위 한정 승인/병합은 이미 존재하며 재승인하거나 되돌리지 않는다. 최종 승인 후 두 저장소의 실제 변경 범위를 검토해 Ch01~14 공개 가능한 자료만 반영; Ch15/16 및 내부 검수 원본, 출판사 PDF, 권리 미확인 모델은 자동 공개하지 않는다.

## 8. 작업별 종료 기록

각 작업은 source SHA, 가이드 ID, 환경 및 의존성 버전, 실행 command/CI Run/Job ID, raw manifest/digest, 증거 독립성, 기능 및 안전, 제품/벤더 종료, 잔류 및 후속 실습, 원고 오류와 수정, 판정 및 제한, next를 기록하고 권위 원장을 갱신한다. 필요한 경우 CI 선검증 후 실제 WSL2 검수. 사용자 개입은 공식 권한 확보, 필요한 수동 GUI/안전 확인, 최종 승인 등 반드시 필요한 항목만 요청한다. 사용자 스크립트는 사전 검증된 복사·붙여넣기 형태 우선.


## 9. 즉시 재개 지시

최신 권위 원장을 조회하고 `R12_CH06_VERIFIED_SHUTDOWN_FIX_CH11_GUI_PHYSICAL_SAFETY_CH12_ABI_CH13_CH14_PROOF_52_JOIN`부터 실제 작업을 재개한다. R12 Ch06 진단, Ch07 gripper 24/24 host rehash와 역사 CI 5개, Ch11 R10/R11 scoped 증거 및 원고 58개를 재사용한다. 필수 공백만 해결하며 가능한 독립 작업을 병행한다. W10 A01~A07 근거에 따라 실제 준비 상태를 판단하고 명시적 사용자 인수(A08) 요청까지 진행한다. 승인 없이 main/reader 반영 금지.

## 10. 작성 시 확인한 범위 및 제한

본 인계 작성 시 GitHub branch HEAD, stage state, 110-row index, 기존 R12 인계 및 최신 R12 receipts 두 개, SentinelX 호스트 목록을 읽기 전용으로 확인하였다. 대화창 마지막 응답 전문, 실제 활성 job/CI 목록, 최신 양쪽 main HEAD, 원본 raw 파일 및 실행 적격성은 독립 재조회하지 않았다. 신규 runtime·CI·source 변경·Gate 승격 없음. 인계 문서 신규 커밋만 수행한다. R13 단계 이름과 순서는 작업 효율화를 위한 권고이며 권위 next 및 기존 D/A 계약을 변경하지 않는다.
