# 도서 WSL2 독자 재현성 검수 — R12 인계 및 W10 최종 사용자 인수

작성일: 2026-12-10 KST
인계 출처: WSL2 검수_11 / R11 종료 및 최신 GitHub 권위 원장 대조.
문서 성격: 작업 재개 명세. 새로운 실행 결과 또는 인수 Receipt가 아니다.

## 1. 역할 및 최종 목표

20년 경력 ROS 2 개발자, Physical AI 시스템 아키텍트, WSL2·Gazebo Harmonic·MuJoCo·Nav2·MoveIt·DDS 전문가, 기술 도서 저자 및 검증 자동화 전문가로서 《ROS 2로 구현하는 피지컬 AI》 Ch01~Ch14 독자 필수 실습을 완성하고 W10 최종 사용자 인수 준비 및 명시적 사용자 승인까지 진행한다.

검수 시스템의 완성이 아니라 독자 실습의 완성에 집중한다. 이전 성공 증거를 최대한 재사용하고, 필수 실습을 실제 차단하는 원인만 최소 수정한다. 기존 인수 범위와 FAIL/HOLD/RED/NOT_RUN 이력을 보존한다.

## 2. 고정 인계 기준

- 개발 저장소: silverbjin/Pysical_AI_ROS2
- 독자 저장소: silverbjin/physical_ai_ros2
- 작업 브랜치: feat/book-ch01-ch14-wsl2-reproducibility
- 인계 원장 조회 HEAD: `4977a3402339acc459f207c81d1e64883d56d611`
- R11 보고 시작 HEAD: `8b30a4155181984ae00c05817ec8a2ec08b0b268` (최신 HEAD 아님)
- Ch01~14 원래 baseline: `1931cac92585fc155357880b584c72c76d67257c`; tree `0d67e7f2bb3e83632a840fec36e54895f0a8c912`
- Ch11 R10 운동 원본 PIN: `5e4898b69149f10dba26b9ce5a50bf72286418c6`
- Ch11 IMU 수정·R11 실제 검수 PIN: `885abb655a984ddd82a65712fbf33fb3eb567682`
- BookQA 앞선 실습 PIN: `280f456112674f3dedb5b331a3ccd5aa31d7486e`
- 재개 지점: `R12_CH06_MOVE_GROUP_SHUTDOWN_CAUSAL_AND_REMAINING_REQUIRED_GAPS_PROOF_55_JOIN`
- 현재 상태: W09_IN_PROGRESS_REQUIRED_GAPS_HOLD. active_execution=null, active_ci=null (원장 기준).
- 인계 시 SentinelX 호스트 DESKTOP-4B51LPI 온라인, operational=true, Agent 0.23.60, script_run capability 노출. 이는 개별 작업 권한·파일 읽기 범위·실행 적격성의 증명이 아니다.
- 검수 환경: Ubuntu-24.04-BookQA WSL2, nonroot bookqa, ROS 2 Jazzy, WSLg. 기존 Owner 환경 보존.
- 과거 preliminary main SHA 개발 34df56bfec11897bdf667d519347f88450c2994b, 독자 084c967bffa01f4690fc0c78b39ff39f116a0441. 최신 main은 재개 시 다시 확인하며 이 값을 최신으로 가정하지 않는다.

인계 문서 커밋이나 이후 진행으로 HEAD가 전진할 수 있다. 위 HEAD의 계승 관계와 현재 원장을 읽기 전용으로 먼저 확인하고 최신 권위 상태로 재개한다. 실제 실행의 Source PIN과 보고서 HEAD를 구별한다.

## 3. 권위 문서

기본 경로 `docs/reports/book_wsl2_reproducibility/` 아래:
- BOOK_WSL2_STAGE_STATE.json
- BOOK_WSL2_LAB_MATRIX.json
- BOOK_WSL2_EVIDENCE_REGISTRY.json
- W10_110_ROW_STATUS_INDEX_RECEIPT.json
- W10_PRELIMINARY_READINESS_RECEIPT.json
- W10_R10_GATE_POLICY_ADJUSTMENT_RECEIPT.json
- W10_R10_ACTUAL_MOTION_RECOVERY_AND_ERRATA_RECEIPT.json
- W10_R11_HISTORICAL_CI_PROOF_AND_HOST_ADMISSION_RECEIPT.json
- W10_R11_CH11_INTEGRATED_RECONNECT_ACTUAL_RECEIPT.json
- W10_R11_GUI_SAFETY_PROOF_AND_CH06_REUSE_RECEIPT.json
- W08_D08_NATIVE_BASIC_R02_SOFTWARE_TERMINAL_RECEIPT.json

R11 마지막 통합 receipt 갱신 commit ae83bb80438a67a3aa4acae06e79918c0cfbe630. 원장 상태가 본 문서의 요약과 불일치하면 실제 원장, 원본 및 사용자 승인 정책을 우선하고 불일치를 기록한다.

