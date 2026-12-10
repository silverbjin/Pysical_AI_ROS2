# 도서 WSL2 독자 재현성 검수 — R05 인계 및 도서 실습 완성 중심 재개

- 기준일: 2026-12-10 KST
- 개발 저장소: `silverbjin/Pysical_AI_ROS2`
- 독자용 저장소: `silverbjin/physical_ai_ros2`
- 작업 브랜치: `feat/book-ch01-ch14-wsl2-reproducibility`
- 인계문서 작성 직전 실제 HEAD: `0eee0d1ac6a15bc2f748caf856c057b3dc761f96`
- 마지막 기술 매트릭스 갱신 커밋: `79378de4510e5a34127288b7d37320f5a4884af4`
- 개발 main 확인 SHA: `34df56bfec11897bdf667d519347f88450c2994b`
- 독자 main 확인 SHA: `084c967bffa01f4690fc0c78b39ff39f116a0441`
- 현재 권위 재개 지점: `W09_BOOKQA_CH05_R01_CAUSAL_REVIEW_AND_CH06_CH07_INSTALL_SCOPE_CH08_VIEWER_RECOVERY_RAW_JOIN`
- 현재 판정: W09 진행 중, W10 준비 단계, 전체 인수 미완료
- 사용자 지시: WSL2 검수 프로젝트의 중심을 SentinelX 자체 복구에서 다시 도서 실습 완성으로 돌린다. 이전 종합 현황의 "5. 남은 작업 목록"을 실행한다.

## 1. 역할 및 최종 목표

20년 경력 ROS 2/Physical AI 시스템 아키텍트, WSL2·Gazebo Harmonic·MuJoCo·Nav2·MoveIt·DDS 검증 전문가 및 기술 도서 검수 책임자로서 Ch01~Ch14 독자 실습의 재현성과 출판 정확성을 확보한다. 목표는 신규 기능 확장이 아니라, 기존 성공 증거 재사용, 필수 실습 차단 요소 제거, 원고·코드·가이드 정합성, W10 독립 검수 및 사용자 인수 준비다.

SentinelX 자체 설정 장애는 Track C 원본 회수에 한정한다. R01~R04 설정 복구 시도와 공식 지원 초안 등록 이력은 별도 장애 기록으로 보존한다. 신규 설정 복구 스크립트, Agent 재설치, 보안 정책 우회, 무단 권한 확장은 금지한다. Track A/B가 이 장애로 중단되어서는 안 된다. 공식 지원에 대한 승인 또는 회신은 실제 확인하기 전까지 가정하지 않는다.

## 2. 권위 원장 및 재개 절차

아래 파일은 모두 `docs/reports/book_wsl2_reproducibility/` 하위에 있다. 고정 인계 SHA의 문서를 먼저 읽고, 실제 최신 HEAD와 비교하여 후속 변경분을 계승한다. 최신 증거가 과거 요약을 대체할 수 있으나 FAIL/HOLD/RED/NOT_RUN 이력을 삭제하지 않는다.

| 권위 파일 | 인계 직전 blob SHA |
|---|---|
| BOOK_WSL2_STAGE_STATE.json | a83e601184d554a77df8b0a9c5cd9d10f5fd115a |
| BOOK_WSL2_LAB_MATRIX.json | bc1e0c39b24dc923dbf9c83f5d85bfda01ceb038 |
| W10_PRELIMINARY_READINESS_RECEIPT.json | 64d70477869b6a9c552231400425dd57559ac9b9 |
| W08_D01_D09_COMPLETION_CONTRACT.json | 65161dcc27daf48e830658a98d98100665b1356e |

추가 필수 증거:
- W10_110_ROW_STATUS_INDEX_RECEIPT.json
- W09_BOOKQA_SIM_CH03_CH05_CH08_ACTUAL_RECEIPT.json (커밋 e6e2a60d5b1f8dc3bcf69c0a261ed73c3142b957)
- W09_BOOKQA_STATIC_TF_DEPENDENCY_AND_PROOF_JOIN_RECEIPT.json
- W09_BOOKQA_FRESH_CORE_GUI_AND_PROOF_JOIN_RECEIPT.json
- W09_OWNER_SETUP_RECHECK_AND_PROOF_TOC_JOIN_RECEIPT.json
- W09_PROOF_ADMISSION_AND_OWNER_ACCESS_SETUP_RECEIPT.json 및 해당 KO 보고서
- W08_D05_D06_BASIC_TERMINAL_CI_R02_TERMINAL_RECEIPT.json
- W08_D08_NATIVE_BASIC_R02_SOFTWARE_TERMINAL_RECEIPT.json
- W09_R04_GUI_RECOVERY_R03_TERMINAL_RECEIPT.json
- W09_SENTINELX_READONLY_SETUP_R04_FIXTURE_RECEIPT.json (설정 장애 분리 기록; 도서 기능 성공 증거가 아님)

