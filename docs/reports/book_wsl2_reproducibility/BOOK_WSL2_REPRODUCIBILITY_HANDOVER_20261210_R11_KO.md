# WSL2 검수_11 → WSL2 검수_12 — R11 인계 및 W10 최종 인수
작성일: 2026-12-10 KST. R10 종료 원장에 근거한 후속 작업 지시이며 최종 인수 영수증이 아니다.

## 1. 목적 및 범위
20년 경력 ROS 2/Physical AI 아키텍트, WSL2·Gazebo Harmonic·MuJoCo·Nav2·MoveIt·DDS 전문가 및 도서 저자로서 《ROS 2로 구현하는 피지컬 AI》 Ch01~Ch14 독자 필수 실습의 완성과 W10 인수 준비를 수행한다. 검수 시스템이나 SentinelX 자체 개발이 아니라 독자 실습의 완성을 우선한다. 검증된 범위의 증거를 재사용하고 필수 기능·실행·안전·GUI·복구 공백만 최소 수정한다.

## 2. 고정 기준 및 재개
- 개발: silverbjin/Pysical_AI_ROS2
- 독자: silverbjin/physical_ai_ros2
- 브랜치: feat/book-ch01-ch14-wsl2-reproducibility
- R10 시작 HEAD: 74711b3ed7f7a62605fe57bc1b620d0d2203285a
- R10 종료 기술 기준 HEAD: 76a3abb3dded8e4f1223d1daafab7f9f2c039560 (R09 대비 +20 commits)
- 이 문서 커밋과 기술 기준은 구분한다. 다음 대화에서 실제 최신 HEAD, tree, diff, 원장 및 활성 CI/SentinelX job을 먼저 확인한다. 후속 변경이 있으면 회귀하지 말고 증거 JOIN 후 재개한다.
- 현재 원장: W09_IN_PROGRESS_REQUIRED_GAPS_HOLD; active_execution=null, active_ci=null (조회 시점 원장 기준, 실제 호스트 상태 재조회 필요).
- 재개: R10_CH11_INTEGRATED_IMU_AND_GUI_CH12_AUTHORIZED_ABI_CH06_CH07_REQUIRED_PROOF_JOIN

## 3. 권위 문서
동일 디렉터리 docs/reports/book_wsl2_reproducibility/의 다음 파일을 먼저 읽는다. 기술 기준 SHA에서 고정 조회하고 최신 변경과 대조한다.
- BOOK_WSL2_STAGE_STATE.json
- BOOK_WSL2_LAB_MATRIX.json
- BOOK_WSL2_EVIDENCE_REGISTRY.json
- W10_PRELIMINARY_READINESS_RECEIPT.json
- W10_110_ROW_STATUS_INDEX_RECEIPT.json
- W08_D01_D09_COMPLETION_CONTRACT.json
- W10_R10_GATE_POLICY_ADJUSTMENT_RECEIPT.json (사용자 승인 정책; A08 승인 아님)
- W10_R10_ACTUAL_MOTION_RECOVERY_AND_ERRATA_RECEIPT.json
- W10_R10_ACTUAL_MOTION_RECOVERY_AND_ERRATA_KO.md
- W09_R09_CH09_CH11_SHUTDOWN_AND_PROOF_RECEIPT.json
- 루트 BOOK_ERRATA_KO.md 및 README.md
기존 R03 A01~A08, W08 D01~D09 계약 및 기존 raw 판정을 유지한다. 변경된 정책은 R10 receipt에 한정한다.