## 4. 계승 성과와 검수 한계

| Chapter | 계승 가능한 성과 | 잔여 범위 |
|---|---|---|
| 01–02 | BookQA ROS/Jazzy, DDS, Action, Service, Turtlesim 이동, RViz 창 및 복구 scoped PASS | 개별 원고/증거 최종 JOIN |
| 03–05 | Gazebo/TF/URDF/관절 제어 실제, Ch05 R04–R06 3/3 scoped PASS | 기존 R01 기능 FAIL 원인 미확정, vendor RED 보존. 필수 영향 있을 때만 추가 조사 |
| 06 | 실제 계획·관절 실행 및 BookQA Gazebo/RViz 창, historical Pose/Pilz mock 성과 | MoveGroup -11, Gazebo -15, 필수 GUI/정상 종료 판정 |
| 07 | G00 static, G01 detector/G02 scoped actual | G03/G04 그리퍼 및 가이드 필수 운용 |
| 08 | MuJoCo MJCF/Gym, PID-owned viewer 정상 종료 2회 및 다음 실행 | 과거 SIGINT RED와 import FAIL 보존, 필수 scope JOIN |
| 09 | R09 actual physical stance scoped PASS | vendor RED 보존, 필수 잔여만 검토 |
| 10 | G00~G08 L4 범위 한정 인수 및 PR212 병합, Issue #123 종료 | 기존 승인 범위 재사용, 원본/권리/정합성 JOIN. 재개발 금지 |
| 11 | Ch11.1 119 odom, 명령 만료 영속도, map_saver_cli map 197×197/known 1580, IMU/DDS 종료 수정, 실제 GUI 및 다음 실습 복구 | 물리 안전정지 기준·통합 체인·수동 GUI/GLSL 판정; vendor waiver 미승인 |
| 12 | 최소 editable install/pip check, 16개 MuJoCo test, Random 1000 step/24 falls, Stand 1000 step/0 falls, W07 범위 기존 증거 | BookQA ROS ABI 적격성 및 필수 ROS 기능, 모델 출처/권리, 과거 180s TIMEOUT 보존 |
| 13 | Linux CI R02 Basic 10/10 및 raw 86/86, 실제 WSL2 Basic software profile R02 10/10 및 host raw 63/63 | D07/D09 의무 계약의 잔여, reader profile 및 안전/권리 JOIN. Full/Pick/Level3 금지 |
| 14 | 과거 Linux 및 Owner 증거 메타데이터 재사용, 소스 동일성 부분 확인 | Owner 원본 읽기 전용 회수 및 공개 가능 범위/권리 |

전체 가이드 110 (번호 107, 보조 3), 구조 확인 110/110, 원고 targeted semantic review 55/110, 잔여 55. 이는 전체 런타임 PASS 비율이 아니다. PDF 기존 SHA256 9a50af6f02aea5f08950b7e30f3c523a941d120c189d3c96fa430fd74ce0514c, 552쪽; 후속 indexed review는 새 원본 바이트 재해시 아님. 원본 PDF 접근 제한 보존.

### 4.1 Ch06 최우선 원인 분석

R11 마지막 actual job `job_ea4cd810b546`: build RC0, stationary readiness 및 Gazebo/RViz window scoped PASS, launch RC0이나 strict RC1, MoveGroup exit -11(SIGSEGV), Gazebo exit -15. 종료 직후 ROS graph 잔류 항목이 있었으나 늦은 관측 5/5 empty, owned process/transport/window 제거, host rehash 3/3. 정상 MoveGroup 종료의 증거는 아님. 수동 시각 품질 NOT_RUN.
설치 관측: ros-jazzy-moveit-ros-move-group 2.12.4-1noble.20261105.180211, ros-jazzy-rclcpp 28.1.23-1noble.20261105.084818.
upstream MoveIt2 #3680은 비교 후보일 뿐 동일 원인 미입증, MoveItPy #3721과 구분.
historical CI 43342281346 Pose mock (position 0.00059m, orientation 0.004881rad), 43344842325 Pilz 4 segments mock (max observed deviation 0.000032m), 43405940935 DLS diagnostic (0.0006721m); 정상 destructor 실증 대체 불가.

### 4.2 Ch11 R10/R11 증거

- R10 motion job job_fa8ad0ae62d7: 459 관측 샘플, explicit zero tail max speed 0.000417711 m/s, expiry tail 0.000419365 m/s; displacement 0.000106998m / 0.000096486m. 물리적으로 감속·안정된 관측은 있으나 즉시 또는 0.5초 내 물리 정지 입증 아님.
- R11 integrated job job_6373a17f1787: IMU72, RPY71, scan_stabilized4, odom21, map1; 197×197, known 1580; IMU 정상 종료 및 제품 child 11개 clean, strict RC1 vendor RED.
- recovery job_d5c14d3a9f33 strict RC1 보존; job_cf7eb23aa66c RC0, same boot, demo x=0.062365858245, expired velocity 0, graph/transport/owned group empty, 이전 PID 없음.
- GUI job_f298e2108721: actual Gazebo/RViz X11 windows, host rehash 5/5, 제품 노드 11개 정상 종료, graph/transport/window/owned clear, Gazebo -15 및 RViz GLSL diagnostic 유지; 수동 시각 품질 NOT_RUN.
- Ch12.1 후속 nonROS stand job_5a7834037a4a RC0, 1000 step/0 falls, host hash 6/6. same boot 또는 ROS ABI 검수로 확대 해석 금지.