최신 GitHub 브랜치 HEAD, 개발/독자 main, 활성 CI, SentinelX 연결/실행 적격성, 종료된 작업의 terminal receipt를 우선 확인한다. 완료 작업 중복 실행 금지. 실행 중인 동일 작업은 중복 dispatch하지 않는다. 지원되지 않는 경로·실패한 권한 요청을 다른 도구로 우회하지 않는다. 원장 요약 필드가 낡은 경우 최신 receipt로 정합성을 보완한다. 기준 코드 SHA와 문서/원장 커밋 SHA는 별도 기록한다.

## 3. 인계 시점 실제 성과와 한계

- 110개 가이드(번호 실습 107, 지원 3) 구조 조사 및 원고 절 매핑 완료. 출판사 3교 원고 552페이지, SHA256 `9a50af6f02aea5f08950b7e30f3c523a941d120c189d3c96fa430fd74ce0514c`. 105개 인쇄 번호 절, 110개 행 구조 연결; 의미적 집중 검토 19/110, 91개 남음. 구조 매핑과 의미적 검토 및 실제 실행은 구별한다.
- 매트릭스 R3 NOT_RUN 26행(Ch10 8, Ch12 2, Ch13 7, Ch14 9), R4 NOT_RUN 107행. 신규 실행 필수 건수와 동일하지 않다. Ch10 인수 및 Ch13 기존 증거를 재사용할 수 있는 범위를 먼저 판별한다. 현재 매트릭스 110행에 최신 BookQA receipt의 행별 링크를 실제 확인하여 보완한다.
- W00~W06 핵심 범위 확보, W07 Ch12 부분 성과, W08 D08 실제 Basic 성공·D07/D09 HOLD, W09 필수 공백 해소, W10 인수 준비.
- Ch10 별도 G00~G08 범위 한정 L4 인수, PR #212/Issue #123 종료 및 main/독자 반영 보존. URDF 기준 thigh/calf 0.25m, 기존 0.20m 수정, 원점 회전/좌표계/실패 계약 검수; 유효 FK/IK 4064개 및 음성 24개. 기존 성공 검수 반복 금지. 원본 독립 회수와 통합 연결은 HOLD.
- Ch13 W08 D01~D06 증거: 528 입력 재현, 300 쌍 개입, 좁은 최종 접근 수정, Linux CI run 48297834537, 10/10 Basic, 41/41 회귀, 86/86 원본 검증. 실제 Owner WSL2 R01 VISION_EXPIRED(311.265ms > 300ms) FAIL 보존. R02 job_9023675db96b, 소프트웨어/헤드리스 프로파일 Basic 10/10, 원본 호스트 재해시 63/63, 이동/탐색/종료·안전·잔류 확인 범위 한정 PASS. 원본 외부 export는 미완료. Full/Pick/Level3, GPU GUI, 신규 학습 성공으로 확대 해석 금지. D06의 과거 native NOT_RUN 표기는 D08 별도 성공과 구분한다.
- 대표 동일 부팅 Gazebo→RViz 복구 원본 65/65 검증. GUI 자동 관측과 사람의 시각 검수는 분리한다.
- BookQA: 독립 `Ubuntu-24.04-BookQA`, 사용자 bookqa uid1000, ROS Jazzy, Gazebo Harmonic 8.15.0, Python 3.12.3, WSLg. 기존 배포판 보존. 고정 코드 `280f456112674f3dedb5b331a3ccd5aa31d7486e`. ROS 및 시뮬레이션 의존성 8/8 설치 상태 확인(설치 로그 회수 미완료), 선택 7개 패키지 빌드 성공. DDS, 사용자 노드, 3종 생성 인터페이스, Action 정상/거절/취소, turtlesim 이동, RViz 창/그래프 복구, 정적 TF late join 성공. 전체 신규 OS 인수는 HOLD.
- BookQA Ch03: Xacro/URDF/SDF 검수, 실제 Gazebo GUI/clock/TF/관절 응답 +0.500013/-0.502432 rad, 소유 그룹/창/그래프/transport 복구. launch RC0, vendor child -2 RED. 정확한 정착/사람의 시각 검수 미완료.
- BookQA Ch05: R01 controller 2개 활성, 3개 명령, 471개 JointState 모두 0, 기능 FAIL. R02 5개 명령, 8 sim s, controller state 799개, JointState 841개, joint2 reference/output 0.5, 측정 0.493961883rad, 기능 범위 한정 PASS. R01 원인 미확정; R02 TF/GUI 창/transport 복구 직접 검수 미수행. R01과 R02를 합쳐 단일 완전 성공으로 판정 금지. vendor -2 보존.
- BookQA Ch08: 기존 snapshot 중 선택 9개 고정 venv 패키지, pip check, MuJoCo 3.3.0 / NumPy 2.5.0 / Gymnasium 1.3.0, MJCF 3/3, 낙하/3DOF Gym step 성공. 전체 lock/SB3/Torch/CUDA/학습 미검수. 실제 Viewer 창 확인, SIGINT -2, 소유 그룹/창 제거, 정상 창 닫기 미검수 및 viewer manifest 독립 재해시 미완료.
- 원본 회수: Ch10/14 공식 읽기 root 미확보; file_ops=0, path_not_allowed. Ch14 기존 Owner archive 3,155,152 bytes, SHA256 `ff05c8c7c83808ecd24709d6c766c2abbff48ba0fd70f43d33243a40bd342568`. Ch10 원본 manifest/경로는 기존 receipt 활용. 공식 지원 초안 sxdraft_2cfb97aedd84 등록, 마지막 확인 시 대시보드 승인 대기; 실제 접수/회신 확인 필요. 설정 원본 오류 ScannerError line20 column54, quote 시작 line20 col49, 정확한 scalar 불명. R04 fixture 56/56은 실제 복구 성공 아님. 별도 지원 대기.