## 4. 완료 성과와 재사용 경계
- 110/110 구조·가이드 확인(107 numbered, 3 supporting). 원고 집중 의미 대조 47/110, 63 잔여. 구조 PASS는 실행/의미 PASS가 아니다. 이전 PDF SHA256 9a50af6f02aea5f08950b7e30f3c523a941d120c189d3c96fa430fd74ce0514c, 552p; R10에서 PDF 원본 재취득하지 않음.
- Ch01~05: BookQA 설치·DDS/Action·Turtlesim·서비스·정적/동적 TF·Gazebo/관절 구동의 기존 범위 성공 재사용. Ch05 R04~R06 3/3 실제 관절 응답 성공; R01 실패 및 미규명 원인과 vendor RED 보존. 필수 GUI 등 실제 공백만 확인.
- Ch06: named mock 계획·실행 범위 PASS, 기존 strict RC1 및 late graph empty 보존. Pose/Cartesian/Gazebo GUI 필수 공백.
- Ch07: G00/G01/G02 및 영상 범위 PASS; 기존 실패 보존. 필수 gripper/G03/G04/GUI 범위 확인 필요.
- Ch08: 기존 실제 모델/Drop/Gym 및 viewer close/reopen 2/2 재사용. 8.4 목표/거리 출력 및 finally close 수정 b2256c850fd3cf7c5d4954324fa91c0d91cce254; 합성 fixture 5/5, 실제 GUI 미검수.
- Ch09: R09 실제 stance 4751 joint samples, 3 body poses, pitch abs max 0.00816rad, stand RC0, vendor 강제종료 RED, 잔류 없음. R01 transport FAIL 보존.
- Ch10: 별도 L4 승인 범위 재사용(REUSE_PRIOR_ACCEPTED_EVIDENCE); 비교 pin 68c74e51c61746637b93a4647ec186147fdb4b54, 266 files 비교 runtime/QA 변경 0, 원본 offhost HOLD. 전체 도서 R4 승격 금지, Issue #123 및 이전 제한 유지.
- Ch11: job_fa8ad0ae62d7 (pin 5e4898b69149f10dba26b9ce5a50bf72286418c6), 459표본, 영속도/명령 만료 후 실제 물리 안정 관측. settled max linear 0.00041771123/0.00041936543 m/s; 0.5초 내 실제 정지 입증 아님. 제품 RC0이나 IMU Future destructor traceback, vendor -15, strict RC1. host rehash 11/11.
- Ch11 IMU 수정 a0021f90fc4d21c86e706c2d3e72fa4023ed64b4, pin 885abb655a984ddd82a65712fbf33fb3eb567682. job_f03abfc41d4c DDS SIGINT/SIGTERM 각 3/3, 각 25표본, RC0, traceback 없음, host 3/3. 원래 예외의 정확한 원인과 전체 mapping_total 수정 후 검수 미완료.
- Ch11.5 split job_1d7d3d0f292f: IMU341/Scan34/filtered3/odom102, SLAM active, map→odom, 137×137/known1502, product RC0/traceback 없음, Graph·Transport empty, 같은 boot 다음 ROS demo RC0, 만료 속도 0, host 16/16. vendor -15/strict RC1. split은 imu_processor 미실행; 통합 이동/지도 저장/GUI 및 안전 증거를 대체하지 못한다. 기존 R07 map_saver_cli RC0, 197×197 known1580은 해당 범위 재사용.
- Ch12: R06 minimal editable install/pip check 및 16 tests, random/stand 1000step 각 기존 성공 범위 재사용. job_5a7834037a4a Ch12.1 stand 1000step 낙상0 RC0 host6/6, NumPy2.5.5/MuJoCo3.3.7/Gymnasium1.2.1. 동일 BookQA 배포판의 별도 non-ROS job이며 동일 boot 또는 ROS ABI 증거 아님. 원래 TIMEOUT 원인 미규명. 12.8 필수/선택 의존성 가이드 분리; ABI 이전 safety block 미재시도.
- Ch13: Linux CI Basic10/10, regression41/41, raw86/86; 실제 WSL2 D08 R02 software profile Basic10/10, host63/63; 기존 R01/접촉 실패 보존. Ch13 변경은 START_HERE_13_8_KO.md(75개 비교)이며 D07/D09 HOLD. Full/Pick/Level3 확대 금지.
- Ch14: 기존 G07 원본 23/23, 11/11 및 runtime tree 비교 범위 재사용. Owner ZIP 3155152 bytes SHA256 ff05c8c7c83808ecd24709d6c766c2abbff48ba0fd70f43d33243a40bd342568 미회수; 독립 원본/권리 HOLD.
- R10 독자 정오표 및 README 연결, 23/23 matrix 경로 일치. 신규 CI 0, 신규 유료 자원 0. main/reader 변경 없음.