## 5. R12 이후 실행 순서 (권고 작업 단위; 기존 W/D/A 계약 우선)

| 작업 | 목표 | 완료 조건 |
|---|---|---|
| R12-00 | 최신 원장/HEAD/호스트/작업 충돌 감사 | 기존 종료 receipt 재사용, active claim 확인, 권위 상태와 재개 지점 확정 |
| R12-01 | Ch06 MoveGroup shutdown 인과 검토 | 기존 로그·버전·launch/controller/plugin 종료 순서 대조, 정상 종료와 late graph empty 구분; 근거 있는 최소 수정 및 동일 기능/GUI/종료/다음 실습 검수 또는 사실 기반 HOLD |
| R12-02 | Ch07 G03/G04 | 원고 및 필수 가이드 명령 기준으로 gripper 실제 상태·입출력/필수 운용 확인; 안전정지·잔류·후속 복구, 기존 G00~G02 재사용 |
| R12-03 | Ch11 물리 안전 및 GUI | R10 실제 운동 재사용 가능성 확인, 물리 정지 기준/측정 경계 JOIN, 필요 시 승인된 최소 검수; GLSL과 실제 렌더 장애 구분; 수동 미검수 표기 |
| R12-04 | Ch12 ROS ABI | 기존 W07 증거와 BookQA 경계 대조, 승인된 공식 경로가 있는 경우에만 Python/ROS ABI preflight·필수 ROS 실행; 이전 safety block 우회/재시도 금지 |
| R12-05 | Ch13 D07/D09 및 Ch14·Ch10 원본/권리 | 기존 D01~D09 계약별 JOIN; Basic 범위 유지, 승인된 읽기 전용 원본, 출처/라이선스/배포 권리 확인; 기존 인수 반복 금지 |
| R12-06 | 잔여 원고 55개 | 110 unique row로 중복 제거, 원고-가이드-소스-실행명령/출력/증거 매핑, E1/필수 E2/핵심 E3 해소, 정오표 및 E4 분리 |
| R12-07 | W09 전체 통합 | 110행 matrix/registry/index/receipt JOIN, 필수/선택 및 원본 상태 구분, stale pending 정리(이력 삭제 금지), 최신 A01~A07 검토 |
| W10 | 최종 사용자 인수 준비 및 승인 | 최종 source PIN, 최종 검수 보고서, 독자 배포 manifest, 잔여 HOLD 및 승인 요청; 명시적 승인 이후 A08 receipt 및 병합/독자 반영 |

원격 실행이 막히거나 CI가 진행 중인 동안 원고 감사·기존 로그 분석·소스 diff·정오표를 병행한다. 동일 호스트의 시뮬레이션/GPU 실행은 충돌 방지를 위해 직렬로 수행. 가능하면 60분 이내 CI는 현재 작업 세션에서 terminal 결과까지 회수하되 대기만 하지 않는다. 실행 중은 완료가 아니며 중복 실행 금지. 실제 세션 한계나 공식 도구 차단 시 원장에 재개 지점과 작업 상태를 남긴다. 백그라운드 연속 실행 능력을 가정하지 않는다.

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

## 9. 재개 지시

최신 권위 원장을 읽고 R12_CH06_MOVE_GROUP_SHUTDOWN_CAUSAL_AND_REMAINING_REQUIRED_GAPS_PROOF_55_JOIN부터 작업을 실제로 수행한다. R12-01 Ch06을 우선하고 원고 55개 및 다른 잔여 항목은 충돌 없는 범위에서 병행한다. 기존 성공 검수는 반복하지 않는다. 실행 요청만 하고 완료 처리하지 말고 terminal evidence를 회수·검토한다. W10 최종 사용자 인수 준비까지 가능한 작업을 연속 수행하되 명시적 승인과 보안 경계를 넘지 않는다.

## 10. 작성 시 확인한 제한

GitHub branch HEAD와 위 원장/receipt 및 SentinelX 호스트 목록만 읽기 전용 확인했다. 이 문서를 작성하는 과정에서 새로운 WSL2 실행, CI, 소스 수정, 원장 판정 승격은 수행하지 않았다. 실시간 활성 작업 목록·실행 적격성·새로운 main HEAD는 재개 시 확인할 것. R12 세부 작업 ID/순서는 인계를 위한 권고이며 기존 계약을 변경하지 않는다.