## 4. 수정 개발 로드맵 — 이전 종합 현황 §5 잔여 작업 P0~P4

이 문서의 P0-Fxx는 작업 분해용 식별자이며 기존 W09-Fxx나 D01~D09 계약을 변경하지 않는다. 순서는 P0-F01을 우선하되 독립 가능한 Track B 및 C, CI 대기 중 정적 검토를 병행한다. 선행 조건이 없는 작업으로 이동한다. 필수성·기존 증거 유효성·변경 영향도를 확인하여 실제 신규 실행 수를 최소화한다.

### Track A — P0 필수 기능 검수

| ID | 작업/방법 | 완료 증거 |
|---|---|---|
| P0-F01 | Ch05 R01 무동작 원인 분석. 기존 R01/R02 timestamp, publisher/controller endpoint/QoS, 활성화·clock·command·reference/output/feedback·JointState 시간축 비교. 측정 기준과 준비 조건 분리; 실제 원인이 입증된 부분만 최소 수정. 필요할 때만 고정 SHA CI 및 짧은 실제 반복 실행. | 원인 확정 또는 미확정 범위 명시, 준비/명령/응답 계약 검증, 기능 및 종료 결과 별도, 이전 FAIL 보존. 재현성 검수에서 필요한 안정성 입증. |
| P0-F02 | Ch06 MoveIt 신규 BookQA. 기존 설치 CI/Owner 증거와 동일 tree 확인, 실제 가이드 기반 의존성 조사·rosdep simulation·대표 IK/계획/관절 실행. MongoDB warehouse 선택 기능과 필수 의존성 구분. | 패키지 설치/빌드/대표 필수 기능의 원본/해시; 선택 warehouse HOLD 명시. |
| P0-F03 | Ch07 비전 신규 BookQA. 기존 CI R02 설치 성공, 카메라 RGB/CameraInfo·검출/좌표 투영 및 G01 필수 기능 재사용. 실제 필수 공백만 실행. | 입력/출력/TF 및 대표 기능 증거. Full Pick이 G01 PASS로 둔갑하지 않도록 원고 및 가이드 차이 명시. |
| P0-F04 | Ch08 Viewer 정상 종료. 기존 Viewer 원본 독립 재해시, 기존 실행기/API의 정상 window-close 방법 검토. 소유 창에만 적용하고 다음 실행 확인. | 정상 종료/RC, 소유 그룹·창 복구·후속 실행 별도 확인; SIGINT RED 보존; 불필요한 PPO 학습 금지. |
| P0-F05 | Ch09~12 필수 신규 환경 공백. Ch09 보행, Ch10 승인된 IK 증거 우선 연결, Ch11 센서/EKF/SLAM·지도 CLI와 탐색 실습 실제 범위, Ch12 고정 모델 replay/inference 및 ROS 연동의 필수 기능. Ch12 모델 출처·배포권·wheel/lock/config 공백 판별. | 대표 기능/의존성/후속 실행 증거; 기존 SLAM 저장 service FAIL 및 PPO 성능 FAIL·모델 provenance HOLD 보존. 승인된 Ch10 G00~G08 재실행 불필요. |
| P0-F06 | Ch13·14 필수 신규 환경 공백. Ch13 Basic 성공을 재사용하고 D07/D09 요구사항을 종결. Ch14 기존 CPU CI/Owner 범위를 보존하고 필수 대표 실행 및 소스/공유 입력 검증. | Basic/Ch14 실제 요구 범위와 신규 OS 공백에 대해 증거 연결; GPU/실물·Full/Pick/훈련 미검수 별도. |