## 5. R11 실행 순서 (제안된 작업 ID, 기존 원장 next 우선)
R11-00 기준 동기화: 최신 브랜치·tree·CI 및 호스트 job 확인, 원장과 110행 matrix/index/registry 일치, 중복 실행 방지. 종료된 실행은 원본/RC/해시/잔류/범위 독립 JOIN. 무관한 job 중단 금지.
R11-01 Ch11 통합 IMU·안전·GUI: 수정된 pin 및 가이드 기반 mapping_total의 실제 IMU 경로, 필수 topic/TF/SLAM, 이동→명시적 zero/expiry→정지와 기존 안전 기준을 실제 측정. 기존 map-save·split·DDS 증거는 범위가 일치하면 재사용. 제품 정상 종료/traceback 없음, 잔류 owned process/graph/transport/window, 동일 환경 후속 ROS 실습을 검증. RViz GLSL 오류는 실제 필수 표시 품질에 영향이 있는지 확인하고 필요한 경우만 최소 수정. 실제 사용자 관찰이 필요하면 NOT_RUN 보존 후 최소 요청. 자율 탐색 등 가이드 필수 여부 판정 후 필요한 부분만 검수. 모든 vendor 면제 조건을 충족한 경우에만 범위 한정 처리.
R11-02 Ch12 ROS ABI 및 필수 실습: 공식 허용된 실행 경로에서만 가이드 NumPy1.26.4/rclpy/MuJoCo/Gymnasium/Torch/SB3, 필요한 ROS node/import/연동, 명령·안전·후속 실습 복구를 실제 확인. cv_bridge/OpenCV는 핵심 PPO 직접 의존성과 선택 이미지 진단을 구분하고 필수인 경우만 검수. ROS setup 이전 nounset 오류는 wrapper 오류이며 ABI 실패로 단정 금지. 이전 safety-block 요청 재시도/우회 금지. 허용 경로가 없으면 HOLD, 사용자 실행이 필수인 경우 사전 CI/fixture 검증된 최소 고정 SHA 스크립트 한 번으로 묶는다. 12.1 non-ROS 성과를 ABI로 확대 금지. 장시간 PPO 재학습 금지.
R11-03 Ch06·Ch07·Ch08 필수 잔여: Ch06 pose/Cartesian/Gazebo/GUI(6.5 정오표의 실제 0.04m X-Z LIN·PTP 및 가이드 기준), Ch07 gripper/G03/G04·필수 transport/GUI, Ch08.4 실제 viewer/목표 출력 및 close. 기존 성공 빌드/설치/기능 중복 실행 금지. warehouse MongoDB 등 선택 항목은 필수 여부 확인 후 명시적으로 제한. Ch01~05/09 기타 잔여 필수 범위도 matrix로 확인.
R11-04 원고 63행·정오표 병행: 110행 구조와 의미를 구분, E1 모두 해결, 실행 필수 E2 및 교육 핵심 E3 해결, E4 편집 별도. 출판 3교의 실제 페이지·원고·가이드·소스·명령·결과·증거 연결. PDF 원본은 공식 제공 경로만 사용하고 기존 hash와 비교; 색인 일부를 전체 본문 PASS로 처리하지 않는다. 읽지 않은 행 HOLD. BOOK_ERRATA_KO.md/가이드/README 동기화.
R11-05 Ch10/13/14 원본 및 권리: Ch10 기존 인수 범위 재사용 근거 고정, Ch13 D07/D09 완료 계약 충족(원고·원본·필수 범위 JOIN), Ch14 공식 읽기 전용 원본 회수 및 모델 provenance/배포 권리 확인. 공식 파일 root 부재 및 정책 차단 시 우회 금지; host hash only와 독립 원본 검증 분리. 새 CI는 기존 증거로 필수 공백을 메울 수 없을 때만.
R11-06 W09/W08 종료 및 W10 준비: 110개 unique rows(107+3), 모든 필수 실습별 실행/안전/GUI/복구·원고·증거·권리 점검. 기존 FAIL/HOLD/RED/NOT_RUN 이력 보존, 지원 3행은 별도 runtime으로 계상 금지. 필수 공백 없을 때만 해당 gate 승격. Ch13 D01~D09 및 W09 종료 계약 검증.
R11-07 W10 최종 사용자 인수 요청: A01~A07 실제 충족 확인 후 A08 명시적 승인 요청. 부족하면 구체 HOLD와 다음 작업 기록, 통과 허위 주장 금지. A08 이전 main merge/reader 반영/정식 배포 금지. 승인 후에만 별도 최종 receipt와 종료 원장 작성 및 충돌·tree 정합성 검토 후 반영.