Ch02 실제 Service 요청/응답 및 Ch04 동적 TF 등 장별 표에서 확인된 추가 필수 공백은 P0-F01~F06 중 해당 의존성/실행 그룹에 병행 연결한다. 현재 기준의 필수성에 맞춰 scope를 분류하며 임의 면제하지 않는다. 설치가 필요한 경우 기존 패키지 버전·ABI·apt simulation·zero unexpected removals를 먼저 확인한다. 사용자 로컬 인증이 실제 필요할 때만 배치하여 요청한다. 기존 개발 배포판, 사용자 데이터, 다른 작업 프로세스는 손대지 않는다.

### Track B — P1 출판사 3교 원고 정합성

- 구조 110/110, 집중 검토 19/110을 기준으로 잔여 91개 검토를 완료한다. 원고 인쇄 페이지와 PDF 물리 페이지(인쇄+26)를 명시한다. 기존 파일 인덱스 및 사용자 첨부 원고를 사용하고 비공개 원고를 웹 검색하거나 GitHub에 전체 공개하지 않는다.
- 각 행: 원고 절/페이지, 실제 가이드 경로·blob, 코드/CLI/패키지/Topic/TF/인터페이스/의존성·성공 조건, mismatch 유형, 수정 대상(원고/가이드/코드), 실제 증거 범위, 편집 필요 여부를 기록한다.
- 1.5 CLI, 2.5/2.6 interfaces/action, 3.6 bridge, 4.2/4.7 TF/command, 5.2 controller launch, 7.7 G01/Pick, 8.4 관측/행동, 10.4 IK, 11.7 탐색, 13.8 Basic/Full, 14.7~14.9 모델 및 환경 차이는 기존 검토 재사용. 기존 19행을 중복 검토하지 않고 변경분만 확인한다.
- 원고와 코드가 다를 때 자동으로 코드 결함이라고 판단하지 않는다. 실제 독자 기능 차단만 최소 수정, 본문 수정 사항은 페이지 단위 정오표로 제시한다. 저자/출판사 승인 필요 사항과 기존 사용자 승인 범위를 구별한다.
- 산출물: 행별 semantic review index, 정오표, 코드/가이드 수정과 실제 검수 receipt. 각 묶음 종료 시 누적 n/110 및 남은 수 기록.

### Track C — P2 기존 원본 증거 회수 (별도 HOLD 가능)

- Ch10 기존 L4 원본과 Ch14 archive를 공식 승인된 읽기 전용 경로에서 회수; Ch13 R02/GUI 등 필요한 원본의 외부 보존 및 원장 연결.
- 공식 SentinelX 권한 복구 결과만 반영한다. `script_run`으로 거절된 config/evidence root를 읽거나 수정하지 않는다. Agent 자체 정책 변경을 도서 검수 선행 조건으로 만들지 않는다.
- 기존 원본의 경로, bytes, SHA256, manifest, source pin, 실행 범위, terminal 상태를 각각 대조한다. 호스트 독립 재해시와 off-host 원본 회수를 구별한다.
- 회수 불가 시 증거별 HOLD 및 공식 실패 요청, 다음 조건을 남기고 Track A/B/P3/P4의 진행 가능한 범위를 계속한다. 원본을 얻을 수 없다는 이유만으로 모든 과거 실습을 재실행하지 않는다. 대체 증거가 필요하면 기존 인수 계약에 따라 범위와 동등성 검토 후 결정하고 임의 gate 면제 금지.
- R01~R04 복구 스크립트 반복 개발 금지. 공식 지원 보고서는 별도 이력이며 현 인계문서에서 새 제출하지 않는다.

### P3 GUI·종료 및 후속 실습 복구

- 기존 W09-R04 대표 Gazebo→RViz same-boot 65/65 원본 검증 재사용. 실제 기능 성공, 실행기 종료, 소유 프로세스/창/ROS graph/transport 복구, 다음 실습, 시각 검수 각각 독립 판정.
- 기존 25행 좁은 Gazebo vendor post-function shutdown gate 정책 계승: 기능 정상 + 잔류 없음 + 다음 실습 정상 등 기존 계약이 충족될 때에만 vendor 종료 RED를 보존한 제한적 판정 허용. 기능 중 장애, 실제 충돌, 안전 실패, 잔류/lock/다음 실습 차단에는 적용 금지. 일반 SIGINT -2를 무조건 성공으로 바꾸지 않는다.
- Ch05 R02의 GUI/transport/TF 확인 공백과 Ch08 정상 창 종료를 P0와 결합하여 중복 실행 최소화. 실제 사람 관측 미수행은 NOT_RUN 유지.

### P4 W09 110행 통합 증거 연결과 W08 종결

- 행별 source SHA, guide blob, proof page, CI run/artifact, 실제 WSL2 scope, raw manifest/digest, historical result, current R0~R4, reuse decision, remaining gap/rights를 연결한다. row id의 정확한 형식 확인(예: Ch03/3.1). 누락·중복·잘못된 행 링크, 요약 상태와 최신 receipt 차이를 검사한다.
- R3 NOT_RUN 26행, R4 NOT_RUN 107행을 숫자 맞추기 위해 임의 PASS 처리하지 않는다. 과거 승인 재사용/신규 대표 실행/필수 미검수/선택·확장 범위의 구분을 남긴다.
- D07 원고·원본·실습별 필수 공백과 D09 가이드 범위 검수 및 W09 종결을 기존 D01~D09 계약으로 판정한다. Ch13 Basic 기능 반복 개발 금지.
- W09 최종 증거 매트릭스, 제한사항 register, 장별 기술 정오표, 최종 고정 source/tree 및 배포 diff 준비. 문서·검수 도구만 변경한 경우 제품 실행 재검수를 불필요하게 반복하지 않는다.

## 5. 검수, 실행 및 연속 작업 운영 원칙