## 6. R10 Gate 정책 (변경 없음)
vendor 종료 RED는 필수 기능, 결과 무결성, 실제 안전정지, 제품 노드 정상 종료, owned process/graph 잔류 없음, 같은 환경에서 다음 실습 성공이 모두 증거로 확인될 때에만 독립 필수 Gate에서 제외할 수 있다. raw RED 유지. 실행 중 기능 오류, 안전 실패, 제품 traceback, 필수 GUI 실패 또는 복구 부재는 제외 대상이 아니다. R10 통합 chain 미완료로 blanket waiver 없음.
증거 유형: PASS_INDEPENDENT_RAW_VERIFIED / REUSE_PRIOR_ACCEPTED_EVIDENCE / HOST_HASH_VERIFIED_ONLY / HOLD_OFFHOST_ORIGINAL_UNAVAILABLE. 재사용 시 source/env/criteria/provenance 비교. 독립 원본 확인 불가능을 PASS로 승격하지 않는다.

## 7. W10 Gate 현재 상태 (최신 readiness receipt 기준)
| Gate | 상태 | 남은 조건 |
|---|---|---|
| A01 | HOLD | 필수 설치/기능/안전/GUI 공백 |
| A02 | HOLD | 원고 63행, 필수 정오표 및 가이드 대조 |
| A03 | HOLD | 독립 원본/증거 계보 및 범위 대조 |
| A04 | HOLD | 통합 종료·잔류·다음 실습 복구 및 GUI |
| A05 | PRESERVED_NOT_FINAL_AUDIT | 이력 보존 최종 감사 |
| A06 | HOLD_FINAL_SCOPE_AND_RIGHTS | 최종 범위·배포 manifest·모델 권리 |
| A07 | NOT_RUN_HOLD | Ubuntu-24.04-BookQA 실제 부분 성공; 전체 필수 독자 재현 미인수 |
| A08 | NOT_RUN | A01~A07 충족 후 명시적 사용자 승인 |
A07은 독립 OS 실제 부분 성공이 있으므로 모든 실행이 NOT_RUN이라는 의미가 아니다. A08 미승인.

## 8. 운영 계약 및 완료 산출물
CI 우선 최소 검수, 독립 가능한 정적/원고/문서 작업 병행, CI와 호스트 실행 식별자·종료 원본·SHA 고정 JOIN. 공식 지원 경로만 사용, 안전 정책 우회·allowlist 우회·신규 유료 자원·기존 환경 삭제 금지. SentinelX 인프라/신규 오케스트레이터/vendor 종료 연구/하드웨어·GPU·TensorRT/장시간 PPO/비필수 원인 연구 동결. 사용자 개입은 필수 권한·GUI 관찰·원본 제공·최종 인수에 최소화. 60분 이내 CI 결과를 확인할 수 있으면 독립 작업을 병행하되 대화/실행 한계에 도달하면 현재 증거/활성 job/next를 원장에 기록한다. 실행 결과를 추정하거나 무단 비동기 진행을 약속하지 않는다.
필수 산출물: W10 최종 기술 검수 보고서, 110행 Evidence Matrix 및 장별 결과표, Errata/제한/실패 register, 최종 배포 manifest와 SHA/tree, 권리 목록, 병합 및 독자용 반영 계획, A08 승인 요청서. 승인 후에만 최종 acceptance receipt 및 종료 원장.

## 9. 다음 대화 지시
본 인계문서를 권위 원장과 함께 읽고 R10_CH11_INTEGRATED_IMU_AND_GUI_CH12_AUTHORIZED_ABI_CH06_CH07_REQUIRED_PROOF_JOIN부터 재개한다. R11-00~07을 순서 및 병행 가능성에 따라 진행하되, 필수 실습 완성에 집중하고 이미 입증된 성과를 반복하지 않는다. 장애 발생 시 허용된 범위 내 원인 분석·최소 수정·재검수·증거 JOIN을 수행하고, 독립 작업은 계속한다. W10 A01~A07 실제 충족 전 A08을 요청하지 말고, 명시적 A08 승인 전 main 및 독자 저장소 변경 금지.