- CI 우선으로 재현 가능한 결함을 검수하고, 실제 WSL2에서만 확인 가능한 범위는 공식 SentinelX `script_run`을 사용한다. 사용자가 승인한 named distro/non-root 및 고정 source 범위 내 실행한다. 현재 권한 상태를 다시 확인하며 denied 경로 우회 금지.
- 기존 OS 보존, 신규 유료 자원 금지, 신규 인프라 금지, 안전 기준 완화 금지, 모델 재학습/Full Mission 확장 금지. 허가받은 범위 밖은 실행하지 않는다.
- 실제 장애 원본 또는 동등한 재현 조건을 먼저 확보하고 인과 가설을 검증한 뒤 수정한다. fixture PASS는 실제 장애 해결/배포 PASS가 아니다. 실행용 스크립트는 정적 검사·실제 동일 환경 검수·부정 테스트·고정 SHA/hash 확인 후 제공하고, 실제 적용 여부와 후속 기능을 따로 판정한다.
- 장별 실행은 필요한 기존 timeout/수행 상한 준수(공식 script_run 동기 한도와 장별 기존 계약 우선); 고유 ROS_DOMAIN_ID/GZ_PARTITION/임시 작업공간, 시작 전/종료 후 잔류 검사, 소유 프로세스만 정리, 시간 초과/실패 시 안전 종료 및 원본 보존.
- CI/SentinelX 작업은 terminal 결과와 artifact/raw digest를 회수하여 독립 검토하고 원장에 연결한다. CI가 실행 중이면 독립 작업을 진행한다. 60분 이내 CI는 도구·세션이 허용하는 범위에서 결과 회수까지 이어가고, 동일 실행 중복 생성 금지. 대기/재개를 실제 실행하지 않은 상태에서 완료나 지속 실행을 주장하지 않는다.
- 사용자의 추가 조치가 불가피할 때만 원인·최소 권한·검증된 단일 복사/붙여넣기 블록·예상 결과를 제공한다. 이미 승인된 범위를 반복 승인 요청하지 않는다. 공식 권한, OS 인증 및 명시적 최종 인수는 서로 별개다.
- 각 작업 묶음 종료 시 stage state, matrix, W10 receipt와 관련 D 계약을 일관되게 갱신하고 교육용 중간 보고·원본/receipt·재개 지점을 커밋한다. 기존 원본/과거 기록 덮어쓰기 및 실패 삭제 금지. 최신 상태 조회와 tool 결과에 근거한 사실만 보고한다.

## 6. W10 최종 인수 및 배포 조건

현재 A01 HOLD, A02 HOLD, A03 HOLD, A04 HOLD, A05 PRESERVED_NOT_FINAL_AUDIT, A06 HOLD_FINAL_SCOPE_AND_RIGHTS, A07 NOT_RUN_HOLD(부분 실제 성공 있음), A08 NOT_RUN.

- A01: 필수 기능과 명시된 범위의 실제 증거 충족.
- A02: 원고·가이드·코드 정합성 및 정오표, 잔여 수정/제약 명시.
- A03: 필수 원본 및 독립 검증 연결. 미회수 항목을 임의 면제하지 않는다.
- A04: 실제 GUI·종료·후속 실습 복구 및 RED 정책 일치.
- A05: 기존 실패, HOLD, RED, NOT_RUN 및 수정 이력 보존 확인.
- A06: 배포 범위, 선택 기능과 확장 범위, 모델 출처·배포권 검토. 원고/원본/비공개 모델 무단 공개 금지.
- A07: 독립 BookQA 신규 환경 필수 대표 검수 및 기존 환경 보존 근거. 일부 기능 성공으로 전체 OS 인수 승격 금지.
- A08: A01~A07 독립 검토 후 사용자에게 범위 한정 최종 인수 요청. 실제 명시적 승인 전 전체 브랜치 main 병합/독자용 배포 금지. 기존 Ch10 별도 승인/반영은 보존.

최종 승인 후에만 고정 인수 SHA, 사용자 receipt, 종료 원장을 생성하고 main 병합·독자용 공개 허용 tree 반영·tree/diff 검증·배포 확인을 수행한다. main/독자 변경 여부는 최신 HEAD로 재확인한다. 미검수·선택 범위는 독자 가이드와 최종 인수 보고서에서 명시한다.

## 7. 바로 재개할 작업

1. 최신 원장/HEAD 및 활성 CI/실행 확인, P0-F01 Ch05 R01/R02 기존 원본 분석(공식 접근 가능한 기존 BookQA 증거 범위)으로 착수.
2. P0-F02/F03 설치/의존성 정적 조사와 P0-F04 Viewer 정상 종료 검수 준비를 병행.
3. Track B 잔여 91개 원고 의미 검토를 묶음 단위로 병행.
4. Track C 원본 회수는 공식 지원 결과 확인 가능 시에만 진행하며 나머지를 막지 않는다.
5. P0-F05/F06, P3, P4, D07/D09를 기존 성공 증거와 함께 종결하고 W10 A01~A07 검토 후 사용자 인수 준비.

이 문서 자체는 계획/인계 산출물이다. 새 런타임 검수·원본 회수·gate 승격·제품 수정·main/독자 병합을 입증하지 않는다. 세부 우선순위 및 작업 묶음은 효율화를 위한 제안이며 기존 인수 계약을 변경하지 않는다.
